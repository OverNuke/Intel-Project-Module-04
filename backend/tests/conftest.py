"""Lectura de las semillas CSV para las pruebas. El dominio nunca lee archivos."""

import csv
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"


def _leer_csv(nombre: str) -> list[dict[str, str]]:
    # utf-8-sig tolera un BOM si alguien guarda el archivo desde Excel.
    with (DATOS / nombre).open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo))


@pytest.fixture(scope="session")
def leer_csv():
    return _leer_csv
