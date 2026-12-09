"""Composicion real (ODD consola-y-composicion): la aplicacion armada con servicios de verdad.

`crear_aplicacion(entorno, carpeta)` es lo que reutilizan la consola, P9 y P10. Une lo que ya estaba escrito y
probado por separado: los agentes de Gemini (P8a), el MCP `mesa` (para `consultar_catalogo`), Nager.Date con
reintentos, el reloj del sistema, la configuracion de la empresa ALFA y `abrir_aplicacion`.

LIMITES DECLARADOS (se escriben tambien en `informe`):
- El correo es SIMULADO (`NotificadorSimulado`) salvo que ARIADNA_CORREO=real (spec 010): entonces lo dirigido al
  contacto de TI sale por SMTP a un buzon de demostracion y lo demas sigue simulado.
- Sin MESA_URL o sin respuesta del servidor, `mesa` se usa por stdio local y la integracion MCP en linea NO queda
  demostrada. Se dice, no se esconde. La espera por el servidor es de 15 s; MESA_ESPERA la cambia (un `mesa` dormido
  en Cloud Run tarda mas en arrancar).

Nunca imprime ni guarda una llave o un token: los errores nombran la VARIABLE que falta, jamas su valor, y de una
excepcion de red solo se cita la clase.
"""

import asyncio
import math
import re
import threading
from collections.abc import Callable, Coroutine, Mapping
from functools import partial
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from ariadna.aplicacion.contexto import Contexto
from ariadna.aplicacion.ensamblar import abrir_aplicacion
from ariadna.grafo.puertos import ConjuntoAgentes, Notificador
from ariadna.infraestructura.agentes_gemini import PuenteCatalogo, construir_agentes, crear_modelo_gemini
from ariadna.infraestructura.cliente_mesa import ClienteMesa, ConfiguracionInvalida, ConfiguracionMesa
from ariadna.infraestructura.festivos_con_reintentos import FestivosConReintentos
from ariadna.infraestructura.festivos_nager import FestivosNager
from ariadna.infraestructura.notificador_simulado import NotificadorSimulado
from ariadna.infraestructura.notificador_smtp import NotificadorSmtp
from ariadna.infraestructura.reloj import RelojSistema
from ariadna.infraestructura.semillas import cargar_configuracion

EMPRESA = "ALFA"
HERRAMIENTAS_MESA = frozenset({"consultar_catalogo"})
NO_DEMOSTRADA = "la integración MCP en línea NO está demostrada en esta ejecución"
VARIABLES_DE_GEMINI = (
    "GOOGLE_API_KEY", "ARIADNA_MODELO_PRINCIPAL", "ARIADNA_MODELO_RESPALDO", "ARIADNA_MODELO_REDACTOR",
)
_LOCALES = {"127.0.0.1", "localhost", "::1"}
ESPERA_DE_MESA = 15.0  # segundos para conectar, listar herramientas y cerrar; MESA_ESPERA la cambia
MODOS_DE_CORREO = ("simulado", "real")
_UNA_DIRECCION = re.compile(r"[^@\s,;<>]+@[^@\s,;<>]+")


class ConfiguracionDeEntorno(ValueError):
    """Falta o sobra algo en el entorno. El mensaje nombra variables, nunca sus valores."""


def _valor(entorno: Mapping[str, str], nombre: str) -> str:
    return (entorno.get(nombre) or "").strip()


# --- Avisos


def avisos_de_entorno(entorno: Mapping[str, str]) -> list[str]:
    avisos = []
    if _valor(entorno, "LANGSMITH_TRACING").lower() in {"true", "1", "yes"}:
        avisos.append(
            "AVISO: LANGSMITH_TRACING está activo; las trazas salen a LangSmith (el estado ya va enmascarado, "
            "pero revísalo antes de una captura)."
        )
    url = _valor(entorno, "MESA_URL")
    if _valor(entorno, "MESA_TRANSPORT").lower() == "http" and url.lower().startswith("http://"):
        if (urlparse(url).hostname or "") not in _LOCALES:
            avisos.append(
                "AVISO: MESA_URL usa http://, así que el token viaja en claro; en Cloud Run debe ser https://."
            )
    return avisos


# --- Correo (spec 010)


@dataclass(frozen=True)
class CorreoReal:
    usuario: str = field(repr=False)
    clave: str = field(repr=False)
    buzon: str = field(repr=False)


