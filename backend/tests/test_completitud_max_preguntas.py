"""El tope de preguntas es un parametro (spec 005 C2; SRS BR-14(b), FR-10).

`evaluar_completitud` compara contra `max_preguntas`; sin el parametro el tope es 3 (el de siempre).
El rango valido (1 a 15) lo valida quien carga la configuracion, no el dominio.
"""

import pytest

from ariadna.dominio.completitud import (
    MAX_PREGUNTAS,
    MAX_PREGUNTAS_MINIMO,
    MAX_PREGUNTAS_TECHO,
    Clasificacion,
    Estado,
    Extraccion,
    evaluar_completitud,
)

CATALOGO = [
    {"categoria": "Red y VPN", "subcategoria": "VPN",
     "campos_obligatorios": "sistema_operativo|tipo_conexion|mensaje_error|desde_cuando",
     "sensible": "no"},
]
FALTA_SISTEMA = {"sistema_operativo": None, "tipo_conexion": "casa",
                 "mensaje_error": "credenciales invalidas", "desde_cuando": "9:00"}
CLASIFICACION = Clasificacion("Red y VPN", "VPN", "Medio", "Media")


def evaluar(hechas, **kwargs):
    return evaluar_completitud(
        CATALOGO, Extraccion(FALTA_SISTEMA, ["sistema_operativo"], "¿Que sistema operativo usas?"),
        CLASIFICACION, hechas, **kwargs,
    )


def test_los_extremos_del_rango_y_el_valor_por_defecto():
    assert (MAX_PREGUNTAS_MINIMO, MAX_PREGUNTAS, MAX_PREGUNTAS_TECHO) == (1, 3, 15)


@pytest.mark.parametrize("maximo", [1, 3, 7, 15])
def test_pregunta_mientras_las_hechas_sean_menos_que_el_maximo(maximo):
    resultado = evaluar(maximo - 1, max_preguntas=maximo)
    assert resultado.estado == Estado.FALTAN_DATOS
    assert resultado.preguntas_hechas == maximo  # esta es la ultima pregunta permitida


@pytest.mark.parametrize("maximo", [1, 3, 7, 15])
def test_al_llegar_al_maximo_transfiere_con_preguntas_agotadas(maximo):
    resultado = evaluar(maximo, max_preguntas=maximo)
    assert resultado.estado == Estado.TRANSFERIR
    assert resultado.motivo == "preguntas_agotadas"
    assert resultado.faltantes == ("sistema_operativo",)
    assert resultado.pregunta is None


def test_pasado_el_maximo_sigue_transfiriendo():
    assert evaluar(9, max_preguntas=7).estado == Estado.TRANSFERIR


def test_un_maximo_mayor_que_3_pregunta_donde_antes_se_transfería():
    assert evaluar(3).estado == Estado.TRANSFERIR  # sin el parametro: el tope de siempre
    assert evaluar(3, max_preguntas=7).estado == Estado.FALTAN_DATOS


def test_con_todo_completo_el_maximo_no_importa():
    completos = {**FALTA_SISTEMA, "sistema_operativo": "Windows 11"}
    resultado = evaluar_completitud(
        CATALOGO, Extraccion(completos, [], None), CLASIFICACION, 99, max_preguntas=1
    )
    assert resultado.estado == Estado.COMPLETO
