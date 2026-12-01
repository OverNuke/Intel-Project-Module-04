"""Matriz impacto x urgencia (BR-3, FR-14, NFR-14). Portado de pruebas_sla.js."""

import pytest

from ariadna.dominio.prioridad import ResultadoPrioridad, calcular_prioridad

H2 = [
    ("Alto", "Alta", "Crítica", 4), ("Alto", "Media", "Alta", 8), ("Alto", "Baja", "Media", 24),
    ("Medio", "Alta", "Alta", 8), ("Medio", "Media", "Media", 24), ("Medio", "Baja", "Baja", 40),
    ("Bajo", "Alta", "Media", 24), ("Bajo", "Media", "Baja", 40), ("Bajo", "Baja", "Baja", 40),
]


@pytest.fixture(scope="module")
def matriz(leer_csv):
    return [f for f in leer_csv("matriz_prioridad.csv") if f["empresa_id"] == "ALFA"]


@pytest.mark.parametrize(("impacto", "urgencia", "prioridad", "horas"), H2)
def test_las_nueve_combinaciones(matriz, impacto, urgencia, prioridad, horas):
    assert calcular_prioridad(matriz, impacto, urgencia) == ResultadoPrioridad(prioridad, horas)


def test_compara_sin_acentos_ni_mayusculas(matriz):
    assert calcular_prioridad(matriz, " alto ", "ALTA").prioridad == "Crítica"


@pytest.mark.parametrize(
    ("impacto", "urgencia"), [("Extremo", "Alta"), (None, None), ("Alto", "")]
)
def test_sin_fila_no_hay_prioridad_por_defecto(matriz, impacto, urgencia):
    with pytest.raises(ValueError, match="matriz"):
        calcular_prioridad(matriz, impacto, urgencia)


@pytest.mark.parametrize("filas_a_quitar", [1, 9])
def test_matriz_incompleta_o_vacia(matriz, filas_a_quitar):
    with pytest.raises(ValueError, match="matriz"):
        calcular_prioridad(matriz[filas_a_quitar:], "Alto", "Alta")


@pytest.mark.parametrize("horas", ["abc", "", "0", "-4", None, "nan", "inf"])
def test_horas_no_validas(horas):
    filas = [{"impacto": "Alto", "urgencia": "Alta", "prioridad": "Crítica",
              "sla_horas_habiles": horas}]
    with pytest.raises(ValueError, match="sla"):
        calcular_prioridad(filas, "Alto", "Alta")
