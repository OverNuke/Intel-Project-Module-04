"""Fecha legible para el usuario y los correos (FR-24). Pura: no consulta el reloj."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from ariadna.dominio.fechas import fecha_legible

MEXICO = ZoneInfo("America/Mexico_City")


def test_formato_con_dia_de_la_semana_mes_y_hora():
    assert fecha_legible(datetime(2026, 12, 2, 10, 0, tzinfo=MEXICO)) == (
        "miércoles 2 de diciembre de 2026 a las 10:00"
    )


@pytest.mark.parametrize(
    ("fecha", "esperado"),
    [
        (datetime(2026, 12, 7, 9, 5), "lunes 7 de diciembre de 2026 a las 09:05"),
        (datetime(2027, 1, 1, 18, 30), "viernes 1 de enero de 2027 a las 18:30"),
        (datetime(2026, 3, 31, 0, 0), "martes 31 de marzo de 2026 a las 00:00"),
        (datetime(2026, 7, 4, 23, 59), "sábado 4 de julio de 2026 a las 23:59"),
        (datetime(2026, 11, 29, 12, 0), "domingo 29 de noviembre de 2026 a las 12:00"),
        (datetime(2026, 5, 7, 12, 0), "jueves 7 de mayo de 2026 a las 12:00"),
    ],
)
def test_nombres_en_espanol(fecha, esperado):
    assert fecha_legible(fecha) == esperado


def test_acepta_un_texto_iso_y_conserva_la_hora_local_de_su_desfase():
    assert fecha_legible("2026-12-02T10:00:00-06:00") == "miércoles 2 de diciembre de 2026 a las 10:00"


def test_un_texto_que_no_es_fecha_falla_claro():
    with pytest.raises(ValueError, match="fecha"):
        fecha_legible("mañana")
