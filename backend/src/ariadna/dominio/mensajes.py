"""Textos al usuario y plantillas de correo (SRS 2.3, 2.4 y 4.2; FR-24, NFR-16).

Funciones puras: ninguna recibe el texto original del usuario (P-16) ni un correo
(los destinos salen de la configuracion, P-1). Los textos son datos fijos; los
parametros son valores ya calculados por el codigo, nunca salidas libres de un modelo.
"""

from collections.abc import Mapping, Sequence

from ariadna.dominio.recorte import recortar
from ariadna.dominio.riesgo import EVIDENCIA_OMITIDA, Activacion

# N-3: lo libre que entra a un correo obligatorio se acota ANTES de armarlo, para que el contacto, las lineas
# de activacion y el pie sobrevivan. Con 31 activaciones el cuerpo cabe en el limite de 8000 del esquema.
_MENSAJE_MAXIMO = 1500
_EVIDENCIA_MAXIMA = 120
_VALOR_DE_CAMPO_MAXIMO = 200

# Q-2: cuando el aviso por correo fallo, el texto no puede decir "ya avise".
_NO_PUDE_AVISAR = "No pude avisar a una persona del área; comunícate directamente con la mesa de TI."
_NO_COMPARTIR = "Por favor no compartas datos personales ni confidenciales por este canal."

_EMERGENCIA_POR_DEFECTO = "911"


def _con_aviso(avisado: bool, texto_si: str, texto_no: str) -> str:
    return texto_si if avisado else f"{texto_no} {_NO_PUDE_AVISAR}"


# --- SRS 2.3 y 2.4


def aprobado(*, folio: str, prioridad: str, fecha_limite: str) -> str:
    return (
        f"Listo, registré tu solicitud. Folio: {folio}. Prioridad: {prioridad}. "
        f"Fecha límite de atención: {fecha_limite}. Un agente de TI la atenderá."
    )


def rechazado() -> str:
    return (
        "Un agente de TI revisó tu solicitud y no la registró. Si falta algo, envía una nueva "
        "solicitud con más detalle y la reviso de nuevo."
    )


def sin_respuesta_24h() -> str:
    return (
        "Tu solicitud sigue en revisión y todavía no tiene folio. Si es urgente, comunícate "
        "directamente con la mesa de TI."
    )


def otra_area() -> str:
    return (
        "En esta versión solo atiendo solicitudes de TI. Para este tema comunícate directamente "
        "con el área correspondiente."
    )


def fuera_de_alcance() -> str:
    return (
        "No puedo ayudarte con eso. Atiendo incidentes y solicitudes de las áreas de la empresa; "
        "si necesitas algo de ese tipo, cuéntame qué ocurre."
    )


def bloqueado() -> str:
    return (
        "No pude procesar ese mensaje. Por favor describe tu problema o solicitud sin incluir "
        "contraseñas ni instrucciones para mí."
    )


def entrada_vacia() -> str:
    return "¿Qué problema tienes?"


# --- Transferencias a una persona (con y sin aviso enviado)


def preguntas_agotadas(*, avisado: bool = True) -> str:
    return _con_aviso(
        avisado,
        "No pude reunir todo lo necesario. Pasé tu solicitud a una persona del área con lo que "
        "ya me contaste; te contactarán.",
        "No pude reunir todo lo necesario con lo que me contaste.",
    )


def pidio_persona(*, avisado: bool = True) -> str:
    return _con_aviso(
        avisado,
        "Claro. Pasé tu solicitud a una persona del área; te contactarán.",
        "Tu solicitud necesita a una persona del área.",
    )


def critica(*, avisado: bool = True) -> str:
    return _con_aviso(
        avisado,
        "Tu solicitud es crítica, así que la pasé de inmediato a una persona de TI. "
        "Te contactarán.",
        "Tu solicitud es crítica y necesita a una persona de TI.",
    )


