"""Recorrido completo aprobado (T-01) y la pausa de aprobacion (criterio 1; BR-3, BR-5, BR-11, D-51 a D-53)."""

import dataclasses
import json

import pytest
from ayudas import CAMPOS_VPN, armar_contexto, enviar, guion_vpn

from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.aplicacion.enviar_mensaje import Respuesta
from ariadna.dominio import mensajes
from ariadna.grafo.nodos import ModoNoSoportado

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
CONTACTO = "persona@alfa.example"
FECHA_LIMITE = "lunes 7 de diciembre de 2026 a las 10:00"  # miercoles 10:00 + 24 h habiles (BR-16)


@pytest.fixture
def armado(tmp_path):
    banco = armar_contexto(tmp_path, guiones=guion_vpn())
    yield banco
    banco.cerrar()


def aprobar(banco, decision=True, id_hilo="h1"):
    return decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo=id_hilo, decision=decision)


# --- La pausa


def test_la_vpn_completa_llega_a_la_pausa_y_el_usuario_recibe_el_texto_de_espera(armado):
    respuesta = enviar(armado, TEXTO_VPN)
    assert respuesta == Respuesta(mensajes.espera_aprobacion(), "en_aprobacion")
    assert armado.tickets() == []  # sin aprobacion no hay folio ni ticket (BR-11)
    assert armado.consulta("SELECT estado FROM aprobaciones") == [("pendiente",)]


def test_cada_agente_se_llama_una_vez(armado):
    enviar(armado, TEXTO_VPN)
    for nombre in ("enrutador", "validador", "clasificador", "redactor"):
        assert armado.llamadas(nombre) == (1, 0), nombre


def test_el_aviso_al_aprobador_sale_una_vez_al_destinatario_de_la_configuracion(armado):
    enviar(armado, TEXTO_VPN, contacto=CONTACTO)
    (correo,) = armado.correos()
    assert correo["tipo"] == "aprobacion" and correo["destinatario"] == "ti@alfa.example"
    assert correo["asunto"] == f"[Ariadna] Aprobar ticket ALFA-TI · Prioridad Media · vence {FECHA_LIMITE}"
    for esperado in ("Categoría: Red y VPN", "Subcategoría: VPN", "Impacto: Medio", "Urgencia: Media",
                     "Prioridad: Media", f"Fecha límite: {FECHA_LIMITE}", "Resumen: [Red y VPN]"):
        assert esperado in correo["cuerpo"], esperado
    assert CONTACTO not in correo["cuerpo"] + correo["asunto"]  # BR-9: el borrador no lleva contacto


def test_la_aprobacion_vence_en_24_horas(armado):
    enviar(armado, TEXTO_VPN)
    fila = armado.db.leer_aprobacion("ALFA", "h1")
    assert fila["solicitada_en"] == "2026-12-02T10:00:00-06:00"
    assert fila["vence_en"] == "2026-12-03T10:00:00-06:00"


def test_la_prioridad_y_las_horas_salen_de_la_matriz_no_del_modelo(armado):
    enviar(armado, TEXTO_VPN)
    valores = armado.ctx.grafo.get_state({"configurable": {"thread_id": "h1"}}).values
    assert (valores["prioridad"], valores["sla_horas"]) == ("Media", 24.0)  # Medio x Media
    assert valores["fecha_limite"] == "2026-12-07T10:00:00-06:00"
    assert valores["nota_sla"] is None


def test_los_agentes_reciben_solo_texto_enmascarado(tmp_path):
    banco = armar_contexto(tmp_path, guiones=guion_vpn())
    try:
        enviar(banco, "Mi correo es ana.perez@personal.example. " + TEXTO_VPN, contacto=CONTACTO)
        recibido = " ".join(a.entradas[0] for a in banco.principal.values())
        assert "ana.perez@personal.example" not in recibido and CONTACTO not in recibido
        assert "VPN" in recibido
    finally:
        banco.cerrar()


# --- Aprobar (D-51 a D-53)


