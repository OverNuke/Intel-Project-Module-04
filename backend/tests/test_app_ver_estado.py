"""ver_estado: el paquete G.3 de un hilo (FR-34, P-6, NFR-37)."""

import pytest
from ayudas import CAMPOS_VPN, armar_contexto, enviar, guion_vpn

from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.aplicacion.ver_estado import ver_estado
from ariadna.dominio import mensajes

PREGUNTA = "¿Desde cuándo no puedes conectarte a la VPN?"
TEXTO_VPN = "No puedo conectarme a la VPN desde casa"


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


def con_una_pregunta():
    guion = guion_vpn()
    guion["validador"] = [
        {"categoria_candidata": "Red y VPN", "campos": {**CAMPOS_VPN, "desde_cuando": None},
         "faltantes": ["desde_cuando"], "pregunta": PREGUNTA},
        {"categoria_candidata": "Red y VPN", "campos": CAMPOS_VPN, "faltantes": [], "pregunta": None},
    ]
    guion["clasificador"] = guion["clasificador"] * 2
    return guion


def test_un_hilo_inexistente_dice_que_no_existe(abrir):
    banco = abrir()
    assert ver_estado(banco.ctx, empresa_id="ALFA", id_hilo="nada") == {"existe": False, "id_hilo": "nada"}


def test_el_paquete_de_un_hilo_en_aprobacion_trae_todo_lo_de_g3(abrir):
    banco = abrir(guiones=con_una_pregunta())
    enviar(banco, TEXTO_VPN, id_mensaje="m1")
    enviar(banco, "desde ayer", id_mensaje="m2")
    paquete = ver_estado(banco.ctx, empresa_id="ALFA", id_hilo="h1")
    assert paquete["existe"] is True and paquete["situacion"] == "esperando_aprobacion"
    assert paquete["resumen"].startswith("[Red y VPN]") and paquete["campos"] == CAMPOS_VPN
    assert paquete["preguntas_y_respuestas"] == [{"pregunta": PREGUNTA, "respuesta": "desde ayer"}]
    assert paquete["transcripcion"] == [TEXTO_VPN, "desde ayer"]
    assert paquete["contacto"] == "persona@alfa.example"  # leido de su tabla, no del estado
    assert paquete["motivo"] is None and paquete["folio"] is None


def test_el_paquete_de_una_transferencia_trae_el_motivo(abrir):
    banco = abrir()
    enviar(banco, "Hay fuego en la bodega")
    paquete = ver_estado(banco.ctx, empresa_id="ALFA", id_hilo="h1")
    assert paquete["situacion"] == "terminado" and paquete["motivo"] == "emergencia"
    assert paquete["transcripcion"] == ["Hay fuego en la bodega"]
    assert paquete["contacto"] == "persona@alfa.example"


def test_el_paquete_de_un_ticket_registrado_trae_el_folio(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, TEXTO_VPN)
    decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    paquete = ver_estado(banco.ctx, empresa_id="ALFA", id_hilo="h1")
    assert paquete["situacion"] == "terminado" and paquete["folio"] == "ALFA-TI-2026-000001"


def test_con_evidencia_omitida_el_paquete_agrega_la_linea_de_contacto(abrir):
    banco = abrir()
    enviar(banco, "la clave es que hay fuego en bodega")
    paquete = ver_estado(banco.ctx, empresa_id="ALFA", id_hilo="h1")
    assert paquete["aviso_evidencia_omitida"]
    assert paquete["aviso_evidencia_omitida"] in banco.correos()[0]["cuerpo"]  # la misma linea que el aviso


def test_sin_evidencia_omitida_no_hay_linea(abrir):
    banco = abrir()
    enviar(banco, "Hay fuego en la bodega")
    assert ver_estado(banco.ctx, empresa_id="ALFA", id_hilo="h1")["aviso_evidencia_omitida"] is None


def test_la_transcripcion_va_enmascarada_y_sin_el_contacto(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, "No puedo conectarme a la VPN, mi contraseña es ZXQ7731marcador")
    paquete = ver_estado(banco.ctx, empresa_id="ALFA", id_hilo="h1")
    assert "ZXQ7731marcador" not in str(paquete)
    assert "persona@alfa.example" not in str(paquete["transcripcion"])


def test_el_contacto_se_busca_por_empresa(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, TEXTO_VPN)
    assert ver_estado(banco.ctx, empresa_id="BETA", id_hilo="h1")["contacto"] == ""
    assert mensajes.hilo_cerrado()  # (la funcion de textos sigue siendo la fuente de las respuestas)
