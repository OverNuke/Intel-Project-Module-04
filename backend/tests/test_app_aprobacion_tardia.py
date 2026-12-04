"""Una decision que llega despues del plazo se ignora (spec 004 C1, C4, C5; M4, N-2, N-4).

El plazo lo comprueba el nodo `esperar_aprobacion` con el reloj del grafo, no `decidir_aprobacion`.
"""

from datetime import timedelta

import pytest
from ayudas import armar_contexto, enviar, guion_vpn

from ariadna.aplicacion.contexto import Contexto
from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.aplicacion.enviar_mensaje import Respuesta
from ariadna.aplicacion.expirar_pendientes import expirar_pendientes
from ariadna.dominio import mensajes
from ariadna.grafo.construir import construir_grafo

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
HILO = {"configurable": {"thread_id": "h1"}}
VIGENCIA = timedelta(hours=24)


@pytest.fixture
def armado(tmp_path):
    banco = armar_contexto(tmp_path, guiones=guion_vpn())
    yield banco
    banco.cerrar()


def decidir(banco, decision, id_hilo="h1"):
    return decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo=id_hilo, decision=decision)


def estado_de(banco):
    return banco.ctx.grafo.get_state(HILO)


def sin_folio_ni_ticket(banco):
    assert banco.tickets() == []
    assert banco.db.ultimo_consecutivo("ALFA", "TI", 2026) == 0


# --- C1


def test_aprobacion_tardia_no_registra(armado):
    enviar(armado, TEXTO_VPN)
    armado.reloj.avanzar(timedelta(hours=25))
    resultado = decidir(armado, True)
    sin_folio_ni_ticket(armado)
    assert resultado.respuesta == Respuesta(mensajes.sin_respuesta_24h(), "expirado")  # spec 004 Q2
    fila = armado.db.leer_aprobacion("ALFA", "h1")
    assert fila["estado"] == "expirada"
    assert fila["decidida_en"] == "2026-12-03T11:00:00-06:00"  # la hora en que se detecta
    assert estado_de(armado).values["decision"] == "expirado"
    assert armado.consulta("SELECT decision_aprobacion FROM medicion") == [("expirado",)]


# --- C4: el borde (N-2)


@pytest.mark.parametrize(
    ("desfase", "tickets"),
    [
        (VIGENCIA - timedelta(seconds=1), 1),  # un segundo antes: aprueba
        (VIGENCIA, 0),  # exacto: vence_en <= ahora expira, el mismo borde que expirar_pendientes
        (VIGENCIA + timedelta(seconds=1), 0),
    ],
    ids=["un_segundo_antes", "justo_en_vence_en", "un_segundo_despues"],
)
def test_c4_borde_del_plazo(armado, desfase, tickets):
    enviar(armado, TEXTO_VPN)
    armado.reloj.avanzar(desfase)
    decidir(armado, True)
    assert len(armado.tickets()) == tickets
    if tickets == 0:
        assert armado.db.ultimo_consecutivo("ALFA", "TI", 2026) == 0
        assert armado.db.leer_aprobacion("ALFA", "h1")["estado"] == "expirada"
    else:
        assert armado.db.leer_aprobacion("ALFA", "h1")["estado"] == "aprobada"


# --- C5: toda decision tardia se ignora (N-4)


@pytest.mark.parametrize("decision", [True, False, "no", 1, {"decision": True}], ids=repr)
def test_c5_toda_decision_tardia_expira_sin_ticket(armado, decision):
    enviar(armado, TEXTO_VPN)
    armado.reloj.avanzar(timedelta(hours=25))
    decidir(armado, decision)
    sin_folio_ni_ticket(armado)
    assert armado.db.leer_aprobacion("ALFA", "h1")["estado"] == "expirada"
    assert estado_de(armado).values["decision"] == "expirado"