def leer_correo(entorno: Mapping[str, str]) -> CorreoReal | None:
    """None = simulado (por defecto). En modo real, si algo falta o no vale, no se arranca."""
    modo = _valor(entorno, "ARIADNA_CORREO").lower() or "simulado"
    if modo not in MODOS_DE_CORREO:
        raise ConfiguracionDeEntorno("ARIADNA_CORREO debe ser simulado o real")
    if modo == "simulado":
        return None
    nombres = ("ARIADNA_SMTP_USUARIO", "ARIADNA_SMTP_CLAVE", "ARIADNA_CORREO_DEMO")
    faltan = [n for n in nombres if not _valor(entorno, n)]
    if faltan:
        raise ConfiguracionDeEntorno("faltan variables de entorno: " + ", ".join(faltan))
    for nombre in ("ARIADNA_SMTP_USUARIO", "ARIADNA_CORREO_DEMO"):
        if not _UNA_DIRECCION.fullmatch(_valor(entorno, nombre)):
            raise ConfiguracionDeEntorno(f"{nombre} debe ser una sola dirección de correo")
    return CorreoReal(
        usuario=_valor(entorno, "ARIADNA_SMTP_USUARIO"),
        clave="".join(_valor(entorno, "ARIADNA_SMTP_CLAVE").split()),  # Google la muestra en grupos de cuatro
        buzon=_valor(entorno, "ARIADNA_CORREO_DEMO"),
    )


def _enmascarar(direccion: str) -> str:
    usuario, _, dominio = direccion.partition("@")
    return f"{usuario[:1]}***@{dominio}"


# --- Que servidor `mesa` se usa


@dataclass(frozen=True)
class EleccionMesa:
    configuracion: ConfiguracionMesa
    lineas: tuple[str, ...]
    en_linea: bool  # True solo si se comprobo un servidor por HTTP


def _correr(fabrica: Callable[[], Coroutine[Any, Any, Any]]) -> Any:
    """Corre una corrutina en un hilo propio: sirve aunque quien llama ya tenga un bucle de eventos."""
    resultado: dict[str, Any] = {}

    def objetivo() -> None:
        try:
            resultado["valor"] = asyncio.run(fabrica())
        except BaseException as exc:  # noqa: BLE001 - se re-lanza abajo, en el hilo que llama
            resultado["error"] = exc

    hilo = threading.Thread(target=objetivo, daemon=True)
    hilo.start()
    hilo.join()
    if "error" in resultado:
        raise resultado["error"]
    return resultado["valor"]


def _herramientas(configuracion: ConfiguracionMesa, cliente: Callable[..., Any], espera: float) -> list[str]:
    async def consultar() -> list[str]:
        async with cliente(configuracion) as abierto:
            return list(await abierto.herramientas())

    return _correr(lambda: asyncio.wait_for(consultar(), espera))


def _verificar_herramientas(transporte: str, herramientas: list[str]) -> None:
    if set(herramientas) != HERRAMIENTAS_MESA:
        raise ConfiguracionDeEntorno(
            f"mesa por {transporte} debe ofrecer solo consultar_catalogo y ofrece: {', '.join(sorted(herramientas)) or 'nada'}"
        )


def leer_espera_de_mesa(entorno: Mapping[str, str]) -> float:
    """MESA_ESPERA (segundos): un `mesa` dormido en Cloud Run tarda en arrancar mas que la espera de siempre."""
    texto = _valor(entorno, "MESA_ESPERA")
    if not texto:
        return ESPERA_DE_MESA
    try:
        segundos = float(texto)
    except ValueError:
        segundos = math.nan
    if not math.isfinite(segundos) or segundos <= 0:
        raise ConfiguracionDeEntorno("MESA_ESPERA debe ser un número de segundos mayor que cero")
    return segundos


def elegir_mesa(
    entorno: Mapping[str, str],
    *,
    empresa_id: str,
    cliente: Callable[..., Any] = ClienteMesa,
    espera: float | None = None,
) -> EleccionMesa:
    """HTTP si MESA_TRANSPORT=http, hay URL y token y el servidor responde; si no, stdio local con aviso."""
    if espera is None:
        espera = leer_espera_de_mesa(entorno)
    transporte = _valor(entorno, "MESA_TRANSPORT").lower() or "stdio"
    if transporte not in ("stdio", "http"):
        raise ConfiguracionDeEntorno("MESA_TRANSPORT debe ser stdio o http")
    motivo = None
    if transporte == "http":
        if not _valor(entorno, "MESA_URL"):
            motivo = "MESA_URL no está definida"
        elif not _valor(entorno, "MESA_TOKEN"):
            motivo = "MESA_TOKEN no está definido"
        else:
            try:
                configuracion = ConfiguracionMesa.desde_entorno(entorno)
            except ConfiguracionInvalida as problema:
                raise ConfiguracionDeEntorno(f"mesa por http: {problema}") from None
            try:
                herramientas = _herramientas(configuracion, cliente, espera)
            except Exception as falla:  # noqa: BLE001 - cualquier fallo de red o de protocolo = "no responde"
                # Solo la clase: el texto puede citar la URL.
                if isinstance(falla, TimeoutError):
                    motivo = f"el servidor no respondió en {espera:g} s (TimeoutError; MESA_ESPERA cambia la espera)"
                else:
                    motivo = f"el servidor no respondió ({type(falla).__name__})"
            else:
                _verificar_herramientas("http", herramientas)
                return EleccionMesa(configuracion, ("mesa (http): responde; herramientas: consultar_catalogo",), True)

    lineas = [f"mesa: {motivo}; se usa stdio local (MESA_TRANSPORT=stdio, MESA_EMPRESA_ID={empresa_id})."] if motivo else []
    local = ConfiguracionMesa.desde_entorno({"MESA_TRANSPORT": "stdio", "MESA_EMPRESA_ID": empresa_id})
    try:
        herramientas = _herramientas(local, cliente, espera)
    except Exception as falla:  # noqa: BLE001
        antes = f"; antes, {motivo}" if motivo else ""  # sin esto, la causa HTTP real se perdia
        raise ConfiguracionDeEntorno(f"mesa por stdio local no responde ({type(falla).__name__}){antes}") from None
    _verificar_herramientas("stdio", herramientas)
    lineas += ["mesa (stdio local): responde; herramientas: consultar_catalogo", NO_DEMOSTRADA]
    return EleccionMesa(local, tuple(lineas), False)


