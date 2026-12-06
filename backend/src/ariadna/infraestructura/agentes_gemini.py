"""Los cuatro agentes reales sobre Gemini, detras del puerto `Agente` (ODD agentes-gemini; FR-8, FR-9, FR-13, FR-18).

Asignacion (registro de Keff): el modelo PRINCIPAL atiende al Enrutador, al Validador y al Clasificador; el modelo
del REDACTOR, al Redactor; el de RESPALDO, a los cuatro. `construir_agentes` devuelve un `ConjuntoAgentes` listo
para `abrir_aplicacion`, sin tocar el grafo.

Decisiones, con su porque:
- Reintentos: cada modelo se construye con `max_retries=REINTENTOS_DEL_SDK` (1). Con el valor por omision (6) cada
  reintento de FR-27 gastaria hasta 6 llamadas de la cuota (20 al dia por modelo). Aqui NO se reintenta: eso es de
  `grafo/reintentos.py`. Cada agente va envuelto en `traducir_errores` (429 y 5xx -> `ErrorDeModelo`).
- Salida estructurada: se pide con `response_mime_type` y `response_json_schema` del modelo pydantic del contrato,
  que es lo que hace `with_structured_output(method="json_schema")` en langchain-google-genai 4.5.4. Se enlaza a
  mano porque `with_structured_output` devuelve una cadena y ya no admite `.bind_tools`.
- Herramientas: solo el Clasificador lleva `consultar_catalogo` (`agentes/permitidas.py`). Cualquier otra
  herramienta que pida un modelo se rechaza ANTES de ejecutar nada. Las de escritura no existen para el modelo.
- Costo en llamadas: Enrutador, Validador y Redactor, 1. Clasificador, 1 si no usa la herramienta y 2 si la usa
  (la segunda vuelta va sin herramientas: tope de una vuelta).
- NO VERIFICADO sin llave: que Gemini acepte herramientas y `response_json_schema` en la MISMA llamada (la libreria
  no lo impide; lo decide el servidor). Si la rechaza, el costo pasa a 2 llamadas siempre (herramienta primero, luego
  esquema).
"""

import asyncio
import json
import threading
from collections.abc import Callable, Sequence
from typing import Any, Protocol

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import StructuredTool
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel, ValidationError

from ariadna.agentes.contratos import (
    CategoriaCatalogo,
    EntradaClasificador,
    EntradaEnrutador,
    EntradaRedactor,
    EntradaValidador,
    ErrorDeModelo,
    SalidaClasificador,
    SalidaEnrutador,
    SalidaRedactor,
    SalidaValidador,
    interpretar,
)
from ariadna.agentes.permitidas import HERRAMIENTAS_PERMITIDAS
from ariadna.grafo.herramientas import EntradaConsultarCatalogo
from ariadna.grafo.puertos import Agente, Agentes, ConjuntoAgentes
from ariadna.infraestructura import prompts
from ariadna.infraestructura.reintentos_modelo import REINTENTOS_DEL_SDK, traducir_errores

CrearModelo = Callable[..., BaseChatModel]


def crear_modelo_gemini(
    id_modelo: str, *, max_retries: int = REINTENTOS_DEL_SDK, api_key: str | None = None
) -> BaseChatModel:
    """El modelo real. Sin `api_key` la libreria lee `GOOGLE_API_KEY` del proceso; con ella (`composicion.py`, que
    recibe el entorno como argumento) se usa esa. Es un `SecretStr`: no sale en `repr`. Aqui nunca se imprime."""
    if api_key is None:
        return ChatGoogleGenerativeAI(model=id_modelo, max_retries=max_retries)
    return ChatGoogleGenerativeAI(model=id_modelo, max_retries=max_retries, api_key=api_key)


class Catalogo(Protocol):
    """Lo que el Clasificador necesita del catalogo: una consulta SINCRONA (el puerto `Agente` lo es)."""

    def consultar_catalogo(self, mesa: str = "TI") -> Sequence[CategoriaCatalogo]: ...


