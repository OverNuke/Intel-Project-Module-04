"""Los limites no rompen una ruta obligatoria (spec 004 C13; N-3; SRS BR-13, BR-15, P-19).

Un correo de emergencia o de escalamiento sale SIEMPRE, aunque el texto del usuario sea enorme: el codigo
recorta con una marca visible en vez de rechazar. Y un borrador que no cabe en el esquema del ticket no llega
al aprobador (segunda parte, al final de este archivo).
"""

import pytest
from ayudas import DESCRIPCION_VPN, armar_contexto, enviar, guion_vpn

from ariadna.dominio import mensajes
from ariadna.dominio.recorte import MARCA
from ariadna.grafo.nodos import crear_nodos

CONTACTO = "persona@alfa.example"
CUERPO_MAXIMO = 8000


@pytest.fixture
def armado(tmp_path):
    banco = armar_contexto(tmp_path, guiones=guion_vpn())
    yield banco
    banco.cerrar()


def _estado(mensaje, activaciones, **extra):
    return {
        "empresa_id": "ALFA", "id_hilo": "h1", "id_mensaje": "m1", "canal": "chat",
        "recibido_en": "2026-12-02T10:00:00-06:00", "mensajes": [mensaje], "bandera": "ninguna",
        "es_respuesta": False, "salida_riesgo": "emergencia", "avisos": [], "evaluacion": activaciones,
    } | extra


def _activacion(n, evidencia):
    return {"criterio_id": f"EM-{n}", "tipo": "emergencia", "evidencia": evidencia, "fuente": "lista",
            "contacto_destino": ""}


def test_una_emergencia_de_50_000_caracteres_envia_el_correo_recortado_y_conserva_lo_esencial(armado):
    enorme = "Hay fuego en la bodega " + "a" * 50_000
    armado.db.guardar_contacto("ALFA", "h1", CONTACTO)
    salida = crear_nodos(**armado.deps)["transferir"](_estado(enorme, [_activacion(1, enorme)]))
    (correo,) = armado.correos()
    assert len(correo["cuerpo"]) <= CUERPO_MAXIMO
    assert MARCA in correo["cuerpo"]  # el recorte se ve
    assert f"Contacto del solicitante: {CONTACTO}" in correo["cuerpo"]  # P-7
    assert "Criterio: EM-1" in correo["cuerpo"]  # las lineas de activacion sobreviven
    assert salida["resultado"] == "transferido" and salida["motivo"] == "emergencia"
    assert salida["respuesta"] == mensajes.emergencia(numero_emergencias="911", numero_interno="ext. 100", avisado=True)


def test_31_activaciones_con_evidencia_enorme_caben_y_conservan_el_contacto(armado):
    armado.db.guardar_contacto("ALFA", "h1", CONTACTO)
    activaciones = [_activacion(n, "e" * 10_000) for n in range(1, 32)]
    crear_nodos(**armado.deps)["transferir"](_estado("Hay fuego en la bodega", activaciones))
    (correo,) = armado.correos()
    assert len(correo["cuerpo"]) <= CUERPO_MAXIMO
    assert f"Contacto del solicitante: {CONTACTO}" in correo["cuerpo"]
    assert all(f"Criterio: EM-{n} " in correo["cuerpo"] for n in range(1, 32))  # ninguna linea se pierde


def test_un_escalamiento_con_evidencia_enorme_conserva_el_pie_de_ver_el_detalle(armado):
    activaciones = [{"criterio_id": "ESC-L1", "tipo": "legal", "evidencia": "d" * 50_000, "fuente": "lista",
                     "contacto_destino": ""}]
    crear_nodos(**armado.deps)["transferir"](_estado("un cliente amenazó con demandarnos", activaciones,
                                                    salida_riesgo="escalamiento"))
    (correo,) = armado.correos()
    assert len(correo["cuerpo"]) <= CUERPO_MAXIMO
    assert correo["cuerpo"].endswith("Para ver el detalle completo: ver h1")


