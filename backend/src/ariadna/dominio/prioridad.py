"""Prioridad y horas de SLA (BR-3, FR-14).

Porta calcularPrioridad de nodo_prioridad_sla.js. La prioridad sale SOLO de la
matriz de la empresa: el modelo propone impacto y urgencia, nunca la prioridad.
"""

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from ariadna.dominio.texto import normalizar


@dataclass(frozen=True)
class ResultadoPrioridad:
    prioridad: str
    sla_horas: float


def _clave(valor: str | None) -> str:
    return normalizar(valor).strip()


def calcular_prioridad(
    filas: Sequence[Mapping[str, str]], impacto: str, urgencia: str
) -> ResultadoPrioridad:
    """`filas` es la matriz de UNA empresa (BR-16)."""
    buscada = (_clave(impacto), _clave(urgencia))
    fila = next(
        (f for f in filas if (_clave(f["impacto"]), _clave(f["urgencia"])) == buscada),
        None,
    )
    if fila is None:
        raise ValueError(
            f"sin fila en la matriz para impacto={impacto!r} urgencia={urgencia!r}"
        )

    texto = fila["sla_horas_habiles"]
    try:
        horas = float(texto)
    except (TypeError, ValueError):
        horas = math.nan
    if not math.isfinite(horas) or horas <= 0:
        raise ValueError(f"sla_horas_habiles no valido en la matriz: {texto!r}")
    return ResultadoPrioridad(prioridad=fila["prioridad"], sla_horas=horas)
