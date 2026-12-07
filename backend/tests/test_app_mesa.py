"""La mesa por la web (spec 006 §2.4 a §2.7): lista, borrador, decision y resultado con las formas del frontend."""

import json
from contextlib import contextmanager
from datetime import timedelta

import pytest

from ariadna.aplicacion.expirar_pendientes import expirar_pendientes
from ariadna.aplicacion.mesa import (
    NoEsperaAprobacion, decidir_solicitud, leer_borrador, leer_resultado, listar_solicitudes,
)

from ayudas import armar_contexto, enviar, guion_vpn

TEXTO_VPN = "No conecta la VPN desde casa"


@pytest.fixture
def banco(tmp_path):
    guiones = {nombre: salida * 3 for nombre, salida in guion_vpn().items()}
    armado = armar_contexto(tmp_path, guiones=guiones)
    yield armado
    armado.cerrar()


def _pendiente(banco, n=1):
    enviar(banco, TEXTO_VPN, id_hilo=f"h{n}", id_mensaje=f"m{n}", contacto="solicitante-secreto@alfa.example")
    return listar_solicitudes(banco.ctx)[-1]


def test_la_lista_trae_lo_que_pinta_la_tabla_y_nada_mas(banco):
    solicitud = _pendiente(banco)
    assert set(solicitud) == {"id", "referencia", "resumen", "categoria", "prioridad", "venceEn"}
    assert solicitud["id"] != "h1"  # la mesa no conoce la llave del chat
    assert solicitud["referencia"] == "PROV-0001"
    assert solicitud["resumen"] == "[Red y VPN] No conecta a la VPN — desde casa"
    assert (solicitud["categoria"], solicitud["prioridad"]) == ("Red y VPN", "Media")
    assert solicitud["venceEn"] == "2026-12-03T10:00:00-06:00"


def test_el_que_vence_antes_va_primero(banco):
    primera = _pendiente(banco, 1)
    banco.reloj.avanzar(timedelta(hours=1))
    _pendiente(banco, 2)
    assert [s["referencia"] for s in listar_solicitudes(banco.ctx)] == [primera["referencia"], "PROV-0002"]


def test_el_borrador_trae_las_cinco_lineas_y_ningun_contacto(banco):
    solicitud = _pendiente(banco)
    borrador = leer_borrador(banco.ctx, solicitud["id"])
    assert set(borrador) == {
        "id", "referencia", "categoria", "subcategoria", "impacto", "urgencia", "prioridad", "fechaLimite",
        "resumen", "descripcion", "venceEn",
    }
    assert [c["etiqueta"] for c in borrador["descripcion"]] == [
        "Qué ocurre", "Dónde", "Desde cuándo", "Impacto", "Ya intentó",
    ]
    assert borrador["descripcion"][0]["valor"] == ["no conecta a la VPN"]
    assert (borrador["subcategoria"], borrador["impacto"], borrador["urgencia"]) == ("VPN", "Medio", "Media")
    crudo = json.dumps(borrador, ensure_ascii=False)
    assert "solicitante-secreto" not in crudo and "ALFA-TI" not in crudo


def test_no_indicado_es_null_y_las_marcas_salen_aparte(tmp_path):
    guiones = guion_vpn()
    guiones["redactor"] = [{
        "resumen": "[Red y VPN] No conecta",
        "descripcion": "Qué ocurre: el equipo de [NOMBRE] no conecta\nDónde: casa\nDesde cuándo: No indicado\n"
                       "Impacto: no trabaja\nYa intentó: No indicado",
    }]
    armado = armar_contexto(tmp_path, guiones=guiones)
    try:
        solicitud = _pendiente(armado)
        descripcion = leer_borrador(armado.ctx, solicitud["id"])["descripcion"]
        assert descripcion[0]["valor"] == ["el equipo de ", {"marca": "NOMBRE"}, " no conecta"]
        assert descripcion[2]["valor"] is None and descripcion[4]["valor"] is None
    finally:
        armado.cerrar()


