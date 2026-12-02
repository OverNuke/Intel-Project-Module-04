"""Entrada vacia (criterio 10; D-07): "¿Qué problema tienes?" sin modelo, y la respuesta reinicia el hilo (DP-14)."""

import pytest
from ayudas import armar_contexto, enviar, guion_vpn

from ariadna.aplicacion.enviar_mensaje import Respuesta, configuracion_de_hilo
from ariadna.dominio import mensajes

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


@pytest.mark.parametrize("vacio", ["😀😀", "   ", "", None, "👍 🙏", "..."])
def test_un_primer_mensaje_vacio_o_solo_emojis_pregunta_que_problema_tiene_sin_modelo(abrir, vacio):
    banco = abrir()
    respuesta = enviar(banco, vacio)
    assert respuesta == Respuesta(mensajes.entrada_vacia(), "entrada_vacia")
    assert respuesta.respuesta == "¿Qué problema tienes?"
    assert banco.total_llamadas() == 0 and banco.correos() == [] and banco.tickets() == []


def test_la_respuesta_siguiente_en_el_mismo_hilo_se_trata_como_primer_mensaje(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, "😀😀", id_mensaje="m1")
    segunda = enviar(banco, TEXTO_VPN, id_mensaje="m2")
    assert segunda.resultado == "en_aprobacion"  # corrio el recorrido completo, con el enrutador
    assert banco.llamadas("enrutador") == (1, 0)


def test_el_reinicio_descarta_el_mensaje_vacio_y_usa_el_id_del_nuevo_mensaje(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, "😀😀", id_mensaje="m1")
    enviar(banco, TEXTO_VPN, id_mensaje="m2")
    valores = banco.ctx.grafo.get_state(configuracion_de_hilo("h1")).values
    assert valores["mensajes"] == [TEXTO_VPN]  # ni rastro del primer mensaje (Overwrite)
    assert valores["id_mensaje"] == "m2" and valores["es_respuesta"] is False
    assert valores["avisos"] == [{"tipo": "aprobacion", "enviado": True}]


def test_el_reinicio_no_arrastra_valores_de_la_corrida_anterior(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, "😀😀", id_mensaje="m1")
    enviar(banco, TEXTO_VPN, id_mensaje="m2")
    valores = banco.ctx.grafo.get_state(configuracion_de_hilo("h1")).values
    assert valores.get("resultado") is None and valores.get("num_preguntas") == 0
    assert valores["intentos_formato"] == 1  # el de esta corrida, no acumulado


def test_el_hilo_reiniciado_termina_como_cualquier_otro(abrir):
    from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion

    banco = abrir(guiones=guion_vpn())
    enviar(banco, "😀😀", id_mensaje="m1")
    enviar(banco, TEXTO_VPN, id_mensaje="m2", contacto="persona@alfa.example")
    decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    assert banco.consulta("SELECT folio, id_mensaje FROM tickets") == [("ALFA-TI-2026-000001", "m2")]
    assert enviar(banco, "gracias", id_mensaje="m3") == Respuesta(mensajes.hilo_cerrado(), "cerrado")


def test_dos_mensajes_vacios_seguidos_vuelven_a_preguntar(abrir):
    banco = abrir()
    enviar(banco, "😀", id_mensaje="m1")
    segunda = enviar(banco, "🙏", id_mensaje="m2")
    assert segunda == Respuesta(mensajes.entrada_vacia(), "entrada_vacia") and banco.total_llamadas() == 0


def test_el_mismo_mensaje_vacio_repetido_devuelve_la_misma_respuesta(abrir):
    banco = abrir()
    primera = enviar(banco, "😀", id_mensaje="m1")
    repetida = enviar(banco, "😀", id_mensaje="m1")
    assert repetida.respuesta == primera.respuesta
