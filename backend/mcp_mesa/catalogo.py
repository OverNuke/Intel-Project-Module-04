"""Lee el catalogo de servicios para el servidor `mesa` (registro D1, M8; decision A del 2026-12-03).

Lee solo `datos/catalogo_servicios.csv`, filtrado por empresa y mesa. No abre `mesa.db`: ahi estan los
contactos y los correos, que son datos de personas (BR-9, P-2), y este servidor se publica en linea.
La forma de cada fila es la misma `CategoriaCatalogo` que arma el grafo (`grafo/nodos.py`).
"""

import csv
from pathlib import Path

from ariadna.agentes.contratos import CategoriaCatalogo

DATOS = Path(__file__).resolve().parent.parent / "datos"
ARCHIVO = "catalogo_servicios.csv"


def leer_catalogo(empresa_id: str, mesa: str, *, datos: Path = DATOS) -> list[CategoriaCatalogo]:
    """Categorias de la mesa para esa empresa; vacia si la mesa no tiene catalogo.

    Una empresa que no aparece en el archivo es un error de configuracion, no una lista vacia: asi un
    `MESA_EMPRESA_ID` mal escrito se nota al arrancar y no cuando el modelo recibe un catalogo vacio.
    """
    with (datos / ARCHIVO).open(encoding="utf-8-sig", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    if not any(f["empresa_id"] == empresa_id for f in filas):
        raise ValueError(f"empresa desconocida: {empresa_id!r}")
    return [
        CategoriaCatalogo(
            categoria=f["categoria"],
            subcategoria=f["subcategoria"],
            campos_obligatorios=[c for c in f["campos_obligatorios"].split("|") if c],
        )
        for f in filas
        if f["empresa_id"] == empresa_id and f["mesa"] == mesa
    ]
