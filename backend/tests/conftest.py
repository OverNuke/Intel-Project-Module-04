"""Lectura de las semillas CSV para las pruebas. El dominio nunca lee archivos."""

import csv
import os
from pathlib import Path

import pytest

# Se fijan al importar el conftest, antes de que cualquier prueba importe langgraph.
# Asignar (no setdefault): aunque el entorno diga otra cosa, las pruebas no usan la red (NFR-12).
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGGRAPH_STRICT_MSGPACK"] = "true"

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"


def _leer_csv(nombre: str) -> list[dict[str, str]]:
    # utf-8-sig tolera un BOM si alguien guarda el archivo desde Excel.
    with (DATOS / nombre).open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo))


@pytest.fixture(scope="session")
def leer_csv():
    return _leer_csv
