"""P-17 (criterio 21): evidencia omitida por privacidad agrega la linea de contacto al aviso."""

import pytest
from ayudas import armar_contexto, enviar

from ariadna.aplicacion.enviar_mensaje import configuracion_de_hilo
from ariadna.dominio import mensajes
from ariadna.grafo.estado import activaciones_desde_dicts

OMITIDA = "la clave es que hay fuego en bodega"  # la evidencia caeria dentro de la parte ocultada
ENMASCARADA = "mi contraseña es ZXQ7731marcador y hay fuego en la bodega"  # la evidencia sale enmascarada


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


def linea_esperada(banco):
    valores = banco.ctx.grafo.get_state(configuracion_de_hilo("h1")).values
    return mensajes.linea_evidencia_omitida(activaciones_desde_dicts(valores["evaluacion"]))


def test_con_evidencia_omitida_el_correo_lleva_la_linea_de_contacto(abrir):
    banco = abrir()
    enviar(banco, OMITIDA)
    linea = linea_esperada(banco)
    assert linea  # la activacion si trae evidencia omitida
    (correo,) = banco.correos()
    assert linea in correo["cuerpo"]


def test_con_evidencia_enmascarada_pero_no_omitida_no_hay_linea(abrir):
    banco = abrir()
    enviar(banco, ENMASCARADA)
    assert linea_esperada(banco) is None
    (correo,) = banco.correos()
    assert "contactar" not in correo["cuerpo"].lower() or "ocultad" not in correo["cuerpo"].lower()


def test_la_linea_aparece_una_sola_vez(abrir):
    banco = abrir()
    enviar(banco, OMITIDA)
    linea = linea_esperada(banco)
    assert banco.correos()[0]["cuerpo"].count(linea) == 1
