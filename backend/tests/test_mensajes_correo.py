"""Plantillas de correo (P-6, P-7, P-17; FR-20, FR-34). Funciones puras: devuelven (asunto, cuerpo)."""

import inspect

import pytest

from ariadna.dominio import mensajes
from ariadna.dominio.riesgo import EVIDENCIA_OMITIDA, Activacion, Fuente, TipoRiesgo

CONTACTO = "solicitante@alfa.example"
LINEA_OMITIDA = (
    "Aviso: el riesgo se detectó en una parte del mensaje que se ocultó por privacidad. "
    "Contacta al solicitante para confirmarlo."
)
PARAMETROS_PROHIBIDOS = {"texto_original", "original", "mensaje_original"}


def activacion(tipo=TipoRiesgo.LEGAL, evidencia="nos van a demandar hoy", criterio="ESC-L1"):
    return Activacion(criterio, tipo, evidencia, Fuente.LISTA, None)


def aprobacion():
    return mensajes.correo_aprobacion(
        empresa_id="ALFA",
        mesa="TI",
        id_hilo="hilo-1",
        categoria="Red y VPN",
        subcategoria="Acceso remoto",
        impacto="Alto",
        urgencia="Media",
        prioridad="Alta",
        fecha_limite="lunes 7 de diciembre a las 12:00",
        resumen="[Red y VPN] No conecta la VPN — oficina",
        descripcion="Qué ocurre: no conecta\nDónde: oficina",
    )


def transferencia():
    return mensajes.correo_transferencia(
        empresa_id="ALFA",
        id_hilo="hilo-1",
        motivo="preguntas_agotadas",
        fecha="2 de diciembre de 2026, 10:30",
        resumen="No puede entrar a la VPN",
        categoria_probable="Red y VPN",
        campos={"dispositivo": "laptop", "desde_cuando": "No indicado"},
    )


def emergencia(activaciones=None):
    return mensajes.correo_emergencia(
        empresa_id="ALFA",
        id_hilo="hilo-1",
        fecha="2 de diciembre de 2026, 10:30",
        mensaje_enmascarado="Hay fuego en la bodega, llámame al [TELEFONO]",
        contacto=CONTACTO,
        activaciones=activaciones or [activacion(TipoRiesgo.EMERGENCIA, "hay fuego", "EM-1")],
    )


def escalamiento(activaciones=None, tipo="legal"):
    return mensajes.correo_escalamiento(
        empresa_id="ALFA",
        id_hilo="hilo-1",
        tipo=tipo,
        fecha="2 de diciembre de 2026, 10:30",
        activaciones=activaciones or [activacion()],
    )


# --- Aprobación (FR-20)


def test_aprobacion_lleva_el_borrador_completo():
    asunto, cuerpo = aprobacion()
    assert asunto == (
        "[Ariadna] Aprobar ticket ALFA-TI · Prioridad Alta · vence lunes 7 de diciembre a las 12:00"
    )
    for esperado in (
        "Categoría: Red y VPN",
        "Subcategoría: Acceso remoto",
        "Impacto: Alto",
        "Urgencia: Media",
        "Prioridad: Alta",
        "Fecha límite: lunes 7 de diciembre a las 12:00",
        "Resumen: [Red y VPN] No conecta la VPN — oficina",
        "Qué ocurre: no conecta",
        "hilo-1",
        "aprobar",
        "rechazar",
    ):
        assert esperado in cuerpo, esperado


# --- Transferencia (P-6)


def test_transferencia_es_un_aviso_corto_con_lo_justo():
    asunto, cuerpo = transferencia()
    assert asunto == "[Ariadna · TRANSFERENCIA] ALFA hilo-1"
    for esperado in (
        "Motivo: No se completaron los datos tras las preguntas de seguimiento",
        "Fecha: 2 de diciembre de 2026, 10:30",
        "Resumen: No puede entrar a la VPN",
        "Categoría probable: Red y VPN",
        "- dispositivo: laptop",
        "- desde_cuando: No indicado",
        "ver hilo-1",
    ):
        assert esperado in cuerpo, esperado
    minusculas = cuerpo.lower()
    for ausente in ("contacto", "transcripci", "preguntas y respuestas"):
        assert ausente not in minusculas, ausente


@pytest.mark.parametrize(
    "motivo",
    ["preguntas_agotadas", "categoria_sensible", "prioridad_critica", "falla_modelo", "formato_invalido"],
)
def test_cada_motivo_de_transferencia_se_explica(motivo):
    _, cuerpo = mensajes.correo_transferencia(
        empresa_id="ALFA", id_hilo="h", motivo=motivo, fecha="hoy", resumen="r",
        categoria_probable=None, campos={},
    )
    assert "Motivo: " in cuerpo and motivo not in cuerpo