class PuenteCatalogo:
    """Hace sincrono a `ClienteMesa` (asincrono) sin que importe si quien llama ya tiene un bucle de eventos.

    Un hilo propio corre un bucle y mantiene abierta la sesion del cliente (`async with`) desde la primera
    consulta hasta `cerrar()`. Cada consulta se manda a ese bucle y el hilo que llama espera el resultado.
    `asyncio.run` en cada llamada fallaria dentro de un bucle ya activo y reconectaria cada vez.
    """

    def __init__(self, cliente: Any, *, espera: float = 30.0) -> None:
        self._cliente = cliente
        self._espera = espera
        self._candado = threading.Lock()
        self._bucle: asyncio.AbstractEventLoop | None = None
        self._hilo: threading.Thread | None = None
        self._listo = threading.Event()
        self._parar: asyncio.Event | None = None
        self._fallo: BaseException | None = None

    def _correr(self, bucle: asyncio.AbstractEventLoop) -> None:
        asyncio.set_event_loop(bucle)
        bucle.run_until_complete(self._vivir())
        bucle.close()

    async def _vivir(self) -> None:
        self._parar = asyncio.Event()
        try:
            async with self._cliente:
                self._listo.set()
                await self._parar.wait()
        except BaseException as exc:  # noqa: BLE001 - se re-lanza en el hilo que consulta
            self._fallo = exc
        finally:
            self._listo.set()

    def _arrancar(self) -> asyncio.AbstractEventLoop:
        with self._candado:
            if self._bucle is None:
                self._bucle = asyncio.new_event_loop()
                self._hilo = threading.Thread(target=self._correr, args=(self._bucle,), daemon=True)
                self._hilo.start()
            if not self._listo.wait(self._espera):
                raise TimeoutError("el cliente del catalogo no abrio su sesion a tiempo")
            if self._fallo is not None:
                raise self._fallo
            return self._bucle

    def consultar_catalogo(self, mesa: str = "TI") -> Sequence[CategoriaCatalogo]:
        bucle = self._arrancar()
        futuro = asyncio.run_coroutine_threadsafe(self._cliente.consultar_catalogo(mesa), bucle)
        return futuro.result(timeout=self._espera)

    def cerrar(self) -> None:
        with self._candado:
            if self._bucle is None or self._hilo is None:
                return
            if self._parar is not None and not self._bucle.is_closed():
                self._bucle.call_soon_threadsafe(self._parar.set)
            self._hilo.join(timeout=self._espera)
            self._bucle = self._hilo = None


# --- Los agentes


def _formato_json(salida: type[BaseModel]) -> dict[str, Any]:
    return {"response_mime_type": "application/json", "response_json_schema": salida.model_json_schema()}


def _texto(respuesta: AIMessage) -> str:
    return respuesta.text


def _rechazar_si_no_esta_permitida(agente: str, respuesta: AIMessage) -> None:
    """Revisa cada llamada a herramienta contra la lista permitida ANTES de ejecutar ninguna."""
    permitidas = HERRAMIENTAS_PERMITIDAS[agente]
    for llamada in respuesta.tool_calls:
        if llamada["name"] not in permitidas:
            # Solo el nombre de la herramienta: los argumentos los escribio el modelo y pueden citar la solicitud.
            raise ErrorDeModelo(f"{agente}: herramienta fuera de la lista permitida: {llamada['name']!r}")


class AgenteGemini:
    """Un agente con una sola llamada al modelo y salida estructurada. Sin herramientas."""

    def __init__(
        self, nombre: str, modelo: BaseChatModel, salida: type[BaseModel],
        armar: Callable[[Any], list[BaseMessage]],
    ) -> None:
        self.nombre = nombre
        self.modelo = modelo
        self._salida = salida
        self._armar = armar
        self._enlazado = modelo.bind(**_formato_json(salida))

    def __call__(self, entrada: Any) -> Any:
        respuesta = self._enlazado.invoke(self._armar(entrada))
        _rechazar_si_no_esta_permitida(self.nombre, respuesta)
        return interpretar(self._salida, _texto(respuesta))