def test_c5_una_segunda_decision_no_cambia_nada_ni_avisa_otra_vez(armado):
    enviar(armado, TEXTO_VPN)
    armado.reloj.avanzar(timedelta(hours=25))
    decidir(armado, False)
    antes = (armado.db.leer_aprobacion("ALFA", "h1"), armado.correos(), estado_de(armado).values)
    segunda = decidir(armado, True)
    assert segunda.aplicada is False and segunda.respuesta is None
    assert (armado.db.leer_aprobacion("ALFA", "h1"), armado.correos(), estado_de(armado).values) == antes
    sin_folio_ni_ticket(armado)


def test_el_nodo_expira_con_un_resume_directo_despues_del_plazo(armado):
    # El plazo vive en el nodo, no en `decidir_aprobacion`: un `Command(resume=...)` directo tambien expira.
    from langgraph.types import Command

    from ariadna.aplicacion.enviar_mensaje import configuracion_de_hilo

    enviar(armado, TEXTO_VPN)
    armado.reloj.avanzar(timedelta(hours=25))
    armado.ctx.grafo.invoke(Command(resume={"decision": True}), configuracion_de_hilo("h1"))
    assert estado_de(armado).values["decision"] == "expirado"
    sin_folio_ni_ticket(armado)


# --- C6: el contrato de `decidir_aprobacion` ante una decision tardia (M8d)


@pytest.mark.parametrize("decision", [True, False], ids=repr)
def test_c6_una_decision_tardia_no_se_aplica_y_avisa(armado, decision):
    enviar(armado, TEXTO_VPN)
    armado.reloj.avanzar(timedelta(hours=25))
    resultado = decidir(armado, decision)
    assert resultado.aplicada is False
    assert resultado.motivo == "expirada"
    assert resultado.respuesta == Respuesta(mensajes.sin_respuesta_24h(), "expirado")


def test_c6_un_valor_que_no_es_true_ni_false_sigue_dando_aplicada_y_expirado(armado):
    # Igual que antes del cambio (plan, seccion 1): `expirado` por D-51, no por llegar tarde.
    enviar(armado, TEXTO_VPN)
    resultado = decidir(armado, "si")
    assert resultado.aplicada is True and resultado.motivo is None
    assert resultado.respuesta == Respuesta(mensajes.sin_respuesta_24h(), "expirado")


# --- C17: una decision despues del barrido (regresion: el hilo ya termino)


def test_c17_una_decision_despues_de_expirar_pendientes_ya_esta_decidida(armado):
    enviar(armado, TEXTO_VPN)
    armado.reloj.avanzar(timedelta(hours=25))
    assert len(expirar_pendientes(armado.ctx, armado.reloj.ahora())) == 1
    correos = armado.correos()
    resultado = decidir(armado, True)
    assert (resultado.aplicada, resultado.respuesta, resultado.motivo) == (False, None, "ya_decidida")
    sin_folio_ni_ticket(armado)
    assert armado.correos() == correos  # ningun aviso nuevo


# --- Un hilo sin `vence_en` (creado antes de este cambio) nunca aprueba


class _RegistroSinVencimiento:
    """Como el registro real, pero `abrir_aprobacion` no devuelve vence_en: el estado queda sin el campo."""

    def __init__(self, real):
        self._real = real

    def __getattr__(self, nombre):
        return getattr(self._real, nombre)

    def abrir_aprobacion(self, *argumentos):
        self._real.abrir_aprobacion(*argumentos)
        return None


def test_un_estado_sin_vence_en_expira_y_nunca_aprueba(armado):
    deps = {**armado.deps, "registro": _RegistroSinVencimiento(armado.db)}
    grafo = construir_grafo(checkpointer=armado.saver, **deps)
    armado.ctx = Contexto(grafo=grafo, registro=armado.db, config=armado.ctx.config, reloj=armado.reloj)
    enviar(armado, TEXTO_VPN)
    assert estado_de(armado).values.get("vence_en") is None
    decidir(armado, True)  # dentro del plazo, pero el estado no sabe cuando vence
    sin_folio_ni_ticket(armado)
    assert estado_de(armado).values["decision"] == "expirado"
