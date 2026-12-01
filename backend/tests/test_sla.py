"""Fecha limite en horas habiles (BR-4, FR-16, FR-17, NFR-15).

Portado de pruebas_sla.js. Los festivos son fijos: sin red.
"""

from datetime import date, datetime

import pytest

from ariadna.dominio.sla import (
    NOTA_SIN_FESTIVOS,
    calcular_fecha_limite,
    calendario_desde_fila,
    sumar_horas_habiles,
)

# 16-nov (Revolucion), Navidad y Anio Nuevo.
FESTIVOS = {date(2026, 11, 16), date(2026, 12, 25), date(2027, 1, 1)}


@pytest.fixture(scope="module")
def fila_calendario(leer_csv):
    return next(
        f for f in leer_csv("calendarios.csv")
        if f["empresa_id"] == "ALFA" and f["mesa"] == "TI"
    )


@pytest.fixture(scope="module")
def calendario(fila_calendario):
    return calendario_desde_fila(fila_calendario)


def limite(calendario, recibido_en, horas, festivos=FESTIVOS):
    return calcular_fecha_limite(recibido_en, horas, festivos, calendario).fecha_limite.isoformat()


@pytest.mark.parametrize(
    ("recibido", "horas", "esperado"),
    [
        # NFR-15: mismo dia, fin de semana, festivo
        ("2026-11-18T09:00:00-06:00", 4, "2026-11-18T13:00:00-06:00"),
        ("2026-11-27T16:00:00-06:00", 8, "2026-11-30T16:00:00-06:00"),
        ("2026-11-20T16:00:00-06:00", 8, "2026-11-23T16:00:00-06:00"),
        ("2026-12-24T16:00:00-06:00", 8, "2026-12-28T16:00:00-06:00"),  # T-20
        ("2026-11-17T09:12:00-06:00", 8, "2026-11-18T09:12:00-06:00"),
        ("2026-11-21T10:00:00-06:00", 4, "2026-11-23T13:00:00-06:00"),  # sabado
        ("2026-11-18T14:30:00-06:00", 4, "2026-11-19T10:00:00-06:00"),  # comida
        ("2026-11-18T14:00:00-06:00", 4, "2026-11-19T10:00:00-06:00"),
        ("2026-11-18T18:00:00-06:00", 4, "2026-11-19T13:00:00-06:00"),
        ("2026-11-18T09:00:00-06:00", 8, "2026-11-18T18:00:00-06:00"),  # fin exacto
        ("2026-11-18T09:00:00-06:00", 5, "2026-11-18T14:00:00-06:00"),  # fin del tramo
        ("2026-11-18T07:30:00-06:00", 4, "2026-11-18T13:00:00-06:00"),
        ("2026-11-16T10:00:00-06:00", 4, "2026-11-17T13:00:00-06:00"),  # en festivo
        ("2026-11-18T15:00:00Z", 4, "2026-11-18T13:00:00-06:00"),
        ("2026-12-24T22:00:00.000Z", 8, "2026-12-28T16:00:00-06:00"),
        ("2026-12-28T09:00:00-06:00", 40, "2027-01-04T18:00:00-06:00"),  # cambio de anio
        ("2026-11-23T09:00:00-06:00", 24, "2026-11-25T18:00:00-06:00"),
    ],
)
def test_fecha_limite(calendario, recibido, horas, esperado):
    assert limite(calendario, recibido, horas) == esperado


@pytest.mark.parametrize("recibido", ["2026-07-15T09:00:00-06:00", "2026-07-15T15:00:00Z"])
def test_en_julio_mexico_sigue_en_menos_seis(calendario, recibido):
    # Con una base de zonas antigua habria horario de verano (-05:00).
    assert limite(calendario, recibido, 4) == "2026-07-15T13:00:00-06:00"


def test_sin_festivos_se_calcula_y_no_se_anota(calendario):
    resultado = calcular_fecha_limite("2026-12-24T16:00:00-06:00", 8, set(), calendario)
    assert resultado.fecha_limite.isoformat() == "2026-12-25T16:00:00-06:00"
    assert resultado.nota_sla == ""


def test_si_la_consulta_de_festivos_fallo_se_anota(calendario):
    resultado = calcular_fecha_limite("2026-12-24T16:00:00-06:00", 8, None, calendario)
    assert resultado.fecha_limite.isoformat() == "2026-12-25T16:00:00-06:00"
    assert resultado.nota_sla == NOTA_SIN_FESTIVOS == "SLA calculado sin festivos"


@pytest.mark.parametrize("festivos", [{"2026-11-16"}, {datetime(2026, 11, 16)}])
def test_festivos_de_otro_tipo_no_se_ignoran_en_silencio(calendario, festivos):
    with pytest.raises(TypeError):
        calcular_fecha_limite("2026-11-18T09:00:00-06:00", 4, festivos, calendario)


@pytest.mark.parametrize(
    ("recibido", "horas", "esperado"),
    [
        # Como en U3, los segundos no cuentan al medir un tramo.
        ("2026-11-18T09:00:30-06:00", 4, "2026-11-18T13:00:30-06:00"),
        ("2026-11-18T15:00:30-06:00", 3, "2026-11-18T18:00:30-06:00"),
        ("2026-11-18T09:00:00.999-06:00", 4, "2026-11-18T13:00:00-06:00"),
    ],
)
def test_segundos_como_en_u3(calendario, recibido, horas, esperado):
    assert limite(calendario, recibido, horas) == esperado


@pytest.mark.parametrize(
    "recibido", ["ayer por la tarde", "", None, "2026-11-18T09:00:00", "2026-11-18"]
)
def test_recibido_en_no_valido(calendario, recibido):
    # Diferencia con U3: una fecha sin zona se rechaza.
    with pytest.raises(ValueError, match="recibido_en"):
        calcular_fecha_limite(recibido, 4, set(), calendario)


def test_tope_de_400_dias(calendario):
    inicio = datetime.fromisoformat("2026-11-18T09:00:00-06:00")
    with pytest.raises(ValueError, match="400"):
        sumar_horas_habiles(inicio, 8 * 500, set(), calendario)
    assert sumar_horas_habiles(inicio, 8 * 200, set(), calendario) > inicio


@pytest.mark.parametrize("horas", [0, -1, float("nan"), float("inf")])
def test_horas_no_validas(calendario, horas):
    with pytest.raises(ValueError, match="[Hh]oras"):
        calcular_fecha_limite("2026-11-18T09:00:00-06:00", horas, set(), calendario)


def test_el_inicio_debe_tener_zona(calendario):
    with pytest.raises(ValueError, match="[Ii]nicio"):
        sumar_horas_habiles(datetime(2026, 11, 18, 9), 4, set(), calendario)


@pytest.mark.parametrize(
    "cambio",
    [
        {"inicio": "xx"},
        {"inicio": "09:00\n09:00"},
        {"fin": "25:00"},
        {"zona_horaria": "No/Existe"},
        {"zona_horaria": ""},
        {"dias": "L-S"},
        {"comida_inicio": "08:00"},
    ],
)
def test_calendario_no_valido(fila_calendario, cambio):
    with pytest.raises(ValueError, match="Calendario"):
        calendario_desde_fila({**fila_calendario, **cambio})
