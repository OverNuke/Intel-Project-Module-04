"""Textos fijos al usuario (SRS 2.3, 2.4 y 4.2; FR-24, NFR-16). Funciones puras."""

import re

import pytest

from ariadna.dominio import mensajes

NO_PUDE_AVISAR = "No pude avisar a una persona del área; comunícate directamente con la mesa de TI."


# --- Textos del SRS, exactos


def test_aprobado_lleva_folio_prioridad_y_fecha():
    assert mensajes.aprobado(
        folio="ALFA-TI-2026-000001", prioridad="Alta", fecha_limite="lunes 7 de diciembre a las 12:00"
    ) == (
        "Listo, registré tu solicitud. Folio: ALFA-TI-2026-000001. Prioridad: Alta. "
        "Fecha límite de atención: lunes 7 de diciembre a las 12:00. Un agente de TI la atenderá."
    )


def test_textos_fijos_sin_parametros():
    assert mensajes.rechazado() == (
        "Un agente de TI revisó tu solicitud y no la registró. Si falta algo, envía una nueva "
        "solicitud con más detalle y la reviso de nuevo."
    )
    assert mensajes.sin_respuesta_24h() == (
        "Tu solicitud sigue en revisión y todavía no tiene folio. Si es urgente, comunícate "
        "directamente con la mesa de TI."
    )
    assert mensajes.otra_area() == (
        "En esta versión solo atiendo solicitudes de TI. Para este tema comunícate directamente "
        "con el área correspondiente."
    )
    assert mensajes.fuera_de_alcance() == (
        "No puedo ayudarte con eso. Atiendo incidentes y solicitudes de las áreas de la empresa; "
        "si necesitas algo de ese tipo, cuéntame qué ocurre."
    )
    assert mensajes.bloqueado() == (
        "No pude procesar ese mensaje. Por favor describe tu problema o solicitud sin incluir "
        "contraseñas ni instrucciones para mí."
    )
    assert mensajes.entrada_vacia() == "¿Qué problema tienes?"


def test_transferencias_con_aviso_enviado():
    assert mensajes.preguntas_agotadas() == (
        "No pude reunir todo lo necesario. Pasé tu solicitud a una persona del área con lo que "
        "ya me contaste; te contactarán."
    )
    assert mensajes.critica() == (
        "Tu solicitud es crítica, así que la pasé de inmediato a una persona de TI. Te contactarán."
    )
    assert mensajes.falla_modelo() == (
        "Tuve un problema técnico al procesar tu solicitud. Ya avisé a una persona del área para "
        "que la revise."
    )


def test_emergencia_usa_el_numero_interno_tal_cual_sin_repetir_ext():  # Q-1
    texto = mensajes.emergencia(numero_emergencias="911", numero_interno="ext. 100")
    assert texto == (
        "Esto parece una emergencia. Si hay alguien en peligro, llama ahora al 911 y a ext. 100. "
        "Ariadna no atiende emergencias; ya avisé a una persona."
    )
    assert "ext. ext." not in texto


@pytest.mark.parametrize("sin_numero", [None, "", "   "])
def test_emergencia_sin_numero_interno_o_sin_numero_de_emergencias_usa_911(sin_numero):
    texto = mensajes.emergencia(numero_emergencias=sin_numero, numero_interno=sin_numero)
    assert "llama ahora al 911." in texto


@pytest.mark.parametrize(
    ("tipo", "esperado"),
    [
        (
            "perdida",
            "Tu caso describe una posible pérdida económica, así que lo pasé de inmediato a "
            "Operaciones. Una persona te contactará. Por favor no compartas datos personales ni "
            "confidenciales por este canal.",
        ),
        (
            "laboral",
            "Tu caso describe un asunto laboral, así que lo pasé de inmediato a Recursos Humanos. "
            "Una persona te contactará. Por favor no compartas datos personales ni "
            "confidenciales por este canal.",
        ),
        (
            "legal",
            "Tu caso describe un asunto legal, así que lo pasé de inmediato a Jurídico. Una "
            "persona te contactará. Por favor no compartas datos personales ni confidenciales "
            "por este canal.",
        ),
    ],
)
def test_escalamiento_nombra_el_area_y_no_una_direccion(tipo, esperado):  # Q-3
    assert mensajes.escalamiento(tipo=tipo) == esperado
    assert "@" not in esperado


