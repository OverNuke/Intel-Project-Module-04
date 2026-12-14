"""Construye el grafo: nodos, aristas y checkpointer (raiz de composicion, a mano).

`grafo/` no importa `infraestructura/` (P-20): todo llega por parametros.
"""

import time
from collections.abc import Callable, Sequence
from typing import Any

from langgraph.graph import END, START, StateGraph

from ariadna.grafo import nodos as n
from ariadna.grafo.estado import Estado


def construir_grafo(
    *,
    agentes: Any,
    notificador: Any,
    festivos: Any,
    registro: Any,
    config: Any,
    reloj: Any,
    checkpointer: Any,
    esperas: Sequence[float] = (10, 30, 60),
    dormir: Callable[[float], None] = time.sleep,
):
    definidos = n.crear_nodos(
        agentes=agentes, notificador=notificador, festivos=festivos, registro=registro,
        config=config, reloj=reloj, esperas=esperas, dormir=dormir,
    )
    grafo = StateGraph(Estado)
    for nombre, nodo in definidos.items():
        grafo.add_node(nombre, nodo)

    grafo.add_edge(START, "evaluar_riesgo")
    grafo.add_conditional_edges(
        "evaluar_riesgo", n.tras_evaluar_riesgo,
        ["transferir", "responder_bloqueo", "pedir_problema", "validar", "enrutar", "armar_borrador_manual"],
    )
    grafo.add_conditional_edges("enrutar", n.si_falla_enrutar, ["transferir", "verificar_senal"])
    grafo.add_conditional_edges(
        "verificar_senal", n.tras_verificar_senal(config.mesa),
        ["transferir", "responder_limite", "validar"],
    )
    grafo.add_conditional_edges("validar", n.si_falla_validar, ["transferir", "clasificar"])
    grafo.add_conditional_edges("clasificar", n.si_falla_clasificar, ["transferir", "completitud"])
    grafo.add_conditional_edges(
        "completitud", n.tras_completitud, ["prioridad_sla", "preguntar", "transferir"]
    )
    grafo.add_edge("preguntar", "evaluar_riesgo")
    grafo.add_edge("armar_borrador_manual", "verificar_formato")  # formulario manual (SDD 015)
    grafo.add_edge("prioridad_sla", "regla_modo")
    grafo.add_conditional_edges("regla_modo", n.tras_regla_modo, ["transferir", "redactar"])
    grafo.add_conditional_edges("redactar", n.si_falla_redactar, ["transferir", "verificar_formato"])
    grafo.add_conditional_edges(
        "verificar_formato", n.tras_verificar_formato, ["avisar_aprobador", "redactar", "transferir"]
    )
    grafo.add_edge("avisar_aprobador", "esperar_aprobacion")
    grafo.add_conditional_edges(
        "esperar_aprobacion", n.tras_esperar_aprobacion,
        ["registrar", "responder_sin_registro", "transferir"],
    )
    grafo.add_edge("registrar", "responder_folio")
    for terminal in (
        "responder_folio", "responder_sin_registro", "responder_bloqueo", "responder_limite",
        "pedir_problema", "transferir",
    ):
        grafo.add_edge(terminal, "medir")
    grafo.add_edge("medir", END)
    return grafo.compile(checkpointer=checkpointer)