def falla_modelo(*, avisado: bool = True) -> str:
    return _con_aviso(
        avisado,
        "Tuve un problema técnico al procesar tu solicitud. Ya avisé a una persona del área "
        "para que la revise.",
        "Tuve un problema técnico al procesar tu solicitud.",
    )


def emergencia(
    *, numero_emergencias: str | None, numero_interno: str | None, avisado: bool = True
) -> str:
    """Q-1: `numero_interno` se usa tal cual ("ext. 100"); sin numero, solo el de emergencias.

    FR-35: si faltan datos de la empresa se usa el 911.
    """
    emergencias = (numero_emergencias or "").strip() or _EMERGENCIA_POR_DEFECTO
    interno = (numero_interno or "").strip()
    numeros = f"{emergencias} y a {interno}" if interno else emergencias
    inicio = f"Esto parece una emergencia. Si hay alguien en peligro, llama ahora al {numeros}."
    return _con_aviso(
        avisado,
        f"{inicio} Ariadna no atiende emergencias; ya avisé a una persona.",
        f"{inicio} Ariadna no atiende emergencias.",
    )


# Q-3: el mensaje nombra el area, nunca una direccion de correo.
_ESCALAMIENTO = {
    "perdida": ("una posible pérdida económica", "Operaciones"),
    "laboral": ("un asunto laboral", "Recursos Humanos"),
    "legal": ("un asunto legal", "Jurídico"),
}


def destino_de_escalamiento(tipo: str) -> tuple[str, str]:
    """(que describe el caso, area que lo atiende). Lo usan el texto al usuario y el aviso fijo de la web."""
    if tipo not in _ESCALAMIENTO:
        raise ValueError(f"tipo de escalamiento desconocido: {tipo!r}")
    return _ESCALAMIENTO[tipo]


def escalamiento(*, tipo: str, avisado: bool = True) -> str:
    descripcion, area = destino_de_escalamiento(tipo)
    return (
        _con_aviso(
            avisado,
            f"Tu caso describe {descripcion}, así que lo pasé de inmediato a {area}. "
            "Una persona te contactará.",
            f"Tu caso describe {descripcion} y necesita a {area}.",
        )
        + f" {_NO_COMPARTIR}"
    )


# --- Textos nuevos del plan (Q-6)


def espera_aprobacion() -> str:
    return "Tu solicitud está completa. Un agente de TI la revisará y te aviso el resultado."


def hilo_cerrado() -> str:
    return "Esa solicitud ya está cerrada. Si necesitas algo más, inicia una solicitud nueva."


def servicio_no_disponible(codigo: int | None = None) -> str:
    """El modelo no se puede usar (4xx o caida de red). Con `codigo` el texto abre con "Error 401."; sin el, no.

    No dice que se avisó a alguien: este camino no avisa. El texto es fijo; el codigo es un entero del proveedor.
    """
    return _con_codigo(codigo) + "Lo sentimos, tenemos problemas técnicos. El servicio se restablecerá a la brevedad."


def _con_codigo(codigo: int | None) -> str:
    return "" if codigo is None else f"Error {codigo}. "


def limite_de_pasos() -> str:
    """Red de seguridad si el grafo excede `recursion_limit` (registro M3). No dice que se avisó a nadie: no se avisó."""
    return "No pude terminar de procesar tu solicitud. Comunícate directamente con la mesa de TI."


# --- Motivo de transferencia -> texto (DP-17)

_TEXTO_DE_MOTIVO = {
    "preguntas_agotadas": preguntas_agotadas,
    "prioridad_critica": critica,
    "falla_modelo": falla_modelo,
    "formato_invalido": falla_modelo,  # DP-17: mismo texto que la falla del modelo
    "categoria_sensible": pidio_persona,
}


def texto_de_motivo(motivo: str, *, avisado: bool = True) -> str:
    """El texto del motivo de una transferencia que no es emergencia ni escalamiento."""
    if motivo not in _TEXTO_DE_MOTIVO:
        raise ValueError(f"motivo de transferencia desconocido: {motivo!r}")
    return _TEXTO_DE_MOTIVO[motivo](avisado=avisado)


