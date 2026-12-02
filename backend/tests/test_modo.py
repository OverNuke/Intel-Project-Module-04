"""Prioridad critica y modo de registro (P-18; BR-5, BR-15). Funciones puras, sin modelo."""

import inspect

import pytest

from ariadna.dominio.modo import Modo, decidir_modo, es_critica

AUTONOMO_TI = [
    {"mesa": "TI", "categoria": "Software estandar", "modo": "automatico", "prioridad_max_autonoma": ""}
]


@pytest.fixture(scope="module")
def politica_alfa(leer_csv):
    return [f for f in leer_csv("politica_autonomia_v1.csv") if f["empresa_id"] == "ALFA"]


# --- es_critica


@pytest.mark.parametrize("valor", ["Crítica", "critica", "CRÍTICA", "  crítica "])
def test_es_critica_con_y_sin_acento_y_mayusculas(valor):
    assert es_critica(valor) is True


@pytest.mark.parametrize("valor", ["Alta", "Media", "Baja", "", "criticamente", None])
def test_los_demas_valores_no_son_criticos(valor):
    assert es_critica(valor) is False


# --- decidir_modo


def test_critica_transfiere_aunque_la_politica_diga_automatico():
    modo = decidir_modo(
        prioridad="Crítica", mesa="TI", categoria="Software estandar", politica=AUTONOMO_TI
    )
    assert modo == Modo.TRANSFERIR


def test_fila_automatica_y_prioridad_no_critica_es_automatico():
    modo = decidir_modo(
        prioridad="Media", mesa="TI", categoria="Software estandar", politica=AUTONOMO_TI
    )
    assert modo == Modo.AUTOMATICO


def test_sin_fila_el_valor_por_defecto_es_aprobar():
    modo = decidir_modo(prioridad="Alta", mesa="TI", categoria="Otra", politica=[])
    assert modo == Modo.APROBAR


def test_modo_desconocido_lanza_error():
    fila = [{"mesa": "TI", "categoria": "X", "modo": "quizas", "prioridad_max_autonoma": ""}]
    with pytest.raises(ValueError, match="quizas"):
        decidir_modo(prioridad="Media", mesa="TI", categoria="X", politica=fila)


# --- politica_autonomia_v1.csv (V1)


def test_v1_las_categorias_de_ti_van_a_aprobacion(politica_alfa):
    filas_ti = [f for f in politica_alfa if f["mesa"] == "TI"]
    assert filas_ti
    for fila in filas_ti:
        modo = decidir_modo(
            prioridad="Media", mesa="TI", categoria=fila["categoria"], politica=politica_alfa
        )
        assert modo == Modo.APROBAR, fila["categoria"]


def test_v1_ninguna_fila_da_automatico(politica_alfa):
    for fila in politica_alfa:
        modo = decidir_modo(
            prioridad="Baja", mesa=fila["mesa"], categoria=fila["categoria"], politica=politica_alfa
        )
        assert modo != Modo.AUTOMATICO, fila


@pytest.mark.parametrize("mesa", ["RH", "FIN", "COM", "OPS", "CLI", "SEG", "SIS"])
def test_v1_un_area_sensible_transfiere_con_cualquier_categoria(politica_alfa, mesa):
    modo = decidir_modo(
        prioridad="Baja", mesa=mesa, categoria="cualquiera", politica=politica_alfa
    )
    assert modo == Modo.TRANSFERIR


def test_v1_cuenta_comprometida_transfiere_pero_restablecer_contrasena_no(politica_alfa):
    def modo(categoria):
        return decidir_modo(
            prioridad="Media", mesa="ACC", categoria=categoria, politica=politica_alfa
        )

    assert modo("Cuenta comprometida o privilegios elevados") == Modo.TRANSFERIR
    assert modo("Restablecer contraseña o desbloquear cuenta") == Modo.APROBAR


# --- Forma

def test_el_modelo_no_aparece_en_ninguna_firma():
    for funcion in (es_critica, decidir_modo):
        nombres = set(inspect.signature(funcion).parameters)
        assert not nombres & {"modelo", "propuesta", "salida_modelo"}


def test_decidir_modo_solo_acepta_argumentos_por_nombre():
    with pytest.raises(TypeError):
        decidir_modo("Media", "TI", "X", [])  # type: ignore[misc]
