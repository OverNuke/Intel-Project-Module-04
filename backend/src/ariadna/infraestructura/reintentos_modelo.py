"""Que errores del modelo se reintentan (registro M5; FR-27, P-19).

`grafo/reintentos.py::llamar_con_respaldo` solo reintenta `ErrorDeModelo`: no sabe nada de HTTP ni de Gemini
(P-20). Este modulo es el puente del lado de la infraestructura: `traducir_errores` envuelve un agente real y
convierte los 429 y 5xx en `ErrorDeModelo`; cualquier otro error sale tal cual, visible.

Version fijada: langchain-google-genai 4.5.4 sobre google-genai 3.7.0. Lo que sale de `ChatGoogleGenerativeAI`:
- 429 -> `GoogleRateLimitError`, construida SOLO con un mensaje: no tiene `.code`. El codigo esta en
  `__cause__`, un `google.genai.errors.ClientError`.
- 5xx -> `GoogleAPIError`, subclase de `ServerError`: si tiene `.code`.
- 400, 401, 403 y 404 -> subclases de `ChatGoogleGenerativeAIError`, tambien sin `.code` (la causa es un `ClientError`).
Por eso se mira el codigo de la excepcion y, si no lo tiene, el de su causa. Se detecta por forma (`code` o
`response.status_code`) y no por clase: asi tambien sirve para `httpx.HTTPStatusError` y no importa nada de Google.

Tres destinos, segun el error:
- 429 y 5xx -> `ErrorDeModelo`: se reintenta con esperas (FR-27) y, si se agota, falla del modelo y transferencia (P-19).
- Otro 4xx (400, 401, 403, 404: credencial, modelo inexistente, peticion mal formada) o una caida de red sin codigo
  -> `ServicioNoDisponible`: no se reintenta ni se pasa al respaldo. `enviar_mensaje` la convierte en la respuesta
  estandar "Error 4xx. Lo sentimos, tenemos problemas tecnicos..." (registro de Keff, 2026-12-05).
- Cualquier otra cosa (un `ValueError`, un `TypeError`) sale visible: es un error de programacion.
Limite aceptado por el tiempo: ningun modelo de respaldo ni transferencia en el segundo destino; el hilo queda a medias.
"""

from collections.abc import Callable
from typing import Any

from ariadna.agentes.contratos import ErrorDeModelo, ServicioNoDisponible

# FR-27: 3 reintentos con espera creciente. `llamar_con_respaldo` hace 1 intento + 1 reintento por espera.
ESPERAS_MODELO: tuple[float, ...] = (10, 30, 60)

# `ChatGoogleGenerativeAI(max_retries=...)` vale 6 por defecto y el SDK reintenta por su cuenta; segun su propia
# documentacion `1` significa "solo la llamada inicial". El agente real debe construirse con este valor: si no,
# cada intento de FR-27 haria hasta 6 llamadas y la cuota de 20 al dia por modelo (registro M2) se agotaria.
REINTENTOS_DEL_SDK = 1


def _codigo_de(exc: BaseException) -> int | None:
    """El codigo de estado HTTP que lleva esta excepcion (no su causa), o None."""
    codigo = getattr(exc, "code", None)
    if _es_entero(codigo):
        return int(codigo)
    estado = getattr(getattr(exc, "response", None), "status_code", None)
    return int(estado) if _es_entero(estado) else None


def _es_entero(valor: object) -> bool:
    """Un entero real o un `IntEnum` (p. ej. `HTTPStatus`); no `bool` ni codigos escritos como texto."""
    return isinstance(valor, int) and not isinstance(valor, bool)


def _cadena(exc: BaseException) -> list[BaseException]:
    """`exc` y sus `__cause__`, sin repetir (una cadena circular no debe colgar)."""
    cadena: list[BaseException] = []
    actual: BaseException | None = exc
    while actual is not None and all(actual is not previa for previa in cadena):
        cadena.append(actual)
        actual = actual.__cause__
    return cadena


def _primer_codigo(exc: BaseException) -> int | None:
    """El primer codigo de estado HTTP al recorrer `exc`, su `__cause__`, etc."""
    for eslabon in _cadena(exc):
        codigo = _codigo_de(eslabon)
        if codigo is not None:
            return codigo
    return None


def es_reintentable(exc: BaseException) -> bool:
    """True si el error es un 429 o un 5xx, sea cual sea la clase de la excepcion.

    Decide el primer codigo de la cadena. Sin codigo en toda la cadena (un `ValueError`, un `ErrorDeModelo`) no es
    reintentable.
    """
    codigo = _primer_codigo(exc)
    return codigo is not None and (codigo == 429 or 500 <= codigo <= 599)


# Nombres de clase que indican una caida de red (httpx: TransportError cubre ConnectError, ReadTimeout...; requests:
# ConnectionError, Timeout; la biblioteca estandar: ConnectionError, TimeoutError). Se compara por nombre porque httpx
# y requests no son dependencias directas del proyecto: no se importan.
_NOMBRES_DE_RED = {"TransportError", "ConnectionError", "Timeout", "TimeoutError"}


def _es_de_red(exc: BaseException) -> bool:
    return any(
        clase.__name__ in _NOMBRES_DE_RED for eslabon in _cadena(exc) for clase in type(eslabon).__mro__
    )


def traducir_errores(agente: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """Envuelve un agente: 429 y 5xx -> `ErrorDeModelo`; otro 4xx o caida de red -> `ServicioNoDisponible`.

    Lo demas sale visible.
    """

    def traducido(entrada: Any) -> Any:
        try:
            return agente(entrada)
        except Exception as exc:
            if es_reintentable(exc):
                # Solo el nombre de la clase: el texto del error de un proveedor puede citar la solicitud (BR-9).
                raise ErrorDeModelo(f"error reintentable del modelo: {type(exc).__name__}") from exc
            codigo = _primer_codigo(exc)
            if (codigo is not None and 400 <= codigo <= 499) or (codigo is None and _es_de_red(exc)):
                raise ServicioNoDisponible(codigo) from exc
            raise

    return traducido
