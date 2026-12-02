"""Otra area o fuera de alcance: mensaje de limite sin ticket (criterio 11; FR-12)."""

import pytest
from ayudas import armar_contexto, enviar

from ariadna.aplicacion.enviar_mensaje import Respuesta
from ariadna.dominio import mensajes

TEXTO = "Necesito que me paguen mi nomina de la quincena"


@pytest.fixture
def abrir(tmp_path):
    bancos = []

    def _abrir(**kwargs):
        banco = armar_contexto(tmp_path, **kwargs)
        bancos.append(banco)
        return banco

    yield _abrir
    for banco in bancos:
        banco.cerrar()


@pytest.mark.parametrize("area", ["RH", "FIN", "MTO", "COM"])
def test_una_solicitud_de_otra_area_recibe_el_mensaje_de_solo_ti(abrir, area):
    banco = abrir(guiones={"enrutador": [{"ruta": "solicitud", "area": area}]})
    respuesta = enviar(banco, TEXTO)
    assert respuesta == Respuesta(mensajes.otra_area(), "limite")
    assert banco.llamadas("enrutador") == (1, 0)
    for abajo in ("validador", "clasificador", "redactor"):
        assert banco.llamadas(abajo) == (0, 0)
    assert banco.tickets() == [] and banco.correos() == []
    assert banco.consulta("SELECT estado FROM aprobaciones") == []


def test_fuera_de_alcance_recibe_el_mensaje_de_limite(abrir):
    banco = abrir(guiones={"enrutador": [{"ruta": "fuera_de_alcance"}]})
    respuesta = enviar(banco, "¿Cuál es la capital de Francia?")
    assert respuesta == Respuesta(mensajes.fuera_de_alcance(), "limite")
    assert banco.tickets() == [] and banco.correos() == []


def test_fuera_de_alcance_gana_sobre_el_area(abrir):
    banco = abrir(guiones={"enrutador": [{"ruta": "fuera_de_alcance", "area": "RH"}]})
    assert enviar(banco, TEXTO).respuesta == mensajes.fuera_de_alcance()


def test_el_limite_queda_en_la_medicion(abrir):
    banco = abrir(guiones={"enrutador": [{"ruta": "solicitud", "area": "RH"}]})
    enviar(banco, TEXTO)
    assert banco.consulta("SELECT ruta, categoria_final, decision_aprobacion FROM medicion") == [
        ("solicitud", None, None)
    ]


def test_un_hilo_que_termino_en_limite_responde_cerrado(abrir):
    banco = abrir(guiones={"enrutador": [{"ruta": "solicitud", "area": "RH"}]})
    enviar(banco, TEXTO)
    assert enviar(banco, "gracias", id_mensaje="m2") == Respuesta(mensajes.hilo_cerrado(), "cerrado")
