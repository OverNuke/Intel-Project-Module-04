"""Composicion: abre `mesa.db` y `estado.db` y arma el grafo (spec 004 M1; P-20).

Es la raiz de composicion: aqui, y no en `grafo/`, se conoce `infraestructura/`. El grafo recibe el checkpointer
inyectado. No lee ni crea variables de entorno: quien llama decide la carpeta, los agentes y los servicios.
"""

import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ariadna.aplicacion.contexto import Contexto
from ariadna.grafo.construir import construir_grafo
from ariadna.grafo.puertos import Configuracion, Notificador, Reloj
from ariadna.infraestructura.checkpointer import abrir_checkpointer, cerrar_checkpointer
from ariadna.infraestructura.mesa_db import MesaDB
from ariadna.infraestructura.reintentos_modelo import ESPERAS_MODELO

ARCHIVO_DE_LA_MESA = "mesa.db"  # tickets, folios, contactos, aprobaciones, avisos, medicion
ARCHIVO_DEL_ESTADO = "estado.db"  # el checkpointer: el estado de cada hilo y su pausa


@dataclass(frozen=True)
class Aplicacion:
    ctx: Contexto
    cerrar: Callable[[], None]


def abrir_aplicacion(
    carpeta: str | Path,
    *,
    agentes: Any,
    crear_notificador: Callable[[MesaDB, Reloj], Notificador],
    festivos: Any,
    config: Configuracion,
    reloj: Reloj,
    esperas: Sequence[float] = ESPERAS_MODELO,
    dormir: Callable[[float], None] = time.sleep,
) -> Aplicacion:
    """Crea la carpeta si falta, abre las dos bases y arma el grafo.

    `crear_notificador` recibe la base y el reloj porque el notificador simulado guarda ahi sus correos.
    """
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    db = MesaDB(carpeta / ARCHIVO_DE_LA_MESA, reloj=reloj)
    try:
        saver = abrir_checkpointer(carpeta / ARCHIVO_DEL_ESTADO)
    except Exception:
        db.cerrar()  # no dejar la primera base abierta si la segunda no abre
        raise
    grafo = construir_grafo(
        agentes=agentes, notificador=crear_notificador(db, reloj), festivos=festivos, registro=db,
        config=config, reloj=reloj, checkpointer=saver, esperas=esperas, dormir=dormir,
    )

    def cerrar() -> None:
        cerrar_checkpointer(saver)
        db.cerrar()

    return Aplicacion(Contexto(grafo=grafo, registro=db, config=config, reloj=reloj), cerrar)