# --- Correos a personas (FR-20, FR-34; P-6, P-7, P-17)
# Cada plantilla devuelve (asunto, cuerpo) en texto plano. Los valores ya vienen
# enmascarados o son fijos; ninguna plantilla recibe el texto original (P-16).
# Solo el correo de emergencia recibe el contacto del solicitante (P-7).

_LINEA_EVIDENCIA_OMITIDA = (
    "Aviso: el riesgo se detectó en una parte del mensaje que se ocultó por privacidad. "
    "Contacta al solicitante para confirmarlo."
)

_MOTIVOS_DE_TRANSFERENCIA = {
    "preguntas_agotadas": "No se completaron los datos tras las preguntas de seguimiento",
    "categoria_sensible": "La categoría es sensible y requiere la atención de una persona",
    "prioridad_critica": "La prioridad resultó crítica y no se automatiza",
    "falla_modelo": "El modelo no estuvo disponible o no pudo clasificar la solicitud",
    "formato_invalido": "La descripción redactada no cumplió el formato tras reintentar",
}


def linea_evidencia_omitida(activaciones: Sequence[Activacion]) -> str | None:
    """P-17: la linea fija, o None si ninguna evidencia fue omitida."""
    if any(a.evidencia == EVIDENCIA_OMITIDA for a in activaciones):
        return _LINEA_EVIDENCIA_OMITIDA
    return None


def _lineas_de_activaciones(activaciones: Sequence[Activacion]) -> list[str]:
    return [
        f"- Criterio: {a.criterio_id or '(sin criterio)'} | Evidencia: {recortar(a.evidencia, _EVIDENCIA_MAXIMA)} "
        f"| Fuente: {a.fuente}"
        for a in activaciones
    ]


def correo_aprobacion(
    *,
    empresa_id: str,
    mesa: str,
    id_hilo: str,
    categoria: str,
    subcategoria: str,
    impacto: str,
    urgencia: str,
    prioridad: str,
    fecha_limite: str,
    resumen: str,
    descripcion: str,
) -> tuple[str, str]:
    """Borrador para la mesa (FR-20). Sin contacto del solicitante (BR-9)."""
    asunto = (
        f"[Ariadna] Aprobar ticket {empresa_id}-{mesa} · Prioridad {prioridad} "
        f"· vence {fecha_limite}"
    )
    cuerpo = "\n".join([
        f"Categoría: {categoria}",
        f"Subcategoría: {subcategoria}",
        f"Impacto: {impacto}",
        f"Urgencia: {urgencia}",
        f"Prioridad: {prioridad}",
        f"Fecha límite: {fecha_limite}",
        f"Resumen: {resumen}",
        "Descripción:",
        descripcion,
        "",
        f"Hilo: {id_hilo}",
        "Decisión: responde aprobar o rechazar.",
    ])
    return asunto, cuerpo


def correo_aprobacion_manual(
    *,
    empresa_id: str,
    mesa: str,
    id_hilo: str,
    categoria: str,
    subcategoria: str,
    resumen: str,
    descripcion: str,
) -> tuple[str, str]:
    """Borrador llenado a mano (SDD 015): aun no tiene prioridad ni fecha limite. Sin contacto (BR-9)."""
    asunto = f"[Ariadna] Revisar solicitud manual {empresa_id}-{mesa} · sin prioridad"
    cuerpo = "\n".join([
        f"Categoría: {categoria}",
        f"Subcategoría: {subcategoria}",
        "Sin prioridad: fija impacto y urgencia al decidir.",
        f"Resumen: {resumen}",
        "Descripción:",
        descripcion,
        "",
        f"Hilo: {id_hilo}",
        "Decisión: aprueba o rechaza desde la mesa.",
    ])
    return asunto, cuerpo


