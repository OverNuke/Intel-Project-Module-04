"""Prueba mínima (sin modelo ni llaves): pausa, persistencia y reejecución del nodo."""
import sqlite3
import sys
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class Estado(TypedDict, total=False):
    decision: str


def aprobacion(estado: Estado):
    with open("ejecuciones.log", "a", encoding="utf-8") as f:
        f.write("entro al nodo\n")  # efecto ANTES de interrupt
    respuesta = interrupt({"pregunta": "¿Aprobar?"})
    return {"decision": respuesta}


def construir(conn):
    g = StateGraph(Estado)
    g.add_node("aprobacion", aprobacion)
    g.add_edge(START, "aprobacion")
    g.add_edge("aprobacion", END)
    return g.compile(checkpointer=SqliteSaver(conn))


if __name__ == "__main__":
    conn = sqlite3.connect("estado.db", check_same_thread=False)
    grafo = construir(conn)
    cfg = {"configurable": {"thread_id": "hilo-demo"}}
    if sys.argv[1] == "iniciar":
        r = grafo.invoke({}, cfg)
        print("pausado:", "__interrupt__" in r)
    else:
        r = grafo.invoke(Command(resume="aprobado"), cfg)
        print("resultado:", r)
        print("veces que entró al nodo:", len(open("ejecuciones.log", encoding="utf-8").readlines()))
