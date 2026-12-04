"""Esquema de entrada de `avisar_por_correo` (spec 004 C12; M8b, M8c; SRS P-1).

En el codigo `avisar_por_correo` es el puerto `Notificador` y `armar_correo`. El modelo no la llama.
El destinatario sale solo de la configuracion y la empresa la inyecta el codigo.
"""

import pytest
from pydantic import ValidationError

from ariadna.dominio.recorte import MARCA
from ariadna.grafo.avisos import armar_correo
from ariadna.grafo.herramientas import EntradaAvisarPorCorreo
from ariadna.grafo.puertos import Correo
from ariadna.infraestructura.semillas import cargar_configuracion

TIPOS = ("emergencia", "perdida", "laboral", "legal", "transferencia", "aprobacion")
BASE = {"tipo": "emergencia", "id_hilo": "h1", "asunto": "[Ariadna] Emergencia", "cuerpo": "Hay fuego"}


@pytest.fixture(scope="module")
def config():
    return cargar_configuracion("ALFA")


@pytest.mark.parametrize("tipo", TIPOS)
def test_c12_acepta_los_seis_tipos(tipo):
    assert EntradaAvisarPorCorreo(**{**BASE, "tipo": tipo}).tipo == tipo


@pytest.mark.parametrize(
    "tipo", ["raro", "", "EMERGENCIA", "ti@externo.example", None],
    ids=["raro", "vacio", "mayusculas", "una_direccion", "None"],
)
def test_c12_un_tipo_fuera_de_los_seis_falla(tipo):
    with pytest.raises(ValidationError):
        EntradaAvisarPorCorreo(**{**BASE, "tipo": tipo})


@pytest.mark.parametrize("campo", ["destinatario", "empresa_id", "extra_cualquiera"])
def test_c12_rechaza_el_destinatario_la_empresa_y_cualquier_extra(campo):
    with pytest.raises(ValidationError):
        EntradaAvisarPorCorreo(**BASE, **{campo: "x"})


@pytest.mark.parametrize(("campo", "maximo"), [("id_hilo", 128), ("asunto", 200), ("cuerpo", 8000)])
def test_c12_cada_limite_acepta_n_y_rechaza_n_mas_uno(campo, maximo):
    assert EntradaAvisarPorCorreo(**{**BASE, campo: "x" * maximo})
    with pytest.raises(ValidationError):
        EntradaAvisarPorCorreo(**{**BASE, campo: "x" * (maximo + 1)})


# --- armar_correo usa el esquema, sin cambiar lo que hace hoy


@pytest.mark.parametrize("tipo", TIPOS)
def test_c12_el_destinatario_de_cada_correo_esta_en_la_configuracion(config, tipo):
    permitidos = {config.contacto_ti, *config.contactos_por_tipo.values()}
    correo = armar_correo(config=config, tipo=tipo, id_hilo="h1", asunto="a", cuerpo="b")
    assert correo.destinatario in permitidos


def test_con_textos_bajo_el_limite_el_correo_es_el_de_siempre(config):
    correo = armar_correo(config=config, tipo="legal", id_hilo="h", asunto="a", cuerpo="b")
    assert correo == Correo("legal", "ALFA", "h", "juridico@alfa.example", "a", "b")


def test_un_tipo_desconocido_conserva_el_error_de_hoy(config):
    with pytest.raises(ValueError) as error:
        armar_correo(config=config, tipo="raro", id_hilo="h", asunto="a", cuerpo="b")
    assert str(error.value) == "tipo de aviso desconocido: 'raro'"
    assert type(error.value) is ValueError  # no un ValidationError: el tipo se comprueba primero


def test_el_asunto_y_el_cuerpo_enormes_se_recortan_con_marca_en_vez_de_fallar(config):
    correo = armar_correo(config=config, tipo="emergencia", id_hilo="h", asunto="a" * 500, cuerpo="b" * 50_000)
    assert len(correo.asunto) == 200 and correo.asunto.endswith(MARCA)
    assert len(correo.cuerpo) == 8000 and correo.cuerpo.endswith(MARCA)
    assert correo.destinatario == config.contacto_ti
