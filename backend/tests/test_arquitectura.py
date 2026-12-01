"""ADR-0002, regla 3: dominio/ no importa nada fuera de la lista permitida.

Es una lista de permitidos, no de prohibidos: sqlite3 es biblioteca estandar y
una prueba de "solo biblioteca estandar" lo dejaria pasar.
"""

import ast
from pathlib import Path

import pytest

DOMINIO = Path(__file__).resolve().parent.parent / "src" / "ariadna" / "dominio"

PERMITIDOS = {
    "__future__",
    "collections",
    "dataclasses",
    "datetime",
    "enum",
    "math",
    "re",
    "typing",
    "unicodedata",
    "zoneinfo",
}
PAQUETE_PROPIO = "ariadna.dominio"


def _permitido(modulo: str) -> bool:
    if modulo == PAQUETE_PROPIO or modulo.startswith(PAQUETE_PROPIO + "."):
        return True
    return modulo.split(".")[0] in PERMITIDOS


def imports_prohibidos(codigo: str) -> list[str]:
    prohibidos = []
    for nodo in ast.walk(ast.parse(codigo)):
        if isinstance(nodo, ast.Import):
            prohibidos += [a.name for a in nodo.names if not _permitido(a.name)]
        elif isinstance(nodo, ast.ImportFrom):
            if nodo.level > 1:  # "from .." sale de dominio/
                prohibidos.append("." * nodo.level + (nodo.module or ""))
            elif nodo.level == 0 and not _permitido(nodo.module):
                prohibidos.append(nodo.module)
    return prohibidos


def test_dominio_solo_usa_imports_permitidos():
    archivos = list(DOMINIO.rglob("*.py"))
    assert archivos, "no se encontro ningun modulo en dominio/"
    fallas = {
        archivo.name: encontrados
        for archivo in archivos
        if (encontrados := imports_prohibidos(archivo.read_text(encoding="utf-8")))
    }
    assert fallas == {}


@pytest.mark.parametrize(
    "codigo",
    [
        "import sqlite3",
        "from sqlite3 import connect",
        "import langchain",
        "from langgraph.graph import StateGraph",
        "import csv",
        "from ariadna.infraestructura import correo",
        "from .. import infraestructura",
    ],
)
def test_el_detector_rechaza_imports_prohibidos(codigo):
    assert imports_prohibidos(codigo) != []


@pytest.mark.parametrize(
    "codigo",
    [
        "import re",
        "from datetime import datetime",
        "from ariadna.dominio.texto import normalizar",
        "from .texto import normalizar",
    ],
)
def test_el_detector_acepta_imports_permitidos(codigo):
    assert imports_prohibidos(codigo) == []
