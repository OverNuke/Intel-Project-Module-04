"""Fechas en espanol: la forma legible para usuario y correos, y las que no existen. Puro: no usa el reloj."""

import re
from datetime import date, datetime

from ariadna.dominio.texto import normalizar

_DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
_MESES = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio",
    "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
)
_NUMERO_DE_MES = {nombre: numero for numero, nombre in enumerate(_MESES, 1)} | {"setiembre": 9}
# "31 de febrero", con el año opcional ("de 2026", "del 2026").
_DIA_Y_MES = re.compile(rf"\b(\d{{1,2}})\s+de\s+({'|'.join(_NUMERO_DE_MES)})\b(?:\s+del?\s+(\d{{4}})\b)?")
_ANIO_BISIESTO = 2024  # sin año, el 29 de febrero se da por bueno


def fecha_imposible(texto: str) -> bool:
    """True si el texto nombra un dia que ese mes no tiene. Un texto sin "D de MES" nunca lo es."""
    for dia, mes, anio in _DIA_Y_MES.findall(normalizar(texto)):
        try:
            date(int(anio or _ANIO_BISIESTO), _NUMERO_DE_MES[mes], int(dia))
        except ValueError:
            return True
    return False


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
