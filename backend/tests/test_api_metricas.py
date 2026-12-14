"""SDD 016 (criterios 8 y 11, FR-55): las cifras son solo para el rol supervisor y solo agregados."""

from datetime import timedelta

import pytest

from ariadna.aplicacion import metricas

from ayudas_acceso import CORREOS, SOLICITUDES, Montaje
from ayudas_api import mensaje, nuevo_id

METRICAS = "/api/supervisor/metricas"
CAMPOS = {
    "desde", "terminadas", "transferidas", "motivos", "aprobacion", "preguntas", "escalamientos",
    "tiempoHastaRegistro",
}


@pytest.fixture
def montaje(tmp_path):
    m = Montaje(tmp_path)
    yield m
    m.cerrar()


def test_sin_sesion_no_hay_cifras(montaje):
    respuesta = montaje.cliente().get(METRICAS)
    assert (respuesta.status_code, respuesta.json()) == (401, {"error": "sin_sesion"})


@pytest.mark.parametrize("rol", ["usuario", "ti"])
def test_usuario_y_ti_no_ven_las_cifras(montaje, monkeypatch, rol):
    leidas = []
    monkeypatch.setattr(metricas, "resumen", lambda *a, **k: leidas.append(1))
    respuesta = montaje.cliente(rol).get(METRICAS)
    assert (respuesta.status_code, respuesta.json()) == (403, {"error": "sin_acceso"})
    assert leidas == []


@pytest.mark.parametrize("ruta", ["/api/supervisor%2Fmetricas", "/api/%73upervisor/metricas", METRICAS + "/"])
@pytest.mark.parametrize("rol", ["usuario", "ti"])
def test_las_variantes_de_la_ruta_tambien_piden_el_rol(montaje, ruta, rol):
    assert montaje.cliente(rol).get(ruta).status_code == 403


def test_una_sesion_vencida_no_ve_las_cifras(montaje):
    supervisor = montaje.cliente("supervisor")
    montaje.reloj.avanzar(timedelta(hours=13))
    assert supervisor.get(METRICAS).status_code == 401


def test_el_supervisor_de_otra_empresa_no_ve_las_cifras(tmp_path):
    otro = Montaje(tmp_path, empresa_id="BETA")
    try:
        assert otro.cliente("supervisor").get(METRICAS).status_code == 403
    finally:
        otro.cerrar()


def test_supervisor_no_recibe_solicitudes_textos_ni_identificadores(montaje):
    hilo = nuevo_id()
    assert mensaje(montaje.cliente("usuario"), hilo).status_code == 200
    ti = montaje.cliente("ti")
    solicitud = ti.get(SOLICITUDES).json()[0]["id"]
    assert ti.post(f"{SOLICITUDES}/{solicitud}/aprobar").status_code == 200

    respuesta = montaje.cliente("supervisor").get(METRICAS)

    assert respuesta.status_code == 200 and set(respuesta.json()) == CAMPOS
    assert respuesta.json()["terminadas"] == 1
    assert respuesta.json()["aprobacion"]["resultados"][0] == {
        "resultado": "registradas", "casos": 1, "porcentaje": None,
    }
    folio = montaje.banco.tickets()[0][0]
    for dato in (hilo, solicitud, folio, "VPN", CORREOS["usuario"], CORREOS["ti"]):
        assert dato not in respuesta.text