def test_aprobar_crea_el_ticket_con_folio_aprobador_por_rol_y_contacto_de_su_tabla(armado):
    enviar(armado, TEXTO_VPN, contacto=CONTACTO)
    resultado = aprobar(armado, True)
    assert resultado.respuesta == Respuesta(
        mensajes.aprobado(folio="ALFA-TI-2026-000001", prioridad="Media", fecha_limite=FECHA_LIMITE),
        "registrado",
    )
    assert armado.tickets() == [("ALFA-TI-2026-000001", "agente_mesa_ti", CONTACTO)]
    (fila,) = armado.consulta(
        "SELECT tipo, categoria, subcategoria, impacto, urgencia, prioridad, sla_horas, nota_sla, "
        "modo_registro, politica_aplicada, id_mensaje, canal, estado, aprobado_en FROM tickets"
    )
    assert fila == ("incidente", "Red y VPN", "VPN", "Medio", "Media", "Media", 24.0, None,
                    "aprobado", "politica_autonomia_v1", "m1", "chat", "registrado",
                    "2026-12-02T10:00:00-06:00")
    assert armado.consulta("SELECT estado, aprobador_rol FROM aprobaciones") == [
        ("aprobada", "agente_mesa_ti")
    ]


def test_el_ticket_no_guarda_ni_una_direccion_como_aprobador(armado):
    enviar(armado, TEXTO_VPN, contacto=CONTACTO)
    aprobar(armado, True)
    (aprobador,) = armado.consulta("SELECT aprobador FROM tickets")[0]
    assert "@" not in aprobador


def test_el_estado_guardado_no_contiene_el_contacto(armado):
    enviar(armado, TEXTO_VPN, contacto=CONTACTO)
    aprobar(armado, True)
    historial = armado.ctx.grafo.get_state_history({"configurable": {"thread_id": "h1"}})
    assert CONTACTO not in json.dumps([h.values for h in historial], default=str)


def test_la_medicion_queda_con_la_decision(armado):
    enviar(armado, TEXTO_VPN)
    aprobar(armado, True)
    (fila,) = armado.consulta(
        "SELECT ruta, categoria_final, modo_registro, decision_aprobacion, registrado_en FROM medicion"
    )
    assert fila == ("incidente", "Red y VPN", "aprobado", "aprobado", "2026-12-02T10:00:00-06:00")


# --- El modo autonomo no existe en V1 (P-18)


def test_si_la_politica_diera_automatico_el_grafo_falla_con_un_error_claro(tmp_path):
    from ariadna.infraestructura.semillas import cargar_configuracion

    base = cargar_configuracion("ALFA")
    fila = {"empresa_id": "ALFA", "mesa": "TI", "categoria": "Red y VPN",
            "modo": "automatico", "prioridad_max_autonoma": ""}
    config = dataclasses.replace(base, politica=(fila,))
    banco = armar_contexto(tmp_path, guiones=guion_vpn(), config=config)
    try:
        with pytest.raises(ModoNoSoportado, match="modo autónomo no existe en V1"):
            enviar(banco, TEXTO_VPN)
        assert banco.tickets() == [] and banco.correos() == []
    finally:
        banco.cerrar()


# =====================================================================================
# C5. Rechazo, expiracion y decisiones inesperadas (T-04 y D-51; criterios 3 y 15)
# =====================================================================================

from datetime import timedelta  # noqa: E402

from langgraph.types import Command  # noqa: E402

from ariadna.aplicacion.enviar_mensaje import configuracion_de_hilo  # noqa: E402
from ariadna.aplicacion.expirar_pendientes import expirar_pendientes  # noqa: E402

DECISIONES_QUE_NO_SON_UN_SI_NI_UN_NO = ["no", "si", "sí", "true", 1, 0, None, {}, [], object()]


def _estado_de(banco, id_hilo="h1"):
    return banco.ctx.grafo.get_state(configuracion_de_hilo(id_hilo))


def test_rechazar_no_crea_ticket_ni_folio_y_el_usuario_recibe_el_aviso(armado):
    enviar(armado, TEXTO_VPN)
    resultado = aprobar(armado, False)
    assert resultado.respuesta == Respuesta(mensajes.rechazado(), "rechazado")
    assert armado.tickets() == []
    assert armado.db.ultimo_consecutivo("ALFA", "TI", 2026) == 0  # el folio no se consumio
    fila = armado.db.leer_aprobacion("ALFA", "h1")
    assert (fila["estado"], fila["decidida_en"], fila["aprobador_rol"]) == (
        "rechazada", "2026-12-02T10:00:00-06:00", "agente_mesa_ti"
    )  # BR-11: el rechazo queda guardado con fecha


