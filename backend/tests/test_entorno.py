"""Entorno de pruebas: trazas apagadas, msgpack estricto y versiones fijadas (NFR-12)."""

import os
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def test_langgraph_esta_en_la_version_autorizada():
    assert version("langgraph") == "1.2.24"
    assert version("langgraph-checkpoint-sqlite") == "3.1.3"


def test_las_trazas_estan_apagadas_y_msgpack_es_estricto():
    assert os.environ["LANGSMITH_TRACING"] == "false"
    assert os.environ["LANGCHAIN_TRACING_V2"] == "false"
    assert os.environ["LANGGRAPH_STRICT_MSGPACK"] == "true"


def test_el_conftest_apaga_las_trazas_aunque_el_entorno_las_active():
    entorno = {
        **os.environ,
        "LANGSMITH_TRACING": "true",
        "LANGCHAIN_TRACING_V2": "true",
        "LANGGRAPH_STRICT_MSGPACK": "false",
    }
    resultado = subprocess.run(
        [
            sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
            "tests/test_entorno.py::test_las_trazas_estan_apagadas_y_msgpack_es_estricto",
        ],
        cwd=RAIZ, env=entorno, capture_output=True, text=True, check=False,
    )
    assert resultado.returncode == 0, resultado.stdout + resultado.stderr
