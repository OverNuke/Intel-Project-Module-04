"""Fecha limite en horas habiles (BR-4, FR-16, FR-17, NFR-15).

Porta sumarHorasHabiles de nodo_prioridad_sla.js. Los festivos llegan como
parametro: consultarlos no es asunto del dominio.

Limite: la aritmetica es de "hora de reloj". Solo esta verificada para
America/Mexico_City, que no cambia de horario.
"""

import math
import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

NOTA_SIN_FESTIVOS = "SLA calculado sin festivos"
_MAXIMO_DE_DIAS = 400
_HORA = re.compile(r"([0-9]{1,2}):([0-9]{2})")


@dataclass(frozen=True)
class Calendario:
    """Jornada de lunes a viernes. Las horas son minutos desde la medianoche."""

    zona: ZoneInfo
    inicio: int
    fin: int
    comida_inicio: int
    comida_fin: int


@dataclass(frozen=True)
class FechaLimite:
    fecha_limite: datetime
    nota_sla: str


def _a_minutos(fila: Mapping[str, str], campo: str) -> int:
    texto = str(fila.get(campo) or "").strip()
    # fullmatch exige que coincida el texto completo ("$" admitiria un salto final).
    coincidencia = _HORA.fullmatch(texto)
    if coincidencia:
        minutos = int(coincidencia[1]) * 60 + int(coincidencia[2])
        if minutos <= 24 * 60:
            return minutos
    raise ValueError(f"Calendario no valido: {campo}={texto!r}")


def calendario_desde_fila(fila: Mapping[str, str]) -> Calendario:
    dias = str(fila.get("dias") or "").strip().upper()
    if dias != "L-V":
        raise ValueError(f"Calendario no valido: dias={dias!r} (solo L-V)")
    nombre_zona = str(fila.get("zona_horaria") or "").strip()
    try:
        zona = ZoneInfo(nombre_zona)
    except (KeyError, ValueError) as error:
        raise ValueError(f"Calendario no valido: zona {nombre_zona!r}") from error
    calendario = Calendario(
        zona=zona,
        inicio=_a_minutos(fila, "inicio"),
        fin=_a_minutos(fila, "fin"),
        comida_inicio=_a_minutos(fila, "comida_inicio"),
        comida_fin=_a_minutos(fila, "comida_fin"),
    )
    if not (calendario.inicio < calendario.comida_inicio
            <= calendario.comida_fin < calendario.fin):
        raise ValueError("Calendario no valido: horas incoherentes")
    return calendario


def _a_las(dia: datetime, minutos: int) -> datetime:
    medianoche = dia.replace(hour=0, minute=0, second=0, microsecond=0)
    return medianoche + timedelta(minutes=minutos)


def _minuto_del_dia(momento: datetime) -> int:
    return momento.hour * 60 + momento.minute


def sumar_horas_habiles(
    inicio: datetime, horas: float, festivos: Collection[date], calendario: Calendario
) -> datetime:
    """Suma horas habiles a `inicio`, que debe traer zona horaria.

    1. El inicio avanza al siguiente momento habil.
    2. Se suma por tramos que terminan en la comida o al final de la jornada;
       si el vencimiento cae justo al final de un tramo, se queda ahi.
    """
    if not math.isfinite(horas) or horas <= 0:
        raise ValueError(f"Horas de SLA no validas: {horas}")
    if inicio.utcoffset() is None:
        raise ValueError("Inicio no valido: falta la zona horaria")
    # Un datetime es subclase de date y nunca seria igual a un date: se rechaza.
    if any(type(festivo) is not date for festivo in festivos):
        raise TypeError("los festivos deben ser objetos date")

    actual = inicio.astimezone(calendario.zona).replace(microsecond=0)
    tope = _a_las(actual, 0) + timedelta(days=_MAXIMO_DE_DIAS)
    error_de_tope = f"El SLA supera el tope de {_MAXIMO_DE_DIAS} dias"

    def es_habil(momento: datetime) -> bool:
        # weekday(): lunes es 0 y sabado es 5.
        return momento.weekday() < 5 and momento.date() not in festivos

    def siguiente_dia_habil(momento: datetime) -> datetime:
        dia = _a_las(momento, 0) + timedelta(days=1)
        while not es_habil(dia):
            dia += timedelta(days=1)
            if dia > tope:
                raise ValueError(error_de_tope)
        return _a_las(dia, calendario.inicio)

    # Regla 1
    minuto = _minuto_del_dia(actual)
    if not es_habil(actual) or minuto >= calendario.fin:
        actual = siguiente_dia_habil(actual)
    elif minuto < calendario.inicio:
        actual = _a_las(actual, calendario.inicio)
    elif calendario.comida_inicio <= minuto < calendario.comida_fin:
        actual = _a_las(actual, calendario.comida_fin)

    # Regla 2
    resto = horas * 60
    while True:
        if actual > tope:
            raise ValueError(error_de_tope)
        minuto = _minuto_del_dia(actual)
        antes_de_comer = minuto < calendario.comida_inicio
        libre = (calendario.comida_inicio if antes_de_comer else calendario.fin) - minuto
        if resto <= libre:
            return actual + timedelta(minutes=resto)
        resto -= libre
        if antes_de_comer:
            actual = _a_las(actual, calendario.comida_fin)
        else:
            actual = siguiente_dia_habil(actual)


def calcular_fecha_limite(
    recibido_en: str,
    horas: float,
    festivos: Collection[date] | None,
    calendario: Calendario,
) -> FechaLimite:
    """`festivos=None` significa que la consulta fallo (FR-16)."""
    try:
        recibido = datetime.fromisoformat(recibido_en)
    except (TypeError, ValueError) as error:
        raise ValueError(f"recibido_en no valido: {recibido_en!r}") from error
    if recibido.utcoffset() is None:
        raise ValueError(f"recibido_en no valido: falta la zona en {recibido_en!r}")

    fallo = festivos is None
    fecha_limite = sumar_horas_habiles(
        recibido, horas, set() if fallo else festivos, calendario
    )
    return FechaLimite(fecha_limite, NOTA_SIN_FESTIVOS if fallo else "")
