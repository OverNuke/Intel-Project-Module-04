"""Esquemas de entrada de las herramientas de LECTURA (registro M8; SRS BR-16, NFR-30).

`consultar_catalogo` la pide el modelo; `consultar_festivos` la llama solo el codigo. Ninguna lleva
`empresa_id`: lo pone el codigo (BR-16). Campos extra prohibidos y largos maximos, como los de escritura.
"""

import pytest
from pydantic import ValidationError

from ariadna.grafo.herramientas import EntradaConsultarCatalogo, EntradaConsultarFestivos

# --- consultar_catalogo


def test_el_catalogo_acepta_una_mesa_valida():
    assert EntradaConsultarCatalogo(mesa="TI").mesa == "TI"


def test_la_mesa_del_catalogo_es_TI_por_defecto():
    assert EntradaConsultarCatalogo().mesa == "TI"


def test_el_catalogo_no_declara_empresa_id_como_campo():
    assert "empresa_id" not in EntradaConsultarCatalogo.model_fields


@pytest.mark.parametrize("campo", ["empresa_id", "folio", "inventado"])
def test_el_catalogo_rechaza_campos_extra(campo):
    with pytest.raises(ValidationError) as error:
        EntradaConsultarCatalogo(**{"mesa": "TI", campo: "x"})
    assert error.value.errors()[0]["type"] == "extra_forbidden"


def test_el_catalogo_rechaza_una_mesa_demasiado_larga():
    with pytest.raises(ValidationError) as error:
        EntradaConsultarCatalogo(mesa="T" * 17)
    assert error.value.errors()[0]["type"] == "string_too_long"


def test_el_catalogo_acepta_una_mesa_de_exactamente_el_maximo():
    assert EntradaConsultarCatalogo(mesa="T" * 16).mesa == "T" * 16


def test_el_catalogo_rechaza_una_mesa_vacia():
    with pytest.raises(ValidationError) as error:
        EntradaConsultarCatalogo(mesa="")
    assert error.value.errors()[0]["type"] == "string_too_short"


# --- consultar_festivos


def test_los_festivos_aceptan_anio_y_pais_validos():
    entrada = EntradaConsultarFestivos(anio=2026, pais="MX")
    assert (entrada.anio, entrada.pais) == (2026, "MX")


def test_el_pais_de_los_festivos_es_MX_por_defecto():
    assert EntradaConsultarFestivos(anio=2026).pais == "MX"


def test_los_festivos_no_declaran_empresa_id_como_campo():
    assert "empresa_id" not in EntradaConsultarFestivos.model_fields


@pytest.mark.parametrize("campo", ["empresa_id", "inventado"])
def test_los_festivos_rechazan_campos_extra(campo):
    with pytest.raises(ValidationError) as error:
        EntradaConsultarFestivos(**{"anio": 2026, campo: "x"})
    assert error.value.errors()[0]["type"] == "extra_forbidden"


@pytest.mark.parametrize("anio", [1999, 2101])
def test_los_festivos_rechazan_un_anio_fuera_de_rango(anio):
    with pytest.raises(ValidationError):
        EntradaConsultarFestivos(anio=anio)


@pytest.mark.parametrize("pais", ["M", "MEX", ""])
def test_los_festivos_rechazan_un_pais_que_no_tiene_dos_letras(pais):
    with pytest.raises(ValidationError):
        EntradaConsultarFestivos(anio=2026, pais=pais)
