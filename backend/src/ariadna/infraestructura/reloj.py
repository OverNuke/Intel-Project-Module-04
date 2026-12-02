"""Relojes: el del sistema y uno fijo que avanza a mano (las pruebas no usan la hora real)."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo


class RelojSistema:
    def __init__(self, zona: ZoneInfo) -> None:
        self._zona = zona

    def ahora(self) -> datetime:
        return datetime.now(self._zona)


class RelojFijo:
    def __init__(self, inicio: datetime) -> None:
        if inicio.tzinfo is None:
            raise ValueError("el reloj necesita una fecha con zona horaria")
        self._ahora = inicio

    def ahora(self) -> datetime:
        return self._ahora

    def avanzar(self, delta: timedelta) -> None:
        self._ahora += delta