def test_el_rechazo_queda_en_la_medicion(armado):
    enviar(armado, TEXTO_VPN)
    aprobar(armado, False)
    assert armado.consulta("SELECT decision_aprobacion, categoria_final, registrado_en FROM medicion") == [
        ("rechazado", None, None)
    ]


@pytest.mark.parametrize("decision", DECISIONES_QUE_NO_SON_UN_SI_NI_UN_NO, ids=repr)
def test_decidir_con_algo_que_no_es_true_ni_false_expira_y_nunca_aprueba(armado, decision):
    enviar(armado, TEXTO_VPN)
    resultado = aprobar(armado, decision)
    assert resultado.aplicada is True
    assert resultado.respuesta == Respuesta(mensajes.sin_respuesta_24h(), "expirado")
    assert armado.tickets() == []
    assert armado.db.leer_aprobacion("ALFA", "h1")["estado"] == "expirada"


@pytest.mark.parametrize(
    "resume",
    [{"decision": "no"}, {"decision": "si"}, {"decision": 1}, {"decision": None}, {"otro": True}, True, "si", 1],
    ids=repr,
)
def test_el_nodo_tambien_expira_con_cualquier_valor_directo(armado, resume):
    enviar(armado, TEXTO_VPN)
    armado.ctx.grafo.invoke(Command(resume=resume), configuracion_de_hilo("h1"))
    valores = _estado_de(armado).values
    assert valores["decision"] == "expirado" and valores["resultado"] == "expirado"
    assert armado.tickets() == []


def test_un_diccionario_vacio_no_reanuda_nada_en_langgraph_y_nunca_aprueba(armado):
    # Comprobado con langgraph 1.2.24: `Command(resume={})` se ignora y el hilo sigue en pausa.
    enviar(armado, TEXTO_VPN)
    armado.ctx.grafo.invoke(Command(resume={}), configuracion_de_hilo("h1"))
    estado = _estado_de(armado)
    assert estado.next == ("esperar_aprobacion",) and "decision" not in estado.values
    assert armado.tickets() == [] and armado.db.leer_aprobacion("ALFA", "h1")["estado"] == "pendiente"


def test_solo_true_aprueba_y_solo_false_rechaza_en_el_nodo(tmp_path):
    for resume, esperado in (({"decision": True}, "aprobado"), ({"decision": False}, "rechazado")):
        banco = armar_contexto(tmp_path, guiones=guion_vpn())
        try:
            enviar(banco, TEXTO_VPN, id_hilo=f"h-{esperado}", id_mensaje=f"m-{esperado}")
            banco.ctx.grafo.invoke(Command(resume=resume), configuracion_de_hilo(f"h-{esperado}"))
            assert _estado_de(banco, f"h-{esperado}").values["decision"] == esperado
        finally:
            banco.cerrar()


def test_decidir_dos_veces_no_cambia_nada_y_lo_dice(armado):
    enviar(armado, TEXTO_VPN)
    primera = aprobar(armado, True)
    segunda = aprobar(armado, False)
    assert primera.aplicada is True
    assert segunda.aplicada is False and segunda.respuesta is None and segunda.motivo == "ya_decidida"
    assert len(armado.tickets()) == 1
    assert armado.db.leer_aprobacion("ALFA", "h1")["estado"] == "aprobada"


def test_decidir_un_hilo_que_espera_una_respuesta_no_lo_reanuda(tmp_path):
    guion = guion_vpn()
    guion["validador"] = [{
        "categoria_candidata": "Red y VPN",
        "campos": {**CAMPOS_VPN, "desde_cuando": None},
        "faltantes": ["desde_cuando"], "pregunta": "¿Desde cuándo no puedes conectarte a la VPN?",
    }]
    banco = armar_contexto(tmp_path, guiones=guion)
    try:
        enviar(banco, TEXTO_VPN)
        resultado = aprobar(banco, True)
        assert (resultado.aplicada, resultado.respuesta, resultado.motivo) == (
            False, None, "no_espera_aprobacion"
        )
        estado = _estado_de(banco)
        assert estado.next == ("preguntar",) and banco.tickets() == []
    finally:
        banco.cerrar()