class AgenteClasificador(AgenteGemini):
    """Como `AgenteGemini`, pero con `consultar_catalogo` enlazada. Maximo una vuelta de herramienta."""

    def __init__(self, modelo: BaseChatModel, catalogo: Catalogo) -> None:
        super().__init__("clasificador", modelo, SalidaClasificador, _mensajes_clasificador)
        self._catalogo = catalogo
        herramienta = StructuredTool.from_function(
            func=catalogo.consultar_catalogo, name="consultar_catalogo",
            description=prompts.DESCRIPCION_CONSULTAR_CATALOGO, args_schema=EntradaConsultarCatalogo,
        )
        self._con_herramienta = modelo.bind_tools([herramienta]).bind(**_formato_json(SalidaClasificador))

    def __call__(self, entrada: EntradaClasificador) -> SalidaClasificador:
        mensajes = self._armar(entrada)
        respuesta = self._con_herramienta.invoke(mensajes)
        if respuesta.tool_calls:
            _rechazar_si_no_esta_permitida(self.nombre, respuesta)
            peticiones = [self._validar_argumentos(llamada["args"]) for llamada in respuesta.tool_calls]
            mensajes.append(respuesta)
            for llamada, peticion in zip(respuesta.tool_calls, peticiones, strict=True):
                filas = self._catalogo.consultar_catalogo(peticion.mesa)
                contenido = json.dumps([f.model_dump() for f in filas], ensure_ascii=False)
                mensajes.append(ToolMessage(content=contenido, tool_call_id=llamada["id"], name=llamada["name"]))
            respuesta = self._enlazado.invoke(mensajes)  # segunda vuelta SIN herramientas: tope de llamadas
            if respuesta.tool_calls:
                raise ErrorDeModelo("clasificador: pidio otra herramienta despues de la vuelta permitida")
        return interpretar(SalidaClasificador, _texto(respuesta))

    @staticmethod
    def _validar_argumentos(args: dict[str, Any]) -> EntradaConsultarCatalogo:
        try:
            return EntradaConsultarCatalogo.model_validate(args)  # campos extra prohibidos: nunca `empresa_id`
        except ValidationError as causa:
            raise ErrorDeModelo("clasificador: argumentos invalidos para consultar_catalogo") from causa


def _mensajes_enrutador(entrada: EntradaEnrutador) -> list[BaseMessage]:
    return [SystemMessage(prompts.sistema_enrutador(entrada.areas)), HumanMessage(prompts.usuario_enrutador(entrada.texto))]


def _mensajes_validador(entrada: EntradaValidador) -> list[BaseMessage]:
    return [SystemMessage(prompts.sistema_validador(entrada.catalogo)), HumanMessage(prompts.usuario_validador(entrada.mensajes))]


def _mensajes_clasificador(entrada: EntradaClasificador) -> list[BaseMessage]:
    return [
        SystemMessage(prompts.sistema_clasificador(entrada.catalogo)),
        HumanMessage(prompts.usuario_clasificador(entrada.mensajes, entrada.campos)),
    ]


def _mensajes_redactor(entrada: EntradaRedactor) -> list[BaseMessage]:
    return [
        SystemMessage(prompts.sistema_redactor()),
        HumanMessage(prompts.usuario_redactor(
            categoria=entrada.categoria, subcategoria=entrada.subcategoria, impacto=entrada.impacto,
            urgencia=entrada.urgencia, campos=entrada.campos, mensajes=entrada.mensajes,
        )),
    ]


def _traducido(agente: AgenteGemini) -> Agente:
    """Envuelve con `traducir_errores` y deja el agente a mano (`.sin_traducir`) para inspeccionarlo en pruebas."""
    envuelto = traducir_errores(agente)
    envuelto.sin_traducir = agente  # type: ignore[attr-defined]
    return envuelto


def _agentes(modelo_de: Callable[[str], BaseChatModel], modelo_redactor: Callable[[], BaseChatModel], catalogo: Catalogo) -> Agentes:
    return Agentes(
        enrutador=_traducido(AgenteGemini("enrutador", modelo_de("enrutador"), SalidaEnrutador, _mensajes_enrutador)),
        validador=_traducido(AgenteGemini("validador", modelo_de("validador"), SalidaValidador, _mensajes_validador)),
        clasificador=_traducido(AgenteClasificador(modelo_de("clasificador"), catalogo)),
        redactor=_traducido(AgenteGemini("redactor", modelo_redactor(), SalidaRedactor, _mensajes_redactor)),
    )


def construir_agentes(
    *, modelo_principal: str, modelo_redactor: str, modelo_respaldo: str, catalogo: Catalogo,
    crear_modelo: CrearModelo = crear_modelo_gemini,
) -> ConjuntoAgentes:
    """Principal: Enrutador, Validador y Clasificador. Redactor: el Redactor. Respaldo: los cuatro (FR-27)."""

    def nuevo(id_modelo: str) -> BaseChatModel:
        return crear_modelo(id_modelo, max_retries=REINTENTOS_DEL_SDK)

    return ConjuntoAgentes(
        principal=_agentes(lambda _: nuevo(modelo_principal), lambda: nuevo(modelo_redactor), catalogo),
        respaldo=_agentes(lambda _: nuevo(modelo_respaldo), lambda: nuevo(modelo_respaldo), catalogo),
    )