def test_aprobar_da_el_folio_una_vez_y_la_segunda_recibe_ya_decidida(banco):
    solicitud = _pendiente(banco)
    assert leer_resultado(banco.ctx, solicitud["id"]) is None
    assert decidir_solicitud(banco.ctx, solicitud["id"], True) == {"tipo": "aprobada", "folio": "ALFA-TI-2026-000001"}
    assert decidir_solicitud(banco.ctx, solicitud["id"], True) == {
        "tipo": "ya_decidida", "decision": "aprobada", "folio": "ALFA-TI-2026-000001",
        "cuando": "Hoy · 10:00, desde la mesa de TI",
    }
    assert leer_resultado(banco.ctx, solicitud["id"]) == {"tipo": "aprobada", "folio": "ALFA-TI-2026-000001"}
    assert leer_borrador(banco.ctx, solicitud["id"]) is None
    assert listar_solicitudes(banco.ctx) == []
    assert banco.tickets() == [("ALFA-TI-2026-000001", "agente_mesa_ti", "solicitante-secreto@alfa.example")]


def test_rechazar_no_crea_ticket_y_otro_dia_la_fecha_dice_el_dia(banco):
    solicitud = _pendiente(banco)
    assert decidir_solicitud(banco.ctx, solicitud["id"], False) == {"tipo": "rechazada"}
    banco.reloj.avanzar(timedelta(days=1))
    assert decidir_solicitud(banco.ctx, solicitud["id"], True) == {
        "tipo": "ya_decidida", "decision": "rechazada", "cuando": "2 dic · 10:00, desde la mesa de TI",
    }
    assert leer_resultado(banco.ctx, solicitud["id"]) == {"tipo": "rechazada"}
    assert banco.tickets() == []


def test_decidir_tarde_se_ignora_haya_pasado_o_no_el_barrido(banco):
    una, otra = _pendiente(banco, 1), _pendiente(banco, 2)
    banco.reloj.avanzar(timedelta(hours=24))
    assert decidir_solicitud(banco.ctx, una["id"], True) == {"tipo": "llego_tarde"}
    expirar_pendientes(banco.ctx, banco.reloj.ahora())
    assert decidir_solicitud(banco.ctx, otra["id"], True) == {"tipo": "llego_tarde"}
    assert leer_resultado(banco.ctx, otra["id"]) == {"tipo": "llego_tarde"}
    assert banco.tickets() == []


def test_una_solicitud_que_no_existe(banco):
    assert leer_borrador(banco.ctx, "no") is None
    assert leer_resultado(banco.ctx, "no") is None
    with pytest.raises(KeyError):
        decidir_solicitud(banco.ctx, "no", True)


def test_una_fila_pendiente_sin_hilo_esperando_no_se_decide(banco):
    banco.db.abrir_aprobacion("ALFA", "huerfano", "2026-12-02T10:00:00-06:00", "2026-12-03T10:00:00-06:00")
    id_solicitud = banco.db.ficha_de_aprobacion("ALFA", "huerfano")["id_solicitud"]
    with pytest.raises(NoEsperaAprobacion):
        decidir_solicitud(banco.ctx, id_solicitud, True)


def test_la_expiracion_toma_el_candado_de_cada_hilo_que_vence(banco):
    _pendiente(banco, 1)
    banco.reloj.avanzar(timedelta(hours=2))
    _pendiente(banco, 2)
    banco.reloj.avanzar(timedelta(hours=22))
    tomados = []

    @contextmanager
    def candado(id_hilo):
        tomados.append(("entra", id_hilo))
        yield
        tomados.append(("sale", id_hilo, banco.db.leer_aprobacion("ALFA", id_hilo)["estado"]))

    expirar_pendientes(banco.ctx, banco.reloj.ahora(), candado=candado)
    assert tomados == [("entra", "h1"), ("sale", "h1", "expirada")]  # la decision ocurre DENTRO del candado
