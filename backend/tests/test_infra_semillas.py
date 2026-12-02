"""Configuracion desde las semillas CSV (BR-16, FR-40), puertos (P-20) y reloj."""

import ast
import dataclasses
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from ariadna.dominio.riesgo import Criterio, TipoRiesgo, validar_criterios
from ariadna.grafo import puertos
from ariadna.infraestructura.reloj import RelojFijo, RelojSistema
from ariadna.infraestructura.semillas import cargar_configuracion

MEXICO = ZoneInfo("America/Mexico_City")
SRC = Path(__file__).resolve().parent.parent / "src" / "ariadna"


@pytest.fixture(scope="module")
def alfa():
    return cargar_configuracion("ALFA")


@pytest.fixture(scope="module")
def beta():
    return cargar_configuracion("BETA")


# --- Configuracion de ALFA


def test_identidad_y_mesa(alfa):
    assert alfa.empresa_id == "ALFA" and alfa.mesa == "TI"


def test_15_criterios_base_que_pasan_la_validacion(alfa):
    assert len(alfa.criterios) == 15
    assert all(isinstance(c, Criterio) for c in alfa.criterios)
    validar_criterios(alfa.criterios)  # no lanza


def test_matriz_calendario_catalogo_y_politica_son_de_la_empresa(alfa):
    assert len(alfa.matriz) == 9
    assert {f["empresa_id"] for f in alfa.matriz} == {"ALFA"}
    assert alfa.catalogo_ti and {(f["empresa_id"], f["mesa"]) for f in alfa.catalogo_ti} == {("ALFA", "TI")}
    assert alfa.politica and {f["empresa_id"] for f in alfa.politica} == {"ALFA"}
    assert alfa.calendario.zona == MEXICO


def test_contactos(alfa):
    assert alfa.contacto_ti == "ti@alfa.example"
    assert alfa.contactos_por_tipo == {
        TipoRiesgo.PERDIDA: "operaciones@alfa.example",
        TipoRiesgo.LABORAL: "rh@alfa.example",
        TipoRiesgo.LEGAL: "juridico@alfa.example",
    }
    assert TipoRiesgo.EMERGENCIA not in alfa.contactos_por_tipo  # va al contacto de TI


def test_numeros_de_emergencia_y_rol_del_aprobador(alfa):
    assert (alfa.numero_emergencias, alfa.numero_interno) == ("911", "ext. 100")
    assert alfa.aprobador_rol == "agente_mesa_ti"  # D-52: un rol, nunca una direccion


def test_areas_con_palabras_clave(alfa):
    codigos = {a.codigo for a in alfa.areas}
    assert {"TI", "RH", "FIN", "MTO"} <= codigos and len(alfa.areas) == 10
    ti = next(a for a in alfa.areas if a.codigo == "TI")
    assert "vpn" in ti.palabras_clave and all("|" not in p for p in ti.palabras_clave)


# --- BR-16: otra empresa, otros datos


def test_beta_no_mezcla_datos_con_alfa(beta):
    assert beta.empresa_id == "BETA"
    assert beta.contacto_ti.endswith("@beta.example")
    assert beta.numero_interno == "ext. 200"
    assert {f["empresa_id"] for f in beta.matriz} == {"BETA"}
    assert all("alfa" not in c for c in beta.contactos_por_tipo.values())
    umbral = next(c.umbral_mxn for c in beta.criterios if c.criterio_id == "ESC-P4")
    assert umbral == 250_000


def test_una_empresa_inexistente_lanza_error():
    with pytest.raises(ValueError, match="GAMMA"):
        cargar_configuracion("GAMMA")


def test_la_configuracion_es_inmutable(alfa):
    with pytest.raises(dataclasses.FrozenInstanceError):
        alfa.contacto_ti = "otro@alfa.example"  # type: ignore[misc]


# --- Puertos (P-20)


def test_los_puertos_de_la_seccion_5_existen():
    for nombre in ("Notificador", "Festivos", "Registro", "Reloj", "Correo", "Configuracion",
                   "ErrorDeEnvio", "ConjuntoAgentes", "Agentes", "ResultadoRegistro"):
        assert hasattr(puertos, nombre), nombre


def test_correo_trae_los_campos_acordados():
    campos = [f.name for f in dataclasses.fields(puertos.Correo)]
    assert campos == ["tipo", "empresa_id", "id_hilo", "destinatario", "asunto", "cuerpo"]


def test_grafo_no_importa_infraestructura():
    # La prueba formal y completa es D5; esta cubre lo que existe al cerrar el bloque B.
    for archivo in (SRC / "grafo").glob("*.py"):
        for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
            if isinstance(nodo, ast.ImportFrom) and nodo.module:
                assert "infraestructura" not in nodo.module, archivo.name
            if isinstance(nodo, ast.Import):
                assert not any("infraestructura" in a.name for a in nodo.names), archivo.name


# --- Reloj


def test_reloj_fijo_avanza_a_mano():
    inicio = datetime(2026, 12, 2, 10, 0, tzinfo=MEXICO)
    reloj = RelojFijo(inicio)
    assert reloj.ahora() == inicio and reloj.ahora() == inicio
    reloj.avanzar(timedelta(hours=25))
    assert reloj.ahora() == datetime(2026, 12, 3, 11, 0, tzinfo=MEXICO)
    assert reloj.ahora().tzinfo is not None


def test_reloj_fijo_exige_zona_horaria():
    with pytest.raises(ValueError, match="zona"):
        RelojFijo(datetime(2026, 12, 2, 10, 0))


def test_reloj_sistema_da_la_hora_en_la_zona_pedida():
    ahora = RelojSistema(MEXICO).ahora()
    assert ahora.tzinfo is not None and ahora.utcoffset() == ahora.astimezone(MEXICO).utcoffset()