def test_una_transferencia_con_un_campo_enorme_conserva_el_pie_de_ver_el_detalle(armado):
    estado = _estado("No puedo conectarme", [], salida_riesgo="continuar", motivo="falla_modelo",
                     campos={"mensaje_error": "m" * 50_000}, categoria=None)
    crear_nodos(**armado.deps)["transferir"](estado)
    (correo,) = armado.correos()
    assert len(correo["cuerpo"]) <= CUERPO_MAXIMO
    assert MARCA in correo["cuerpo"]
    assert correo["cuerpo"].endswith("Para ver el detalle completo: ver h1")


def test_de_punta_a_punta_una_emergencia_de_50_000_caracteres_avisa_y_responde(armado):
    respuesta = enviar(armado, "Hay fuego en la bodega. " + "a" * 50_000, contacto=CONTACTO)
    assert respuesta.resultado == "transferido"
    assert respuesta.respuesta == mensajes.emergencia(numero_emergencias="911", numero_interno="ext. 100", avisado=True)
    (correo,) = armado.correos()
    assert correo["tipo"] == "emergencia" and len(correo["cuerpo"]) <= CUERPO_MAXIMO
    assert f"Contacto del solicitante: {CONTACTO}" in correo["cuerpo"]
    assert "Criterio: EM-" in correo["cuerpo"]


# --- C13, segunda parte: un borrador que no cabe no llega al aprobador

BUENA = {"resumen": "[Red y VPN] No conecta a la VPN — desde casa", "descripcion": DESCRIPCION_VPN}
GRANDE = {
    "resumen": "[Red y VPN] No conecta a la VPN — desde casa",
    # Pasa el formato del dominio (cinco rotulos en orden) pero mide 5 000 caracteres: solo el esquema la rechaza.
    "descripcion": DESCRIPCION_VPN.replace("Qué ocurre: no conecta a la VPN", "Qué ocurre: " + "x" * 5000),
}
TEXTO_VPN = "No puedo conectarme a la VPN desde casa"


def con_redacciones(*salidas):
    guion = guion_vpn()
    guion["redactor"] = list(salidas)
    return guion


def test_el_borrador_de_prueba_pasa_el_formato_del_dominio_y_mide_mas_que_el_esquema():
    from ariadna.dominio.formato import verificar_formato

    assert verificar_formato(GRANDE["resumen"], GRANDE["descripcion"]) == []
    assert len(GRANDE["descripcion"]) > 2000


def test_un_redactor_que_devuelve_5000_caracteres_dos_veces_termina_en_transferencia_sin_aprobador(tmp_path):
    banco = armar_contexto(tmp_path, guiones=con_redacciones(GRANDE, GRANDE))
    try:
        respuesta = enviar(banco, TEXTO_VPN)
        assert respuesta.resultado == "transferido"
        assert banco.llamadas("redactor") == (2, 0)  # una redaccion y una mas, nunca una tercera
        assert banco.consulta("SELECT * FROM aprobaciones") == []  # no hubo pausa de aprobacion
        assert banco.tickets() == []
        assert [c["tipo"] for c in banco.correos()] == ["transferencia"]  # ningun correo de aprobacion
        assert banco.consulta("SELECT motivo_rechazo_o_transferencia FROM medicion") == [("formato_invalido",)]
        assert banco.ctx.grafo.get_state({"configurable": {"thread_id": "h1"}}).next == ()
    finally:
        banco.cerrar()


def test_si_la_segunda_redaccion_si_cabe_el_flujo_sigue_a_la_aprobacion(tmp_path):
    banco = armar_contexto(tmp_path, guiones=con_redacciones(GRANDE, BUENA))
    try:
        assert enviar(banco, TEXTO_VPN).resultado == "en_aprobacion"
        assert banco.llamadas("redactor") == (2, 0)
        assert [c["tipo"] for c in banco.correos()] == ["aprobacion"]
    finally:
        banco.cerrar()


def test_el_problema_del_esquema_no_copia_el_texto_del_borrador_al_estado(tmp_path):
    banco = armar_contexto(tmp_path, guiones=con_redacciones(GRANDE, GRANDE))
    try:
        enviar(banco, TEXTO_VPN)
        historial = banco.ctx.grafo.get_state_history({"configurable": {"thread_id": "h1"}})
        problemas = [p for h in historial for p in h.values.get("problemas_formato", [])]
        assert any("descripcion" in p for p in problemas)
        assert not any("xxxxxxxxxx" in p for p in problemas)
    finally:
        banco.cerrar()
