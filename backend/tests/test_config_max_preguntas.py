"""`max_preguntas` por empresa en la configuracion (spec 005 C1, C5; SRS BR-14(b), BR-16).

Los CSV de prueba van en un directorio temporal: `backend/datos/` no se toca.
"""

import csv
import shutil
from pathlib import Path

import pytest

from ariadna.infraestructura.semillas import cargar_configuracion

DATOS = Path(__file__).resolve().parent.parent / "datos"


@pytest.fixture
def datos(tmp_path):
    destino = tmp_path / "datos"
    shutil.copytree(DATOS, destino)
    return destino


def reescribir_empresas(datos: Path, empresa: str, valor: str | None):
    """Pone `valor` en la columna de `empresa`; con None quita la columna completa."""
    ruta = datos / "empresas.csv"
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
        columnas = list(filas[0])
    for fila in filas:
        if valor is None:
            fila.pop("max_preguntas", None)
        elif fila["empresa_id"] == empresa:
            fila["max_preguntas"] = valor
        else:
            fila.setdefault("max_preguntas", "7")  # la otra empresa queda valida
    if valor is None:
        columnas = [c for c in columnas if c != "max_preguntas"]
    elif "max_preguntas" not in columnas:
        columnas.append("max_preguntas")
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=columnas)
        escritor.writeheader()
        escritor.writerows(filas)


@pytest.mark.parametrize("empresa", ["ALFA", "BETA"])
def test_c1_las_semillas_traen_un_max_preguntas_de_7(empresa):
    config = cargar_configuracion(empresa)
    assert config.max_preguntas == 7
    assert type(config.max_preguntas) is int  # C5: un entero, nunca un texto ni "sin limite"


@pytest.mark.parametrize("valor", ["1", "15", " 7 "])
def test_c1_los_valores_del_rango_se_aceptan(datos, valor):
    reescribir_empresas(datos, "ALFA", valor)
    assert cargar_configuracion("ALFA", datos=datos).max_preguntas == int(valor)


@pytest.mark.parametrize("valor", ["0", "16", "-1", "x", "", "7.5", "siete", "∞", "None"])
def test_c1_c5_un_valor_fuera_del_rango_o_que_no_es_entero_lanza_value_error_con_la_empresa(datos, valor):
    reescribir_empresas(datos, "ALFA", valor)
    with pytest.raises(ValueError, match="ALFA") as error:
        cargar_configuracion("ALFA", datos=datos)
    assert "max_preguntas" in str(error.value) and "1 a 15" in str(error.value)


def test_c1_una_columna_ausente_lanza_value_error_con_la_empresa(datos):
    reescribir_empresas(datos, "ALFA", None)
    with pytest.raises(ValueError, match="ALFA") as error:
        cargar_configuracion("ALFA", datos=datos)
    assert "max_preguntas" in str(error.value)


def test_el_valor_de_una_empresa_no_afecta_a_la_otra(datos):
    reescribir_empresas(datos, "BETA", "12")
    assert cargar_configuracion("ALFA", datos=datos).max_preguntas == 7
    assert cargar_configuracion("BETA", datos=datos).max_preguntas == 12


def test_el_csv_de_prueba_conserva_el_resto_de_la_configuracion(datos):
    # Control: el reescrito no cambia nada mas, asi que los fallos de arriba son por max_preguntas.
    reescribir_empresas(datos, "ALFA", "7")
    base, copia = cargar_configuracion("ALFA"), cargar_configuracion("ALFA", datos=datos)
    assert copia == base
