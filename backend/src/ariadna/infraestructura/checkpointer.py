"""Checkpointer SQLite: abre `estado.db` (el estado de los hilos; mesa.db es aparte)."""

import sqlite3
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver


def abrir_checkpointer(ruta: str | Path) -> SqliteSaver:
    # Entre hilos del servidor lo protege el candado de `SqliteSaver`, y `setup()` activa WAL. `timeout` es el
    # `busy_timeout`: cuanto espera si otro proceso esta escribiendo (spec 006 §7).
    conexion = sqlite3.connect(str(ruta), check_same_thread=False, timeout=5.0)
    saver = SqliteSaver(conexion)
    saver.setup()
    return saver


def cerrar_checkpointer(saver: SqliteSaver) -> None:
    saver.conn.close()
