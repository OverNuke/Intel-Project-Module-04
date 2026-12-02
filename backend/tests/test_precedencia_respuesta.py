"""P-15: en la respuesta a una pregunta, la bandera `vacio` se ignora."""

import pytest

from ariadna.dominio.guardian import Bandera, guardar
from ariadna.dominio.riesgo import (
    Activacion,
    EvaluacionRiesgo,
    Fuente,
    Salida,
    TipoRiesgo,
    decidir_precedencia,
)

SIN_RIESGO = EvaluacionRiesgo()


def _evaluacion(tipo: TipoRiesgo) -> EvaluacionRiesgo:
    return EvaluacionRiesgo((Activacion(None, tipo, "evidencia fija", Fuente.LISTA, None),))


@pytest.mark.parametrize("texto", ["no", "si", "10", "ok"])
def test_el_guardian_marca_vacias_las_respuestas_cortas(texto):
    # Sirve de ancla: si esto cambia, P-15 deja de ser necesario.
    assert guardar(texto).bandera == Bandera.VACIO


@pytest.mark.parametrize("texto", ["no", "si", "10"])
def test_respuesta_corta_continua_con_es_respuesta(texto):
    bandera = guardar(texto).bandera
    assert decidir_precedencia(SIN_RIESGO, bandera, es_respuesta=True) == Salida.CONTINUAR


def test_primer_mensaje_vacio_sigue_siendo_vacio():
    assert decidir_precedencia(SIN_RIESGO, Bandera.VACIO) == Salida.VACIO
    assert decidir_precedencia(SIN_RIESGO, Bandera.VACIO, es_respuesta=False) == Salida.VACIO


def test_bloqueado_sigue_valiendo_en_una_respuesta():
    assert (
        decidir_precedencia(SIN_RIESGO, Bandera.BLOQUEADO, es_respuesta=True) == Salida.BLOQUEADO
    )


def test_emergencia_y_escalamiento_siguen_valiendo_en_una_respuesta():
    assert (
        decidir_precedencia(_evaluacion(TipoRiesgo.EMERGENCIA), Bandera.VACIO, es_respuesta=True)
        == Salida.EMERGENCIA
    )
    assert (
        decidir_precedencia(_evaluacion(TipoRiesgo.LEGAL), Bandera.VACIO, es_respuesta=True)
        == Salida.ESCALAMIENTO
    )


def test_es_respuesta_solo_se_pasa_por_nombre():
    with pytest.raises(TypeError):
        decidir_precedencia(SIN_RIESGO, Bandera.VACIO, True)  # type: ignore[misc]
