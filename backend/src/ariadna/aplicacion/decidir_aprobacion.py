"""decidir_aprobacion: la decision de la mesa sobre un hilo que espera aprobacion (D-51, D-53).

En la etapa 2 esto es una funcion; `aprobar` y `rechazar` como comandos son de la etapa 3.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from langgraph.types import Command

from ariadna.aplicacion.contexto import Contexto
from ariadna.aplicacion.enviar_formulario import fila_del_catalogo, obligatorios_de
from ariadna.aplicacion.enviar_mensaje import (
    Respuesta,
    configuracion_de_hilo,
    leer_respuesta,
    pausa_de,
)
from ariadna.dominio.completitud import IMPACTOS, URGENCIAS
from ariadna.dominio.formulario import CANAL, faltantes


@dataclass(frozen=True)
class ResultadoDecision:
    aplicada: bool
    respuesta: Respuesta | None
    # por que NO se aplico: "expirada" (llego despues del plazo), "ya_decidida" o "no_espera_aprobacion"
    motivo: str | None = None


def esta_esperando_aprobacion(estado: object) -> bool:
    pausa = pausa_de(estado)
    return pausa is not None and pausa["tipo"] == "aprobacion"


def _problema_del_ajuste(ctx: Contexto, valores: Mapping[str, Any], ajuste: Mapping[str, str] | None) -> str | None:
    """Lo que TI fija al aprobar un borrador manual (SDD 015), revisado ANTES de reanudar el grafo."""
    ajuste = ajuste or {}
    if ajuste.get("impacto") not in IMPACTOS or ajuste.get("urgencia") not in URGENCIAS:
        return "requiere_impacto_y_urgencia"
    categoria, subcategoria = ajuste.get("categoria"), ajuste.get("subcategoria")
    if not categoria and not subcategoria:
        return None
    fila = fila_del_catalogo(ctx, categoria, subcategoria)
    if fila is None:
        return "categoria_invalida"
    # BR-2: no se registra una categoria cuyos datos obligatorios no se llenaron.
    return "faltan_datos_de_la_categoria" if faltantes(obligatorios_de(fila), valores["campos"]) else None


def decidir_aprobacion(
    ctx: Contexto, *, empresa_id: str, id_hilo: str, decision: object, ajuste: Mapping[str, str] | None = None
) -> ResultadoDecision:
    config = configuracion_de_hilo(id_hilo)
    estado = ctx.grafo.get_state(config)
    if not esta_esperando_aprobacion(estado):
        # Decidir dos veces, o un hilo pausado en una pregunta, terminado o inexistente: no cambia nada.
        ya_decidida = bool(estado.values) and not estado.next
        return ResultadoDecision(False, None, "ya_decidida" if ya_decidida else "no_espera_aprobacion")
    # D-51: solo `True` aprueba y solo `False` rechaza. Lo demas llega como None y expira.
    # Se normaliza aqui porque un objeto cualquiera no se puede guardar en el checkpoint.
    normalizada = decision if decision is True or decision is False else None
    reanudacion: dict[str, Any] = {"decision": normalizada}
    if estado.values.get("canal") == CANAL:
        if normalizada is True:
            problema = _problema_del_ajuste(ctx, estado.values, ajuste)
            if problema:  # no se reanuda: la solicitud sigue pendiente y sana
                return ResultadoDecision(False, None, problema)
            reanudacion |= ajuste
    elif ajuste:
        return ResultadoDecision(False, None, "ajuste_no_permitido")
    ctx.grafo.invoke(Command(resume=reanudacion), config)
    estado = ctx.grafo.get_state(config)
    respuesta = leer_respuesta(estado)
    # M8d: el nodo `esperar_aprobacion` es quien compara el plazo (no se compara aqui). Si la mesa mando un
    # si o un no y el resultado fue `expirado`, su decision llego tarde y se ignoro: la mesa debe saberlo.
    if normalizada is not None and estado.values.get("decision") == "expirado":
        return ResultadoDecision(False, respuesta, "expirada")
    return ResultadoDecision(True, respuesta)