def test_un_motivo_desconocido_falla():
    with pytest.raises(ValueError, match="otro"):
        mensajes.correo_transferencia(
            empresa_id="ALFA", id_hilo="h", motivo="otro", fecha="hoy", resumen="r",
            categoria_probable=None, campos={},
        )


# --- Emergencia (P-7: con contacto y mensaje enmascarado)


def test_emergencia_lleva_contacto_y_mensaje_enmascarado():
    asunto, cuerpo = emergencia()
    assert asunto == "[Ariadna · EMERGENCIA] ALFA hilo-1"
    assert f"Contacto del solicitante: {CONTACTO}" in cuerpo
    assert "Mensaje (enmascarado): Hay fuego en la bodega, llámame al [TELEFONO]" in cuerpo
    assert "EM-1" in cuerpo and "hay fuego" in cuerpo and "lista" in cuerpo


def test_emergencia_sin_contacto_lo_dice():
    _, cuerpo = mensajes.correo_emergencia(
        empresa_id="ALFA", id_hilo="h", fecha="hoy", mensaje_enmascarado="fuego",
        contacto="", activaciones=[activacion(TipoRiesgo.EMERGENCIA, "hay fuego", "EM-1")],
    )
    assert "Contacto del solicitante: no disponible" in cuerpo


# --- Escalamiento (P-7: sin contacto, con criterio, evidencia y fuente)


def test_escalamiento_lleva_criterio_evidencia_y_fuente_sin_contacto():
    asunto, cuerpo = escalamiento()
    assert asunto == "[Ariadna · ESCALAMIENTO · legal] ALFA hilo-1"
    assert "ESC-L1" in cuerpo and "nos van a demandar hoy" in cuerpo and "Fuente: lista" in cuerpo
    assert "ver hilo-1" in cuerpo
    assert "contacto" not in cuerpo.lower()


def test_escalamiento_de_la_senal_del_enrutador_indica_la_fuente():
    senal = Activacion(None, TipoRiesgo.LEGAL, "nos van a demandar hoy", Fuente.ENRUTADOR, None)
    _, cuerpo = escalamiento([senal])
    assert "Fuente: enrutador" in cuerpo and "sin criterio" in cuerpo


# --- Evidencia omitida (P-17)


def test_la_evidencia_omitida_agrega_la_linea_fija():
    omitida = activacion(evidencia=EVIDENCIA_OMITIDA)
    assert mensajes.linea_evidencia_omitida([omitida]) == LINEA_OMITIDA
    assert LINEA_OMITIDA in escalamiento([omitida])[1]
    omitida_em = activacion(TipoRiesgo.EMERGENCIA, EVIDENCIA_OMITIDA, "EM-1")
    assert LINEA_OMITIDA in emergencia([omitida_em])[1]


def test_con_que_una_activacion_la_traiga_basta():
    mezcla = [activacion(), activacion(evidencia=EVIDENCIA_OMITIDA, criterio="ESC-L2")]
    assert LINEA_OMITIDA in escalamiento(mezcla)[1]


def test_sin_evidencia_omitida_no_hay_linea():
    assert mensajes.linea_evidencia_omitida([activacion()]) is None
    assert mensajes.linea_evidencia_omitida([]) is None
    assert LINEA_OMITIDA not in escalamiento()[1]
    assert LINEA_OMITIDA not in emergencia()[1]


# --- Forma: ninguna recibe el texto original (P-16)


@pytest.mark.parametrize(
    "plantilla",
    [
        mensajes.correo_aprobacion,
        mensajes.correo_transferencia,
        mensajes.correo_emergencia,
        mensajes.correo_escalamiento,
    ],
)
def test_ninguna_plantilla_recibe_el_texto_original(plantilla):
    assert not set(inspect.signature(plantilla).parameters) & PARAMETROS_PROHIBIDOS


@pytest.mark.parametrize(
    "plantilla",
    [mensajes.correo_aprobacion, mensajes.correo_transferencia, mensajes.correo_escalamiento],
)
def test_solo_el_correo_de_emergencia_recibe_el_contacto(plantilla):
    assert "contacto" not in inspect.signature(plantilla).parameters
    assert "contacto" in inspect.signature(mensajes.correo_emergencia).parameters


def test_todas_devuelven_asunto_y_cuerpo_de_texto():
    for resultado in (aprobacion(), transferencia(), emergencia(), escalamiento()):
        asunto, cuerpo = resultado
        assert isinstance(asunto, str) and isinstance(cuerpo, str)
        assert asunto and cuerpo and "\n" not in asunto