def test_decidir_un_hilo_inexistente_no_hace_nada(armado):
    resultado = aprobar(armado, True, id_hilo="no-existe")
    assert (resultado.aplicada, resultado.motivo) == (False, "no_espera_aprobacion")


def test_un_mensaje_del_usuario_durante_la_espera_responde_sin_reanudar(armado):
    enviar(armado, TEXTO_VPN)
    respuesta = enviar(armado, "¿ya la aprobaron?", id_mensaje="m2")
    assert respuesta == Respuesta(mensajes.espera_aprobacion(), "en_aprobacion")
    assert _estado_de(armado).next == ("esperar_aprobacion",)
    assert armado.llamadas("validador") == (1, 0) and armado.tickets() == []


# --- expirar_pendientes (FR-25)


@pytest.fixture
def armado_dos_hilos(tmp_path):
    def doble(salida):
        return [salida, salida]

    guion = {nombre: doble(salida[0]) for nombre, salida in guion_vpn().items()}
    banco = armar_contexto(tmp_path, guiones=guion)
    yield banco
    banco.cerrar()


def test_antes_del_plazo_no_expira_nada(armado):
    enviar(armado, TEXTO_VPN)
    assert expirar_pendientes(armado.ctx, armado.reloj.ahora() + timedelta(hours=23, minutes=59)) == []
    assert armado.db.leer_aprobacion("ALFA", "h1")["estado"] == "pendiente"
    assert _estado_de(armado).next == ("esperar_aprobacion",)


def test_al_cumplirse_el_plazo_expira_avisa_al_usuario_y_no_crea_ticket(armado):
    enviar(armado, TEXTO_VPN)
    armado.reloj.avanzar(timedelta(hours=24))
    avisos = expirar_pendientes(armado.ctx, armado.reloj.ahora())  # vence_en <= ahora
    assert [(a.empresa_id, a.id_hilo, a.respuesta) for a in avisos] == [
        ("ALFA", "h1", Respuesta(mensajes.sin_respuesta_24h(), "expirado"))
    ]
    assert armado.tickets() == []
    assert armado.db.ultimo_consecutivo("ALFA", "TI", 2026) == 0
    fila = armado.db.leer_aprobacion("ALFA", "h1")
    assert (fila["estado"], fila["decidida_en"]) == ("expirada", "2026-12-03T10:00:00-06:00")


def test_expirar_dos_veces_no_repite_el_aviso(armado):
    enviar(armado, TEXTO_VPN)
    armado.reloj.avanzar(timedelta(hours=25))
    assert len(expirar_pendientes(armado.ctx, armado.reloj.ahora())) == 1
    assert expirar_pendientes(armado.ctx, armado.reloj.ahora()) == []


def test_solo_expiran_las_aprobaciones_vencidas(armado_dos_hilos):
    banco = armado_dos_hilos
    enviar(banco, TEXTO_VPN, id_hilo="h1", id_mensaje="m1")
    banco.reloj.avanzar(timedelta(hours=5))
    enviar(banco, TEXTO_VPN, id_hilo="h2", id_mensaje="m2")
    banco.reloj.avanzar(timedelta(hours=20))  # h1 lleva 25 h; h2 lleva 20 h
    avisos = expirar_pendientes(banco.ctx, banco.reloj.ahora())
    assert [a.id_hilo for a in avisos] == ["h1"]
    assert banco.db.leer_aprobacion("ALFA", "h2")["estado"] == "pendiente"
    assert _estado_de(banco, "h2").next == ("esperar_aprobacion",)


def test_un_mensaje_a_un_hilo_expirado_responde_que_esta_cerrado(armado):
    enviar(armado, TEXTO_VPN)
    armado.reloj.avanzar(timedelta(hours=24))
    expirar_pendientes(armado.ctx, armado.reloj.ahora())
    assert enviar(armado, "¿y mi solicitud?", id_mensaje="m2") == Respuesta(mensajes.hilo_cerrado(), "cerrado")
