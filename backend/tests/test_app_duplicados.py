"""Duplicados (criterio 17; BR-7, FR-26): el mismo id_mensaje no produce otro ticket ni otra respuesta."""

import sqlite3

import pytest
from ayudas import armar_contexto, enviar, guion_vpn

from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.aplicacion.enviar_mensaje import Respuesta
from ariadna.dominio import mensajes

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
PREGUNTA = "¿Desde cuándo no puedes conectarte a la VPN?"


def checkpoints(banco) -> int:
    conexion = sqlite3.connect(banco.ruta_estado)
    try:
        return conexion.execute("SELECT COUNT(*) FROM checkpoints").fetchone()[0]
    finally:
        conexion.close()


def con_una_pregunta():
    guion = guion_vpn()
    sin_fecha = {"sistema_operativo": "Windows 11", "tipo_conexion": "VPN",
                 "mensaje_error": "tiempo agotado", "desde_cuando": None}
    completo = {**sin_fecha, "desde_cuando": "10"}
    guion["validador"] = [
        {"categoria_candidata": "Red y VPN", "campos": sin_fecha, "faltantes": ["desde_cuando"], "pregunta": PREGUNTA},
        {"categoria_candidata": "Red y VPN", "campos": completo, "faltantes": [], "pregunta": None},
    ]
    guion["clasificador"] = guion["clasificador"] * 2
    return guion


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


def test_el_mismo_primer_mensaje_dos_veces_da_una_sola_respuesta_y_no_toca_el_grafo(abrir):
    banco = abrir(guiones=guion_vpn())
    primera = enviar(banco, TEXTO_VPN, id_mensaje="m1")
    antes = (checkpoints(banco), banco.total_llamadas(), len(banco.correos()))
    segunda = enviar(banco, TEXTO_VPN, id_mensaje="m1")
    assert segunda.respuesta == primera.respuesta
    assert (checkpoints(banco), banco.total_llamadas(), len(banco.correos())) == antes


def test_el_mismo_mensaje_como_respuesta_a_una_pregunta_no_reanuda_otra_vez(abrir):
    banco = abrir(guiones=con_una_pregunta())
    enviar(banco, TEXTO_VPN, id_mensaje="m1")
    primera = enviar(banco, "10", id_mensaje="m2")
    antes = (checkpoints(banco), banco.total_llamadas())
    repetida = enviar(banco, "10", id_mensaje="m2")
    assert repetida.respuesta == primera.respuesta == mensajes.espera_aprobacion()
    assert (checkpoints(banco), banco.total_llamadas()) == antes
    assert banco.llamadas("validador") == (2, 0)


def test_un_mensaje_repetido_durante_la_aprobacion_devuelve_la_misma_respuesta(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, TEXTO_VPN, id_mensaje="m1")
    primera = enviar(banco, "¿ya la aprobaron?", id_mensaje="m2")
    repetida = enviar(banco, "¿ya la aprobaron?", id_mensaje="m2")
    assert repetida.respuesta == primera.respuesta == mensajes.espera_aprobacion()


def test_el_ticket_es_uno_aunque_todo_se_repita(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, TEXTO_VPN, id_mensaje="m1")
    enviar(banco, TEXTO_VPN, id_mensaje="m1")
    decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    repetida = decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    enviar(banco, TEXTO_VPN, id_mensaje="m1")
    assert repetida.aplicada is False
    assert banco.consulta("SELECT COUNT(*) FROM tickets") == [(1,)]
    assert banco.db.ultimo_consecutivo("ALFA", "TI", 2026) == 1


def test_el_duplicado_de_un_mensaje_del_hilo_ya_cerrado_devuelve_lo_que_se_dijo(abrir):
    banco = abrir(guiones=guion_vpn())
    primera = enviar(banco, TEXTO_VPN, id_mensaje="m1")
    decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    assert enviar(banco, TEXTO_VPN, id_mensaje="m1").respuesta == primera.respuesta  # no "cerrado"


def test_mensajes_distintos_con_el_mismo_texto_no_son_duplicados(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, TEXTO_VPN, id_mensaje="m1")
    segunda = enviar(banco, TEXTO_VPN, id_mensaje="m2")  # otro id: el hilo espera aprobacion
    assert segunda == Respuesta(mensajes.espera_aprobacion(), "en_aprobacion")
    assert banco.llamadas("enrutador") == (1, 0)


def test_el_mismo_id_en_otra_empresa_no_es_un_duplicado(tmp_path):
    # BR-16: la llave es (empresa_id, id_mensaje).
    alfa = armar_contexto(tmp_path, guiones=guion_vpn())
    try:
        enviar(alfa, TEXTO_VPN, id_mensaje="m1")
        assert alfa.db.buscar_mensaje("ALFA", "m1") is not None
        assert alfa.db.buscar_mensaje("BETA", "m1") is None
    finally:
        alfa.cerrar()
