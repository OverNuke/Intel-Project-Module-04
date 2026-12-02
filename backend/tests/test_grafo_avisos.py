"""Avisos por hilo y tipo dentro del grafo (criterio 18; P-8, D-17, H-8)."""

import pytest
from ayudas import armar_contexto, enviar

from ariadna.aplicacion.enviar_mensaje import Respuesta, configuracion_de_hilo
from ariadna.dominio import mensajes
from ariadna.grafo.nodos import crear_nodos

FUEGO = "Hay fuego en la bodega"


def estado_de(banco, id_hilo="h1"):
    return dict(banco.ctx.grafo.get_state(configuracion_de_hilo(id_hilo)).values)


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


def test_una_emergencia_envia_un_correo_registra_la_activacion_y_responde(abrir):
    banco = abrir()
    respuesta = enviar(banco, FUEGO)
    assert respuesta.resultado == "transferido" and "911" in respuesta.respuesta
    assert [c["tipo"] for c in banco.correos()] == ["emergencia"]
    assert banco.consulta("SELECT tipo FROM avisos_enviados") == [("emergencia",)]
    assert banco.consulta("SELECT COUNT(*) FROM activaciones") != [(0,)]  # la activacion quedo registrada


def test_el_mismo_tipo_en_el_mismo_hilo_no_envia_otro_correo_pero_el_usuario_recibe_respuesta(abrir):
    banco = abrir()
    enviar(banco, FUEGO)
    estado = estado_de(banco)
    nodos = crear_nodos(**banco.deps)
    segunda = nodos["transferir"](estado)  # una segunda activacion del mismo tipo en el hilo
    assert len(banco.correos()) == 1
    assert segunda["respuesta"] == estado["respuesta"] and "911" in segunda["respuesta"]  # sigue respondiendo
    assert "No pude avisar" not in segunda["respuesta"]  # el aviso ya habia salido: se afirma con verdad


def test_un_envio_que_falla_no_cuenta_como_enviado_y_la_respuesta_no_afirma_que_se_aviso(abrir):
    banco = abrir(fallos_de_envio=1)
    respuesta = enviar(banco, FUEGO)
    assert respuesta.resultado == "transferido"
    assert "No pude avisar" in respuesta.respuesta  # D-17
    assert banco.correos() == []  # nada salio
    assert banco.consulta("SELECT * FROM avisos_enviados") == []  # y no se marco como enviado
    assert "911" in respuesta.respuesta  # el numero de emergencia se da de todos modos


def test_el_envio_fallido_se_reintenta_en_la_siguiente_activacion(abrir):
    banco = abrir(fallos_de_envio=1)
    enviar(banco, FUEGO)
    estado = estado_de(banco)
    nodos = crear_nodos(**banco.deps)
    reintento = nodos["transferir"](estado)
    assert [c["tipo"] for c in banco.correos()] == ["emergencia"]  # ahora si salio, una sola vez
    assert banco.consulta("SELECT tipo FROM avisos_enviados") == [("emergencia",)]
    assert "No pude avisar" not in reintento["respuesta"]
    nodos["transferir"](estado)
    assert len(banco.correos()) == 1  # y a partir de aqui ya no se repite


def test_dos_hilos_distintos_con_la_misma_activacion_envian_dos_correos(abrir):
    # H-8, limite declarado: la deduplicacion es por hilo, no por persona ni por incidente.
    banco = abrir()
    enviar(banco, FUEGO, id_hilo="h1", id_mensaje="m1")
    enviar(banco, FUEGO, id_hilo="h2", id_mensaje="m2")
    assert [c["tipo"] for c in banco.correos()] == ["emergencia", "emergencia"]
    assert sorted(f[0] for f in banco.consulta("SELECT id_hilo FROM avisos_enviados")) == ["h1", "h2"]


def test_tipos_distintos_en_el_mismo_hilo_si_envian_cada_uno(abrir):
    banco = abrir()
    enviar(banco, FUEGO)
    banco.db.marcar_aviso("ALFA", "h1", "juridico")  # otro tipo ya marcado no afecta al de emergencia
    assert banco.db.aviso_enviado("ALFA", "h1", "emergencia") is True
    assert banco.db.aviso_enviado("ALFA", "h1", "perdida") is False


def test_la_tabla_de_avisos_solo_tiene_envios_exitosos(abrir):
    banco = abrir(fallos_de_envio=2)
    enviar(banco, FUEGO, id_hilo="h1", id_mensaje="m1")  # falla
    enviar(banco, FUEGO, id_hilo="h2", id_mensaje="m2")  # falla
    assert banco.consulta("SELECT * FROM avisos_enviados") == [] and banco.correos() == []
    enviar(banco, FUEGO, id_hilo="h3", id_mensaje="m3")  # sale
    assert banco.consulta("SELECT id_hilo FROM avisos_enviados") == [("h3",)]
    assert len(banco.correos()) == 1
    assert Respuesta(mensajes.hilo_cerrado(), "cerrado") == enviar(banco, "hola", id_hilo="h1", id_mensaje="m4")
