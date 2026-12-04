"""El grafo usa el tope de preguntas de la empresa (spec 005 C3, C4; SRS BR-14(b), FR-10).

Un Validador que nunca completa: con la configuracion en N hay exactamente N preguntas y la solicitud N + 1
transfiere con `preguntas_agotadas`. Todo con modelos simulados; con un modelo real, es de la etapa 3.
"""

import dataclasses

import pytest
from ayudas import CAMPOS_VPN, armar_contexto, enviar, guion_vpn

from ariadna.aplicacion.enviar_mensaje import Respuesta
from ariadna.dominio import mensajes
from ariadna.infraestructura.semillas import cargar_configuracion

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
PREGUNTA = "¿Desde cuándo no puedes conectarte a la VPN?"
SIN_FECHA = {**CAMPOS_VPN, "desde_cuando": None}


def _validador(entrada):
    return {"categoria_candidata": "Red y VPN", "campos": SIN_FECHA, "faltantes": ["desde_cuando"],
            "pregunta": PREGUNTA}


def _clasificador(entrada):
    return {"categoria": "Red y VPN", "subcategoria": "VPN", "impacto": "Medio", "urgencia": "Media"}


def guion_que_nunca_completa(maximo):
    guion = guion_vpn()
    guion["validador"] = [_validador] * (maximo + 3)  # de sobra: el exceso nunca debe usarse
    guion["clasificador"] = [_clasificador] * (maximo + 3)
    return guion


def banco_con_tope(tmp_path, maximo):
    config = dataclasses.replace(cargar_configuracion("ALFA"), max_preguntas=maximo)
    return armar_contexto(tmp_path, guiones=guion_que_nunca_completa(maximo), config=config)


def correr(banco, maximo):
    """El mensaje inicial y una respuesta inutil por cada pregunta. Devuelve todas las respuestas."""
    respuestas = [enviar(banco, TEXTO_VPN, id_mensaje="m0")]
    for i in range(1, maximo + 1):
        respuestas.append(enviar(banco, f"no sé ({i})", id_mensaje=f"m{i}"))
    return respuestas


@pytest.mark.parametrize("maximo", [1, 3, 7])
def test_c3_se_hacen_exactamente_n_preguntas_y_la_siguiente_transfiere(tmp_path, maximo):
    banco = banco_con_tope(tmp_path, maximo)
    try:
        respuestas = correr(banco, maximo)
        assert respuestas[:maximo] == [Respuesta(PREGUNTA, "pregunta")] * maximo  # N preguntas
        assert respuestas[maximo] == Respuesta(mensajes.preguntas_agotadas(), "transferido")
        assert banco.llamadas("validador") == (maximo + 1, 0)  # nunca una evaluacion mas
        assert banco.llamadas("clasificador") == (maximo + 1, 0)
        assert banco.llamadas("redactor") == (0, 0) and banco.tickets() == []
        assert banco.consulta("SELECT motivo_rechazo_o_transferencia, preguntas_seguimiento FROM medicion") == [
            ("preguntas_agotadas", maximo)
        ]
        (correo,) = banco.correos()
        assert correo["tipo"] == "transferencia"
    finally:
        banco.cerrar()


def test_c4_con_el_techo_no_hay_graph_recursion_error(tmp_path):
    # Verifica el supuesto de la spec 005 M5: el contador de pasos se reinicia en cada pausa, asi que el
    # `recursion_limit` de 40 no depende del tope. Si esto lanzara GraphRecursionError, el plan se reabre.
    banco = banco_con_tope(tmp_path, 15)
    try:
        respuestas = correr(banco, 15)
        assert respuestas[-1] == Respuesta(mensajes.preguntas_agotadas(), "transferido")
        assert banco.llamadas("validador") == (16, 0)
    finally:
        banco.cerrar()


def test_el_valor_inicial_de_las_semillas_es_7(tmp_path):
    # Sin `replace`: la configuracion de ALFA tal como sale de los CSV. 7 preguntas y la octava evaluacion transfiere.
    banco = armar_contexto(tmp_path, guiones=guion_que_nunca_completa(7))
    try:
        assert banco.ctx.config.max_preguntas == 7
        respuestas = correr(banco, 7)
        assert respuestas[7] == Respuesta(mensajes.preguntas_agotadas(), "transferido")
        assert banco.llamadas("validador") == (8, 0)
    finally:
        banco.cerrar()
