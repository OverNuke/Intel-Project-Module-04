"""Fecha legible en espanol para los textos al usuario y los correos. Pura: no usa el reloj."""

from datetime import datetime

_DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
_MESES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)


def fecha_legible(fecha: datetime | str) -> str:
    """"miércoles 2 de diciembre de 2026 a las 10:00". Usa la hora local de la propia fecha."""
    if isinstance(fecha, str):
        try:
            fecha = datetime.fromisoformat(fecha)
        except ValueError as error:
            raise ValueError(f"no es una fecha valida: {fecha!r}") from error
    return (
        f"{_DIAS[fecha.weekday()]} {fecha.day} de {_MESES[fecha.month - 1]} de {fecha.year} "
        f"a las {fecha.hour:02d}:{fecha.minute:02d}"
    )
