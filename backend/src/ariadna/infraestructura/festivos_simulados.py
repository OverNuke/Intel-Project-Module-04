"""Proveedor de festivos simulado (sin red): una lista fija, o una falla a proposito (T-18)."""

from collections.abc import Iterable
from datetime import date


class FestivosSimulados:
    def __init__(self, fechas: Iterable[date] = (), *, fallar: bool = False) -> None:
        self._fechas = list(fechas)
        self.fallar = fallar
        self.consultas = 0

    def consultar(self, anio: int) -> list[date]:
        self.consultas += 1
        if self.fallar:
            raise RuntimeError("festivos no disponibles (falla simulada)")
        return [f for f in self._fechas if f.year == anio]
