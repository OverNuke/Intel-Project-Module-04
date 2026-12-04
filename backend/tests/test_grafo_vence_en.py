"""`vence_en` en el estado del grafo (spec 004 C2, C3; M4, N-1)."""

import logging
from datetime import timedelta

import pytest
from ayudas import armar_contexto, enviar, guion_vpn, tipos_no_primitivos

from ariadna.grafo.nodos import crear_nodos

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
HILO = {"configurable": {"thread_id": "h1"}}
T0 = "2026-12-02T10:00:00-06:00"
T0_MAS_24H = "2026-12-03T10:00:00-06:00"


@pytest.fixture
def armado(tmp_path):
    banco = armar_contexto(tmp_path, guiones=guion_vpn())
    yield banco
    banco.cerrar()


def test_c2_el_estado_en_la_pausa_lleva_vence_en_igual_al_de_la_tabla(armado, caplog):
    with caplog.at_level(logging.WARNING):
        enviar(armado, TEXTO_VPN)
        valores = armado.ctx.grafo.get_state(HILO).values
    assert type(valores["vence_en"]) is str
    assert valores["vence_en"] == T0_MAS_24H
    assert armado.db.leer_aprobacion("ALFA", "h1")["vence_en"] == valores["vence_en"]
    assert tipos_no_primitivos(valores) == []
    # LANGGRAPH_STRICT_MSGPACK=true (conftest): un tipo no registrado dejaria un aviso.
    assert [r.message for r in caplog.records if "nregistered" in r.getMessage()] == []


def test_c3_un_solo_vence_en_aunque_el_nodo_corra_otra_vez_con_el_reloj_movido(armado):
    enviar(armado, TEXTO_VPN)
    estado = dict(armado.ctx.grafo.get_state(HILO).values)
    nodos = crear_nodos(**armado.deps)
    for _ in range(2):
        armado.reloj.avanzar(timedelta(hours=1))
        escrito = nodos["avisar_aprobador"](estado)
        assert escrito["vence_en"] == T0_MAS_24H  # el de la tabla, no T0 + 1 h + 24 h
        assert armado.db.leer_aprobacion("ALFA", "h1")["vence_en"] == escrito["vence_en"]
    assert armado.consulta("SELECT COUNT(*) FROM aprobaciones") == [(1,)]
    assert len(armado.correos()) == 1
