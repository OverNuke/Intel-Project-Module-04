"""Las semillas tienen la forma que el dominio espera y solo datos sinteticos."""

import re

import pytest

from conftest import DATOS, RAIZ

EMPRESAS = ("ALFA", "BETA")
CRITERIOS_BASE = {"EM-1"} | {
    f"ESC-{grupo}{numero}"
    for grupo, cantidad in (("P", 4), ("D", 6), ("L", 4))
    for numero in range(1, cantidad + 1)
}
COLUMNAS = {
    "calendarios.csv": {"empresa_id", "mesa", "dias", "inicio", "fin",
                        "comida_inicio", "comida_fin", "zona_horaria"},
    "catalogo_servicios.csv": {"empresa_id", "mesa", "categoria", "subcategoria",
                               "campos_obligatorios", "sensible"},
    "empresas.csv": {"empresa_id", "tipo_cambio_usd_mxn", "umbral_perdida_mxn"},
    "matriz_prioridad.csv": {"empresa_id", "impacto", "urgencia", "prioridad",
                             "sla_horas_habiles"},
    "mesas.csv": {"empresa_id", "mesa_codigo", "contacto"},
    "politica_escalamiento.csv": {"empresa_id", "criterio_id", "tipo", "patron",
                                  "exclusion", "umbral_mxn", "tipo_cambio_usd_mxn",
                                  "contacto_destino", "activo"},
}
CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def correos_no_sinteticos(texto: str) -> list[str]:
    return [c for c in CORREO.findall(texto) if not c.lower().endswith(".example")]


@pytest.mark.parametrize("archivo", sorted(COLUMNAS))
def test_columnas_esperadas(leer_csv, archivo):
    filas = leer_csv(archivo)
    assert filas, f"{archivo} no tiene filas"
    assert COLUMNAS[archivo] <= set(filas[0])


@pytest.mark.parametrize("empresa", EMPRESAS)
def test_matriz_tiene_las_nueve_combinaciones(leer_csv, empresa):
    combinaciones = [
        (f["impacto"], f["urgencia"])
        for f in leer_csv("matriz_prioridad.csv")
        if f["empresa_id"] == empresa
    ]
    assert len(combinaciones) == len(set(combinaciones)) == 9


@pytest.mark.parametrize("empresa", EMPRESAS)
def test_estan_los_quince_criterios_base(leer_csv, empresa):
    ids = [
        f["criterio_id"]
        for f in leer_csv("politica_escalamiento.csv")
        if f["empresa_id"] == empresa
    ]
    assert len(CRITERIOS_BASE) == 15
    assert CRITERIOS_BASE <= set(ids)
    assert len(ids) == len(set(ids))


@pytest.mark.parametrize("empresa", EMPRESAS)
def test_umbral_y_tipo_de_cambio_coinciden_con_empresas(leer_csv, empresa):
    criterio = next(
        f for f in leer_csv("politica_escalamiento.csv")
        if f["empresa_id"] == empresa and f["criterio_id"] == "ESC-P4"
    )
    datos = next(f for f in leer_csv("empresas.csv") if f["empresa_id"] == empresa)
    assert float(criterio["umbral_mxn"]) == float(datos["umbral_perdida_mxn"])
    assert float(criterio["tipo_cambio_usd_mxn"]) == float(datos["tipo_cambio_usd_mxn"])


def test_pruebas_y_datos_solo_usan_correos_example():
    archivos = [
        ruta
        for carpeta in (RAIZ / "tests", DATOS)
        for ruta in carpeta.rglob("*")
        if ruta.suffix in {".py", ".csv", ".json"}
    ]
    assert any(ruta.name == "mesas.csv" for ruta in archivos)
    fallas = {
        ruta.name: encontrados
        for ruta in archivos
        if (encontrados := correos_no_sinteticos(ruta.read_text(encoding="utf-8-sig")))
    }
    assert fallas == {}


def test_el_detector_de_correos_rechaza_dominios_reales():
    # Se arma por partes para que este archivo no contenga la direccion.
    direccion = "alguien" + "@" + "gmail.com"
    assert correos_no_sinteticos(f"escribe a {direccion}") == [direccion]
    assert correos_no_sinteticos("escribe a ti@alfa.example") == []
