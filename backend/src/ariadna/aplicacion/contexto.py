"""Contexto: las piezas que `aplicacion/` necesita ya ensambladas (raiz de composicion)."""

from dataclasses import dataclass
from typing import Any

from ariadna.grafo.puertos import Configuracion, Reloj
from ariadna.infraestructura.mesa_db import MesaDB


@dataclass(frozen=True)
class Contexto:
    grafo: Any  # el grafo compilado: solo se usan `invoke` y `get_state`
    registro: MesaDB
    config: Configuracion
    reloj: Reloj
