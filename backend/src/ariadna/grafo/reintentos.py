"""Reintentos con respaldo (FR-27, FR-13, P-19). Ayudante propio, no `RetryPolicy`.

Razon: `RetryPolicy` reejecuta el nodo y, al agotarse, deja salir la excepcion de `invoke`;
aqui hace falta pasar a un SEGUNDO modelo y terminar en el nodo `transferir`. Ademas las
esperas se inyectan (`dormir`) y no se depende de `httpx`: se reintenta `ErrorDeModelo`,
una excepcion del puerto. Cualquier otra excepcion (un `TypeError` propio) sale visible.
"""

import time
from collections.abc import Callable, Sequence
from typing import Any

from ariadna.agentes.contratos import ErrorDeModelo, FallaDeModelo


def _identidad(salida: object) -> Any:
    return salida


def llamar_con_respaldo(
    principal: Callable[[Any], Any],
    respaldo: Callable[[Any], Any],
    entrada: object,
    *,
    esperas: Sequence[float],
    dormir: Callable[[float], None] = time.sleep,
    validar: Callable[[Any], Any] = _identidad,
) -> Any:
    """Principal: 1 intento y un reintento por cada elemento de `esperas`. Respaldo: 1 intento.

    `validar(salida)` lanza `ErrorDeModelo` si la salida esta fuera del catalogo (FR-13); eso
    cuenta como intento fallido. Devuelve lo que devuelva `validar`.
    Si todo falla lanza `FallaDeModelo`: el nodo la captura y transfiere (P-19).
    """
    for intento in range(len(esperas) + 1):
        if intento > 0:
            dormir(esperas[intento - 1])
        try:
            return validar(principal(entrada))
        except ErrorDeModelo:
            continue
    try:
        return validar(respaldo(entrada))
    except ErrorDeModelo as causa:
        raise FallaDeModelo("fallaron los reintentos y el respaldo") from causa
