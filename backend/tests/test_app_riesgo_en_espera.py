"""DP-15 (Q-5): emergencia o escalamiento durante la espera de aprobacion; BR-13, BR-18, FR-47."""

import pytest
from ayudas import armar_contexto, enviar, guion_vpn

from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.aplicacion.enviar_mensaje import Respuesta, configuracion_de_hilo
from ariadna.dominio import mensajes

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
FUEGO = "Ahora hay fuego en la bodega"
DEMANDA = "Un cliente amenazó con demandarnos por esto"


@pytest.fixture
def banco(tmp_path):
    armado = armar_contexto(tmp_path, guiones=guion_vpn())
    enviar(armado, TEXTO_VPN, id_mensaje="m1")  # llega a la espera de aprobacion
    yield armado
    armado.cerrar()


def estado(banco, hilo="h1"):
    return banco.ctx.grafo.get_state(configuracion_de_hilo(hilo))


def test_una_emergencia_durante_la_espera_responde_con_la_instruccion_y_avisa(banco):
    respuesta = enviar(banco, FUEGO, id_mensaje="m2")
    assert respuesta.resultado == "transferido" and "911" in respuesta.respuesta
    assert [c["tipo"] for c in banco.correos()] == ["aprobacion", "emergencia"]
    assert banco.llamadas("enrutador") == (1, 0)  # la corrida auxiliar no llamo a ningun modelo


def test_la_aprobacion_sigue_pendiente_y_no_se_crea_ticket(banco):
    enviar(banco, FUEGO, id_mensaje="m2")
    assert estado(banco).next == ("esperar_aprobacion",)
    assert banco.db.leer_aprobacion("ALFA", "h1")["estado"] == "pendiente"
    assert banco.tickets() == []


def test_la_corrida_auxiliar_vive_en_su_propio_hilo_con_el_mismo_id_hilo_dentro(banco):
    enviar(banco, FUEGO, id_mensaje="m2")
    auxiliar = estado(banco, "h1:riesgo")
    assert auxiliar.values["id_hilo"] == "h1"  # asi P-8 sigue siendo un correo por hilo y tipo
    assert auxiliar.values["resultado"] == "transferido" and not auxiliar.next


def test_una_segunda_emergencia_no_repite_el_correo_pero_el_usuario_recibe_la_instruccion(banco):
    enviar(banco, FUEGO, id_mensaje="m2")
    segunda = enviar(banco, "Sigue el fuego, mucho humo", id_mensaje="m3")
    assert "911" in segunda.respuesta
    assert [c["tipo"] for c in banco.correos()].count("emergencia") == 1


def test_un_escalamiento_durante_la_espera_transfiere_sin_reanudar(banco):
    respuesta = enviar(banco, DEMANDA, id_mensaje="m2")
    assert respuesta.resultado == "transferido"
    assert respuesta.respuesta != mensajes.espera_aprobacion()
    assert [c["tipo"] for c in banco.correos()][0] == "aprobacion" and len(banco.correos()) == 2
    assert estado(banco).next == ("esperar_aprobacion",) and banco.tickets() == []


def test_un_mensaje_sin_riesgo_responde_sigue_en_revision_y_no_abre_corrida(banco):
    respuesta = enviar(banco, "¿ya la aprobaron?", id_mensaje="m2")
    assert respuesta == Respuesta(mensajes.espera_aprobacion(), "en_aprobacion")
    assert not estado(banco, "h1:riesgo").values  # no se abrio el hilo auxiliar
    assert len(banco.correos()) == 1


def test_despues_de_la_emergencia_la_mesa_todavia_puede_decidir_la_aprobacion(banco):
    enviar(banco, FUEGO, id_mensaje="m2")
    resultado = decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    assert resultado.respuesta.resultado == "registrado"
    assert len(banco.tickets()) == 1


def test_el_mismo_mensaje_de_emergencia_repetido_devuelve_la_misma_respuesta(banco):
    primera = enviar(banco, FUEGO, id_mensaje="m2")
    repetida = enviar(banco, FUEGO, id_mensaje="m2")
    assert repetida.respuesta == primera.respuesta
    assert [c["tipo"] for c in banco.correos()].count("emergencia") == 1


def test_una_emergencia_en_la_respuesta_a_una_pregunta_sigue_el_camino_normal(tmp_path):
    guion = guion_vpn()
    guion["validador"] = [{
        "categoria_candidata": "Red y VPN",
        "campos": {"sistema_operativo": "Windows 11", "tipo_conexion": "VPN",
                   "mensaje_error": "tiempo agotado", "desde_cuando": None},
        "faltantes": ["desde_cuando"], "pregunta": "¿Desde cuándo no puedes conectarte a la VPN?",
    }]
    armado = armar_contexto(tmp_path, guiones=guion)
    try:
        enviar(armado, TEXTO_VPN, id_mensaje="m1")
        respuesta = enviar(armado, FUEGO, id_mensaje="m2")
        assert respuesta.resultado == "transferido" and "911" in respuesta.respuesta
        assert not estado(armado, "h1:riesgo").values  # aqui no hace falta la corrida auxiliar
    finally:
        armado.cerrar()
