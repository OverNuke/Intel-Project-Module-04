"""Sondas de la spec 008: C3 (HTTP), C4 (rutas y metodos), C6 (bordes). Salieron de la verificacion independiente."""

import json
import threading

import pytest

from ayudas_acceso import SOLICITUDES, Montaje
from ayudas_api import mensaje, nuevo_id


@pytest.fixture
def banco(tmp_path):
    m = Montaje(tmp_path)
    ana, ti = m.cliente("usuario"), m.cliente("ti")
    mensaje(ana, nuevo_id())
    solicitud = ti.get(SOLICITUDES).json()[0]["id"]
    folio = ti.post(f"{SOLICITUDES}/{solicitud}/aprobar").json()["folio"]
    yield m, ti, folio
    m.cerrar()


def _filas(m):
    return m.banco.consulta("SELECT * FROM tickets")


@pytest.mark.parametrize("rol,codigo", [("usuario", 403), ("supervisor", 403), (None, 401)])
def test_c4_variantes_de_ruta(banco, rol, codigo):
    m, _, folio = banco
    cliente, antes = m.cliente(rol), _filas(m)
    for ruta in ("/api/mesa/tickets", "/api/mesa/tickets/", f"/api/mesa/tickets/{folio}/",
                 f"/api/mesa/tickets/{folio}/cerrar/"):
        assert cliente.get(ruta, follow_redirects=False).status_code == codigo
    assert cliente.post(f"/api/mesa/tickets/{folio}/cerrar", json={"solucion": "Listo ya"}).status_code == codigo
    assert _filas(m) == antes


@pytest.mark.parametrize("cuerpo", [
    b"{}", b'{"solucion":null}', b'{"solucion":5}', b'{"solucion":"12 34 ab"}', rb'{"solucion":"abc \ud800"}',
    json.dumps({"solucion": "\u200b" * 50}).encode(), json.dumps({"solucion": "a" * 1001}).encode(), b"{",
])
def test_c6_bordes(banco, cuerpo):
    m, ti, folio = banco
    antes = _filas(m)
    r = ti.post(f"/api/mesa/tickets/{folio}/cerrar", content=cuerpo, headers={"content-type": "application/json"})
    assert (r.status_code, r.json()) == (422, {"error": "entrada_invalida"})
    assert _filas(m) == antes


def test_c3_por_http(banco):
    m, _, folio = banco
    clientes = [m.cliente("ti") for _ in range(8)]
    barrera, codigos = threading.Barrier(8), []

    def cerrar(cliente):
        barrera.wait()
        codigos.append(cliente.post(f"/api/mesa/tickets/{folio}/cerrar", json={"solucion": "Listo ya"}).status_code)

    hilos = [threading.Thread(target=cerrar, args=(c,)) for c in clientes]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()
    assert sorted(codigos) == [200] + [409] * 7