def correo_transferencia(
    *,
    empresa_id: str,
    id_hilo: str,
    motivo: str,
    fecha: str,
    resumen: str,
    categoria_probable: str | None,
    campos: Mapping[str, str],
) -> tuple[str, str]:
    """Aviso corto a TI (P-6): sin contacto, sin transcripcion, sin preguntas y respuestas."""
    if motivo not in _MOTIVOS_DE_TRANSFERENCIA:
        raise ValueError(f"motivo de transferencia desconocido: {motivo!r}")
    datos = [
        f"- {nombre}: {recortar(valor, _VALOR_DE_CAMPO_MAXIMO)}" for nombre, valor in campos.items()
    ] or ["- ninguno"]
    cuerpo = "\n".join([
        f"Motivo: {_MOTIVOS_DE_TRANSFERENCIA[motivo]}",
        f"Fecha: {fecha}",
        f"Resumen: {resumen}",
        f"Categoría probable: {categoria_probable or 'No indicada'}",
        "Datos extraídos:",
        *datos,
        "",
        f"Para ver el detalle completo: ver {id_hilo}",
    ])
    return f"[Ariadna · TRANSFERENCIA] {empresa_id} {id_hilo}", cuerpo


def correo_emergencia(
    *,
    empresa_id: str,
    id_hilo: str,
    fecha: str,
    mensaje_enmascarado: str,
    contacto: str,
    activaciones: Sequence[Activacion],
) -> tuple[str, str]:
    """P-7: ante un riesgo para personas hay que localizar a quien avisó."""
    lineas = [
        f"Fecha: {fecha}",
        f"Contacto del solicitante: {contacto.strip() or 'no disponible'}",
        f"Mensaje (enmascarado): {recortar(mensaje_enmascarado, _MENSAJE_MAXIMO)}",
        "Activaciones:",
        *_lineas_de_activaciones(activaciones),
    ]
    omitida = linea_evidencia_omitida(activaciones)
    if omitida:
        lineas += ["", omitida]
    return f"[Ariadna · EMERGENCIA] {empresa_id} {id_hilo}", "\n".join(lineas)


def correo_escalamiento(
    *,
    empresa_id: str,
    id_hilo: str,
    tipo: str,
    fecha: str,
    activaciones: Sequence[Activacion],
) -> tuple[str, str]:
    """P-7: criterio, evidencia y fuente; sin contacto. El detalle va en `ver <hilo>`."""
    lineas = [
        f"Fecha: {fecha}",
        f"Tipo: {tipo}",
        "Activaciones:",
        *_lineas_de_activaciones(activaciones),
    ]
    omitida = linea_evidencia_omitida(activaciones)
    if omitida:
        lineas += ["", omitida]
    lineas += ["", f"Para ver el detalle completo: ver {id_hilo}"]
    return f"[Ariadna · ESCALAMIENTO · {tipo}] {empresa_id} {id_hilo}", "\n".join(lineas)


# --- BR-8: aviso cuando se oculto una credencial (spec 011)

_ADVERTENCIA_DE_CREDENCIAL = (
    "Oculté una contraseña o clave que venía en tu mensaje. No la compartas por este canal; si es real, cámbiala."
)
_SEPARADOR = "\n\n"


def con_advertencia_de_credencial(respuesta: str) -> str:
    """La advertencia va ANTES: la respuesta puede terminar en una pregunta de hasta 80 palabras (FR-24, D-30)."""
    return f"{_ADVERTENCIA_DE_CREDENCIAL}{_SEPARADOR}{respuesta}"


def separar_advertencia(texto: str) -> tuple[str | None, str]:
    """(advertencia, respuesta) de un texto guardado; la advertencia es `None` si no la lleva."""
    inicio = _ADVERTENCIA_DE_CREDENCIAL + _SEPARADOR
    if texto.startswith(inicio):
        return _ADVERTENCIA_DE_CREDENCIAL, texto.removeprefix(inicio)
    return None, texto
