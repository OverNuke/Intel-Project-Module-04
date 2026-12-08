"""Lo que ve el solicitante cuando TI cierra su ticket (spec 008: C8 y C12)."""

from datetime import timedelta

import pytest

from ayudas_acceso import SOLICITUDES, Montaje
from ayudas_api import FUEGO, mensaje, nuevo_id

SOLUCION = "Se reinició el servicio de VPN."


@pytest.fixture
def montar(tmp_path):
    montajes = []

    def crear(**opciones):
        carpeta = tmp_path / str(len(montajes))
        carpeta.mkdir()
        montajes.append(Montaje(carpeta, **opciones))
        return montajes[-1]

    yield crear
    for montaje in montajes:
        montaje.cerrar()


def _aprobada(m):
    hilo = nuevo_id()
    ana, ti = m.cliente("usuario"), m.cliente("ti")
    mensaje(ana, hilo)
    solicitud = ti.get(SOLICITUDES).json()[0]["id"]
    folio = ti.post(f"{SOLICITUDES}/{solicitud}/aprobar").json()["folio"]
    return hilo, folio, ana, ti


def _cerrar(ti, folio):
    assert ti.post(f"/api/mesa/tickets/{folio}/cerrar", json={"solucion": SOLUCION}).status_code == 200


def test_c8_antes_del_cierre_no_hay_campos_de_cierre(montar):
    _, _, ana, _ = _aprobada(montar())
    [item] = ana.get("/api/hilos").json()
    assert "cerradoEn" not in item and "solucion" not in item


def test_c8_el_dueno_ve_cuando_se_cerro_y_la_solucion(montar):
    m = montar()
    hilo, folio, ana, ti = _aprobada(m)
    m.banco.reloj.avanzar(timedelta(hours=3))
    _cerrar(ti, folio)
    [item] = ana.get("/api/hilos").json()
    assert (item["id"], item["folio"], item["estado"]) == (hilo, folio, "aprobada")  # los 17 estados no cambian
    assert (item["cerradoEn"], item["solucion"]) == (m.banco.reloj.ahora().isoformat(), [SOLUCION])


def test_c8_otra_cuenta_no_ve_nada_de_ese_ticket(montar):
    m = montar()
    _, folio, _, ti = _aprobada(m)
    _cerrar(ti, folio)
    supervisor = m.cliente("supervisor").get("/api/hilos")
    assert supervisor.json() == [] and "reinició" not in supervisor.text
    assert ti.get("/api/hilos").json() == []  # quien cerro tampoco lo ve como suyo


def test_el_chat_del_hilo_no_cambia_al_cerrar_el_ticket(montar):
    m = montar()
    hilo, folio, ana, ti = _aprobada(m)
    antes = ana.get(f"/api/hilos/{hilo}").json()
    _cerrar(ti, folio)
    assert ana.get(f"/api/hilos/{hilo}").json() == antes


def test_c12_una_emergencia_en_el_hilo_de_un_ticket_cerrado_se_atiende_igual(montar):
    m = montar()
    hilo, folio, ana, ti = _aprobada(m)
    _cerrar(ti, folio)
    respuesta = mensaje(ana, hilo, FUEGO)
    assert respuesta.status_code == 200
    assert respuesta.json()["avisoFijo"] == "emergencia"  # BR-13: cada mensaje se evalua
    assert ti.get(f"/api/mesa/tickets/{folio}").json()["estado"] == "cerrado"
    assert m.banco.consulta("SELECT COUNT(*) FROM tickets") == [(1,)]
