"""ver_estado: el paquete G.3 de un hilo para la persona de la mesa (FR-34, P-6, NFR-37).

El correo de aviso es corto; aqui se consulta lo completo. Todo sale del estado del grafo
(texto ya enmascarado) salvo el contacto, que se lee de su propia tabla (FR-19).
"""

from typing import Any

from ariadna.aplicacion.contexto import Contexto
from ariadna.aplicacion.enviar_mensaje import HiloInterrumpido, configuracion_de_hilo, pausa_de
from ariadna.dominio import mensajes
from ariadna.grafo.estado import activaciones_desde_dicts


def situacion_de(estado: Any) -> str:
    try:
        pausa = pausa_de(estado)
    except HiloInterrumpido:
        return "interrumpido"  # un nodo lanzo una excepcion: el hilo quedo a medias
    if pausa is None:
        return "terminado"
    return "esperando_respuesta" if pausa["tipo"] == "pregunta" else "esperando_aprobacion"


def ver_estado(ctx: Contexto, *, empresa_id: str, id_hilo: str) -> dict[str, Any]:
    estado = ctx.grafo.get_state(configuracion_de_hilo(id_hilo))
    valores = estado.values
    if not valores:
        return {"existe": False, "id_hilo": id_hilo}
    transcripcion = list(valores.get("mensajes", []))
    preguntas = list(valores.get("preguntas", []))
    respuestas = transcripcion[1:]  # el primero abrio el hilo; los demas contestan preguntas
    activaciones = activaciones_desde_dicts(valores.get("evaluacion"))
    return {
        "existe": True,
        "id_hilo": id_hilo,
        "situacion": situacion_de(estado),
        "motivo": valores.get("motivo"),
        "resultado": valores.get("resultado"),
        "folio": valores.get("folio"),
        "resumen": valores.get("resumen"),
        "campos": valores.get("campos", {}),
        "preguntas_y_respuestas": [
            {"pregunta": p, "respuesta": r} for p, r in zip(preguntas, respuestas, strict=False)
        ],
        "transcripcion": transcripcion,
        "contacto": ctx.registro.leer_contacto(empresa_id, id_hilo),
        "aviso_evidencia_omitida": mensajes.linea_evidencia_omitida(activaciones),  # P-17
    }