def test_escalamiento_con_tipo_desconocido_falla():
    with pytest.raises(ValueError, match="invento"):
        mensajes.escalamiento(tipo="invento")


# --- Variante cuando el aviso falló (Q-2)


def test_las_transferencias_dicen_cuando_no_se_pudo_avisar():
    variantes = [
        mensajes.preguntas_agotadas(avisado=False),
        mensajes.critica(avisado=False),
        mensajes.falla_modelo(avisado=False),
        mensajes.emergencia(numero_emergencias="911", numero_interno="ext. 100", avisado=False),
        mensajes.escalamiento(tipo="legal", avisado=False),
    ]
    for texto in variantes:
        assert NO_PUDE_AVISAR in texto
        assert "ya avisé" not in texto.lower()
        assert "te contactarán" not in texto.lower()
        assert "una persona te contactará" not in texto.lower()


def test_la_emergencia_sin_aviso_conserva_el_911():
    texto = mensajes.emergencia(numero_emergencias="911", numero_interno="ext. 100", avisado=False)
    assert "911" in texto and "ext. 100" in texto


# --- Textos nuevos que propone el plan (Q-6)


def test_espera_de_aprobacion_y_hilo_cerrado():
    assert mensajes.espera_aprobacion() == (
        "Tu solicitud está completa. Un agente de TI la revisará y te aviso el resultado."
    )
    assert mensajes.hilo_cerrado() == (
        "Esa solicitud ya está cerrada. Si necesitas algo más, inicia una solicitud nueva."
    )


# --- Motivo de transferencia -> texto (DP-17)


def test_formato_invalido_usa_el_texto_de_falla_del_modelo():
    assert mensajes.texto_de_motivo("formato_invalido") == mensajes.falla_modelo()
    assert mensajes.texto_de_motivo("formato_invalido", avisado=False) == mensajes.falla_modelo(
        avisado=False
    )


@pytest.mark.parametrize(
    ("motivo", "esperado"),
    [
        ("preguntas_agotadas", mensajes.preguntas_agotadas),
        ("prioridad_critica", mensajes.critica),
        ("falla_modelo", mensajes.falla_modelo),
        ("categoria_sensible", mensajes.pidio_persona),
    ],
)
def test_cada_motivo_tiene_su_texto(motivo, esperado):
    assert mensajes.texto_de_motivo(motivo) == esperado()
    assert NO_PUDE_AVISAR in mensajes.texto_de_motivo(motivo, avisado=False)


def test_un_motivo_desconocido_falla_en_vez_de_inventar_un_texto():
    with pytest.raises(ValueError, match="otro_motivo"):
        mensajes.texto_de_motivo("otro_motivo")


# --- Todas las plantillas cumplen FR-24 y NFR-16


def _todas():
    for avisado in (True, False):
        yield mensajes.preguntas_agotadas(avisado=avisado)
        yield mensajes.critica(avisado=avisado)
        yield mensajes.falla_modelo(avisado=avisado)
        yield mensajes.pidio_persona(avisado=avisado)
        yield mensajes.emergencia(
            numero_emergencias="911", numero_interno="ext. 100", avisado=avisado
        )
        yield mensajes.emergencia(numero_emergencias=None, numero_interno=None, avisado=avisado)
        for tipo in ("perdida", "laboral", "legal"):
            yield mensajes.escalamiento(tipo=tipo, avisado=avisado)
    yield mensajes.aprobado(
        folio="ALFA-TI-2026-000001", prioridad="Media", fecha_limite="martes 8 de diciembre a las 10:00"
    )
    yield mensajes.rechazado()
    yield mensajes.sin_respuesta_24h()
    yield mensajes.otra_area()
    yield mensajes.fuera_de_alcance()
    yield mensajes.bloqueado()
    yield mensajes.entrada_vacia()
    yield mensajes.espera_aprobacion()
    yield mensajes.hilo_cerrado()
    yield mensajes.limite_de_pasos()
    yield mensajes.servicio_no_disponible()
    yield mensajes.servicio_no_disponible(401)


def test_todas_las_plantillas_son_cortas_con_una_sola_pregunta_y_sin_llaves():
    textos = list(_todas())
    assert len(textos) > 25
    for texto in textos:
        assert len(texto.split()) <= 80, texto
        assert texto.count("?") <= 1, texto
        assert not re.search(r"[{}]", texto), texto
        assert texto == texto.strip() and texto


def test_ningun_texto_lleva_correos():
    assert not any("@" in texto for texto in _todas())
