"""Prioridad critica y modo de registro (P-18; BR-5, BR-15, FR-32).

Funciones puras: el modelo no aparece en ninguna firma, asi que no puede decidir el modo.
V1 solo ejecuta `politica_autonomia_v1`. Si esta funcion devolviera `AUTOMATICO`,
el grafo falla con un error claro (el modo autonomo es V2).
`prioridad_max_autonoma` tambien es de V2 y aqui no se lee.
"""

from collections.abc import Mapping, Sequence
from enum import StrEnum

from ariadna.dominio.texto import normalizar

_TODA_EL_AREA = "(toda el area)"


class Modo(StrEnum):
    APROBAR = "aprobar"
    TRANSFERIR = "transferir"
    AUTOMATICO = "automatico"


# El SRS dice "autonomo" y la spec dice `automatico`; la tabla puede traer cualquiera.
_MODOS = {
    "aprobar": Modo.APROBAR,
    "transferir": Modo.TRANSFERIR,
    "automatico": Modo.AUTOMATICO,
    "autonomo": Modo.AUTOMATICO,
}


def _clave(valor: str | None) -> str:
    return normalizar(valor).strip()


def es_critica(prioridad: str | None) -> bool:
    return _clave(prioridad) == "critica"


def _fila_de_politica(
    politica: Sequence[Mapping[str, str]], mesa: str, categoria: str
) -> Mapping[str, str] | None:
    """La fila exacta de la categoria gana sobre la de toda el area."""
    por_categoria = por_area = None
    for fila in politica:
        if _clave(fila["mesa"]) != _clave(mesa):
            continue
        if _clave(fila["categoria"]) == _clave(categoria):
            por_categoria = por_categoria or fila
        elif _clave(fila["categoria"]) == _TODA_EL_AREA:
            por_area = por_area or fila
    return por_categoria or por_area


def decidir_modo(
    *,
    prioridad: str | None,
    mesa: str,
    categoria: str,
    politica: Sequence[Mapping[str, str]],
) -> Modo:
    """`politica` son las filas de UNA empresa (BR-16). Sin fila, aprobacion (BR-5)."""
    if es_critica(prioridad):  # BR-15(b): ninguna politica lo cambia (D-05)
        return Modo.TRANSFERIR
    fila = _fila_de_politica(politica, mesa, categoria)
    if fila is None:
        return Modo.APROBAR
    modo = _MODOS.get(_clave(fila["modo"]))
    if modo is None:
        raise ValueError(f"modo de politica desconocido: {fila['modo']!r}")
    return modo
