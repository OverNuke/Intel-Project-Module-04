"""Capas de la etapa 2 (criterio 23; P-20, ADR-0002): listas de permitidos leidas con `ast`.

Es una lista de permitidos y no de prohibidos: un modulo que nadie previo (por ejemplo `requests`)
tambien debe fallar. No se edita `test_arquitectura.py`, que vigila `dominio/` desde la etapa 1.
"""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src" / "ariadna"

# (biblioteca estandar acordada, terceros acordados, prefijos de ariadna permitidos)
REGLAS = {
    "dominio": (
        {"__future__", "collections", "dataclasses", "datetime", "enum", "math", "re", "typing",
         "unicodedata", "zoneinfo"},
        set(),
        ("ariadna.dominio",),
    ),
    "agentes": (
        {"__future__", "collections", "json", "typing"},
        {"pydantic"},
        ("ariadna.agentes",),
    ),
    "grafo": (
        {"__future__", "collections", "dataclasses", "datetime", "enum", "operator", "time", "typing"},
        {"langgraph", "pydantic"},
        ("ariadna.dominio", "ariadna.grafo", "ariadna.agentes.contratos"),
    ),
}


def _propio(modulo: str, prefijos: tuple[str, ...]) -> bool:
    return any(modulo == p or modulo.startswith(p + ".") for p in prefijos)


def imports_fuera_de_la_lista(codigo: str, capa: str) -> list[str]:
    estandar, terceros, prefijos = REGLAS[capa]
    fuera = []
    for nodo in ast.walk(ast.parse(codigo)):
        if isinstance(nodo, ast.Import):
            modulos = [a.name for a in nodo.names]
        elif isinstance(nodo, ast.ImportFrom):
            if nodo.level > 0:  # los imports relativos se prohiben: el origen no se lee a simple vista
                fuera.append("." * nodo.level + (nodo.module or ""))
                continue
            modulos = [nodo.module or ""]
        else:
            continue
        for modulo in modulos:
            raiz = modulo.split(".")[0]
            if modulo.startswith("ariadna"):
                if not _propio(modulo, prefijos):
                    fuera.append(modulo)
            elif raiz not in estandar and raiz not in terceros:
                fuera.append(modulo)
    return fuera


def usos_de_langsmith(codigo: str) -> list[str]:
    usos = []
    for nodo in ast.walk(ast.parse(codigo)):
        if isinstance(nodo, ast.Import):
            usos += [a.name for a in nodo.names if a.name.split(".")[0] == "langsmith"]
        elif isinstance(nodo, ast.ImportFrom) and (nodo.module or "").split(".")[0] == "langsmith":
            usos.append(nodo.module or "")
        elif isinstance(nodo, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            for decorador in nodo.decorator_list:
                destino = decorador.func if isinstance(decorador, ast.Call) else decorador
                nombre = getattr(destino, "id", getattr(destino, "attr", ""))
                if nombre == "traceable":
                    usos.append(f"@traceable en {nodo.name}")
    return usos


@pytest.mark.parametrize("capa", sorted(REGLAS))
def test_cada_capa_solo_importa_lo_permitido(capa):
    archivos = sorted((SRC / capa).rglob("*.py"))
    assert archivos, f"no se encontro ningun modulo en {capa}/"
    fallas = {
        str(a.relative_to(SRC)): encontrados
        for a in archivos
        if (encontrados := imports_fuera_de_la_lista(a.read_text(encoding="utf-8"), capa))
    }
    assert fallas == {}


def test_grafo_no_importa_infraestructura_ni_aplicacion():
    for archivo in (SRC / "grafo").rglob("*.py"):
        fuera = imports_fuera_de_la_lista(archivo.read_text(encoding="utf-8"), "grafo")
        assert not any(m.startswith(("ariadna.infraestructura", "ariadna.aplicacion")) for m in fuera)


def test_aplicacion_no_usa_langsmith():
    archivos = sorted((SRC / "aplicacion").rglob("*.py"))
    assert archivos
    assert {a.name: u for a in archivos if (u := usos_de_langsmith(a.read_text(encoding="utf-8")))} == {}


# --- Los detectores tambien tienen que poder fallar


@pytest.mark.parametrize(
    ("capa", "codigo"),
    [
        ("grafo", "from ariadna.infraestructura.mesa_db import MesaDB"),
        ("grafo", "import ariadna.infraestructura"),
        ("grafo", "from ariadna.aplicacion import contexto"),
        ("grafo", "from ariadna.agentes.simulados import AgenteSimulado"),
        ("grafo", "import sqlite3"),
        ("grafo", "import requests"),
        ("grafo", "import langsmith"),
        ("grafo", "from ..infraestructura import mesa_db"),
        ("dominio", "from ariadna.grafo import estado"),
        ("dominio", "import langgraph"),
        ("agentes", "from ariadna.grafo.puertos import Correo"),
        ("agentes", "import httpx"),
    ],
)
def test_el_detector_rechaza_imports_puestos_a_proposito(capa, codigo):
    assert imports_fuera_de_la_lista(codigo, capa) != []


@pytest.mark.parametrize(
    ("capa", "codigo"),
    [
        ("grafo", "from langgraph.graph import StateGraph"),
        ("grafo", "from ariadna.dominio.riesgo import Salida"),
        ("grafo", "from ariadna.agentes.contratos import interpretar"),
        ("grafo", "import operator"),
        ("dominio", "import re"),
        ("agentes", "from pydantic import BaseModel"),
    ],
)
def test_el_detector_acepta_lo_permitido(capa, codigo):
    assert imports_fuera_de_la_lista(codigo, capa) == []


@pytest.mark.parametrize(
    "codigo",
    [
        "import langsmith",
        "from langsmith import traceable",
        "from langsmith.run_helpers import trace",
        "@traceable\ndef f():\n    pass",
        "@traceable(name='x')\ndef f():\n    pass",
        "@ls.traceable\nclass C:\n    pass",
    ],
)
def test_el_detector_de_langsmith_encuentra_sus_usos(codigo):
    assert usos_de_langsmith(codigo) != []


def test_el_detector_de_langsmith_no_inventa_usos():
    assert usos_de_langsmith("import json\n\n@staticmethod\ndef f():\n    pass") == []
