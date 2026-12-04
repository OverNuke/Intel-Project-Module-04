"""Lectura del catalogo para el servidor `mesa` (registro D1, M8; decision A del 2026-12-03).

El servidor lee solo `catalogo_servicios.csv`, filtrado por empresa y mesa. No abre `mesa.db`: ahi estan los
contactos y los correos, que son datos de personas (BR-9, P-2).
"""

import ast
import csv
from pathlib import Path

import pytest

from ariadna.agentes.contratos import CategoriaCatalogo
from ariadna.infraestructura.semillas import cargar_configuracion
from mcp_mesa.catalogo import leer_catalogo

CARPETA_MCP_MESA = Path(__file__).resolve().parent.parent / "mcp_mesa"
COLUMNAS = [
    "empresa_id", "mesa", "categoria", "subcategoria", "tipo_default",
    "palabras_clave", "campos_obligatorios", "promovible", "sensible",
]


def _datos_con(tmp_path: Path, filas: list[dict[str, str]]) -> Path:
    with (tmp_path / "catalogo_servicios.csv").open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS)
        escritor.writeheader()
        escritor.writerows(filas)
    return tmp_path


def _fila(empresa: str, mesa: str, categoria: str, obligatorios: str = "a|b") -> dict[str, str]:
    return {
        "empresa_id": empresa, "mesa": mesa, "categoria": categoria, "subcategoria": f"sub de {categoria}",
        "tipo_default": "incidente", "palabras_clave": "x", "campos_obligatorios": obligatorios,
        "promovible": "no", "sensible": "no",
    }


def test_devuelve_las_filas_de_ti_de_la_empresa():
    filas = leer_catalogo("ALFA", "TI")
    assert len(filas) == 22
    assert all(isinstance(f, CategoriaCatalogo) for f in filas)


def test_coincide_con_el_catalogo_que_arma_el_grafo():
    esperado = [
        (f["categoria"], f["subcategoria"], [c for c in f["campos_obligatorios"].split("|") if c])
        for f in cargar_configuracion("ALFA").catalogo_ti
    ]
    recibido = [(f.categoria, f.subcategoria, f.campos_obligatorios) for f in leer_catalogo("ALFA", "TI")]
    assert recibido == esperado


def test_los_campos_obligatorios_son_una_lista():
    primera = leer_catalogo("ALFA", "TI")[0]
    assert primera.campos_obligatorios == ["tipo_equipo", "sintoma", "desde_cuando", "ubicacion"]


def test_no_mezcla_empresas(tmp_path):
    datos = _datos_con(tmp_path, [_fila("ALFA", "TI", "solo de ALFA"), _fila("BETA", "TI", "solo de BETA")])
    assert [f.categoria for f in leer_catalogo("ALFA", "TI", datos=datos)] == ["solo de ALFA"]
    assert [f.categoria for f in leer_catalogo("BETA", "TI", datos=datos)] == ["solo de BETA"]


def test_no_mezcla_mesas(tmp_path):
    datos = _datos_con(tmp_path, [_fila("ALFA", "TI", "de TI"), _fila("ALFA", "MTO", "de mantenimiento")])
    assert [f.categoria for f in leer_catalogo("ALFA", "MTO", datos=datos)] == ["de mantenimiento"]


def test_una_mesa_sin_catalogo_devuelve_lista_vacia():
    assert leer_catalogo("ALFA", "NO-EXISTE") == []


def test_una_empresa_desconocida_es_un_error_de_configuracion():
    with pytest.raises(ValueError, match="empresa desconocida"):
        leer_catalogo("GAMMA", "TI")


def test_basta_con_el_csv_del_catalogo(tmp_path):
    """Sin `mesa.db` ni los demas CSV: es lo unico que debe llevar la imagen que se publica."""
    datos = _datos_con(tmp_path, [_fila("ALFA", "TI", "unica")])
    assert [f.categoria for f in leer_catalogo("ALFA", "TI", datos=datos)] == ["unica"]


def test_sin_obligatorios_la_lista_queda_vacia(tmp_path):
    datos = _datos_con(tmp_path, [_fila("ALFA", "TI", "libre", obligatorios="")])
    assert leer_catalogo("ALFA", "TI", datos=datos)[0].campos_obligatorios == []


def test_el_servidor_no_importa_sqlite_ni_la_infraestructura():
    """Decision A: `mesa.db` guarda contactos y correos. Ningun modulo de `mcp_mesa/` puede abrirla."""
    archivos = sorted(CARPETA_MCP_MESA.glob("*.py"))
    assert archivos, "no se encontro ningun modulo en mcp_mesa/"
    importados = set()
    for archivo in archivos:
        for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.Import):
                importados |= {a.name for a in nodo.names}
            elif isinstance(nodo, ast.ImportFrom):
                importados.add(nodo.module or "")
    prohibidos = {m for m in importados if m.split(".")[0] == "sqlite3" or "infraestructura" in m}
    assert prohibidos == set()