# --- La aplicacion


@dataclass(frozen=True)
class AplicacionReal:
    ctx: Contexto
    agentes: ConjuntoAgentes
    festivos: Any
    notificador: Notificador
    informe: tuple[str, ...]  # lineas para mostrar al arrancar: servicios, avisos y limites
    cerrar: Callable[[], None]


def crear_aplicacion(
    entorno: Mapping[str, str],
    carpeta: str | Path,
    *,
    agentes: ConjuntoAgentes | None = None,
    festivos: Any = None,
    reloj: Any = None,
    abrir_smtp: Callable[..., Any] | None = None,
    anotar: Callable[[str], Any] | None = None,
) -> AplicacionReal:
    """Arma la aplicacion real. `agentes`, `festivos`, `reloj` y `abrir_smtp` solo se inyectan en pruebas.

    `anotar` recibe las fallas del correo real (solo la clase de la excepcion)."""
    correo = leer_correo(entorno)  # antes de abrir nada: si el modo real esta mal, no se arranca
    config = cargar_configuracion(EMPRESA)
    informe = [f"empresa: {config.empresa_id}", *avisos_de_entorno(entorno)]
    cierres: list[Callable[[], None]] = []

    try:
        if agentes is None:
            faltan = [n for n in VARIABLES_DE_GEMINI if not _valor(entorno, n)]
            if faltan:
                raise ConfiguracionDeEntorno("faltan variables de entorno: " + ", ".join(faltan))
            eleccion = elegir_mesa(entorno, empresa_id=config.empresa_id)
            puente = PuenteCatalogo(ClienteMesa(eleccion.configuracion))
            cierres.append(puente.cerrar)
            principal, redactor, respaldo = (
                _valor(entorno, "ARIADNA_MODELO_PRINCIPAL"),
                _valor(entorno, "ARIADNA_MODELO_REDACTOR"),
                _valor(entorno, "ARIADNA_MODELO_RESPALDO"),
            )
            agentes = construir_agentes(
                modelo_principal=principal, modelo_redactor=redactor, modelo_respaldo=respaldo, catalogo=puente,
                # La llave sale del `entorno` recibido (no de os.environ): asi P9 y P10 pueden pasar el suyo.
                crear_modelo=partial(crear_modelo_gemini, api_key=_valor(entorno, "GOOGLE_API_KEY")),
            )
            informe += [*eleccion.lineas, f"modelos: principal={principal} · redactor={redactor} · respaldo={respaldo}"]
        else:
            informe.append("agentes: inyectados (no se comprobó mesa ni Gemini)")

        if festivos is None:
            nager = FestivosNager()
            cierres.append(nager.cerrar)
            festivos = FestivosConReintentos(nager)
            informe.append("festivos: Nager.Date con 2 reintentos (1 y 3 s); si fallan, el SLA se calcula sin festivos")
        reloj = reloj or RelojSistema(config.calendario.zona)
        notificadores: list[Notificador] = []

        def crear_notificador(db: Any, reloj_: Any) -> Notificador:
            notificador: Notificador = NotificadorSimulado(db, reloj_)
            if correo is not None:
                opcionales = {"abrir": abrir_smtp, "anotar": anotar}
                notificador = NotificadorSmtp(
                    notificador, contacto_ti=config.contacto_ti, usuario=correo.usuario,
                    clave=correo.clave, buzon=correo.buzon, **{k: v for k, v in opcionales.items() if v is not None},
                )
            notificadores.append(notificador)
            return notificadores[0]

        app = abrir_aplicacion(
            carpeta, agentes=agentes, crear_notificador=crear_notificador, festivos=festivos, config=config, reloj=reloj
        )
    except BaseException:
        for cerrar in reversed(cierres):
            cerrar()
        raise
    informe.append(
        "correo: SIMULADO (NotificadorSimulado); no se envía nada real" if correo is None else
        f"correo: REAL (SMTP); lo dirigido a TI llega a {_enmascarar(correo.buzon)}, lo demás sigue simulado; "
        "«enviado» significa aceptado por el servidor, no entregado"
    )

    def cerrar() -> None:
        app.cerrar()
        for cierre in reversed(cierres):
            cierre()

    return AplicacionReal(app.ctx, agentes, festivos, notificadores[0], tuple(informe), cerrar)
