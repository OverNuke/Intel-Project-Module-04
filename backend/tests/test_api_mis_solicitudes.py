"""`GET /api/hilos`: la lista de mis solicitudes (spec 007 §5, A14)."""

from datetime import timedelta

import pytest

from ayudas_acceso import SOLICITUDES, Montaje
from ayudas_api import FUEGO, mensaje, nuevo_id

CLAVES_PERMITIDAS = {"id", "estado", "referencia", "folio", "resumen", "actualizadoEn"}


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


def test_sin_hilos_la_lista_esta_vacia(montar):
    assert montar().cliente("usuario").get("/api/hilos").json() == []


def test_cada_cuenta_ve_solo_los_suyos_el_mas_reciente_primero(montar):
    m = montar()
    ana, luis = m.cliente("usuario"), m.cliente("ti")
    primero, segundo, de_luis = nuevo_id(), nuevo_id(), nuevo_id()
    mensaje(ana, primero)
    m.banco.reloj.avanzar(timedelta(minutes=5))
    mensaje(luis, de_luis)
    m.banco.reloj.avanzar(timedelta(minutes=5))
    mensaje(ana, segundo)
    assert [h["id"] for h in ana.get("/api/hilos").json()] == [segundo, primero]
    assert [h["id"] for h in luis.get("/api/hilos").json()] == [de_luis]
    assert [h["id"] for h in m.cliente("supervisor").get("/api/hilos").json()] == []  # lo suyo, no lo de otros


def test_un_hilo_pendiente_trae_referencia_y_resumen_pero_no_folio(montar):
    m = montar()
    ana = m.cliente("usuario")
    hilo = nuevo_id()
    mensaje(ana, hilo)
    [item] = ana.get("/api/hilos").json()
    assert set(item) <= CLAVES_PERMITIDAS
    assert (item["id"], item["estado"], item["referencia"]) == (hilo, "en_revision", "PROV-0001")
    assert isinstance(item["resumen"], str) and item["resumen"]
    assert "folio" not in item  # BR-11: sin aprobacion no hay folio
    assert item["actualizadoEn"].startswith("2026-12-02")  # la hora del dominio, con zona


def test_solo_el_hilo_aprobado_trae_folio(montar):
    m = montar()
    ana, ti = m.cliente("usuario"), m.cliente("ti")
    uno, dos = nuevo_id(), nuevo_id()
    mensaje(ana, uno)
    m.banco.reloj.avanzar(timedelta(minutes=1))
    mensaje(ana, dos)
    ti.post(f"{SOLICITUDES}/{next(s for s in ti.get(SOLICITUDES).json() if s['referencia'] == 'PROV-0001')['id']}/aprobar")
    por_id = {h["id"]: h for h in ana.get("/api/hilos").json()}
    assert (por_id[uno]["estado"], por_id[uno]["folio"]) == ("aprobada", "ALFA-TI-2026-000001")
    assert "folio" not in por_id[dos] and por_id[dos]["estado"] == "en_revision"


def test_un_hilo_sin_borrador_trae_resumen_nulo(montar):
    m = montar()
    ana = m.cliente("usuario")
    mensaje(ana, nuevo_id(), FUEGO)
    [item] = ana.get("/api/hilos").json()
    assert item["estado"] == "emergencia" and item["resumen"] is None and "folio" not in item


def test_nunca_trae_el_texto_de_los_mensajes_ni_el_contacto_ni_datos_de_otra_cuenta(montar):
    m = montar(contacto="contacto-secreto@alfa.example")
    ana, luis = m.cliente("usuario"), m.cliente("ti")
    mensaje(ana, nuevo_id(), "No conecta la VPN desde casa zzmarcadorzz, soy Ana Ruiz y mi correo es ana.ruiz@alfa.example")
    mensaje(luis, nuevo_id())
    cuerpo = ana.get("/api/hilos").text
    for dato in ("zzmarcadorzz", "contacto-secreto", "ana.ruiz@alfa.example", "Ana Ruiz", "luis.herrera", "Luis Herrera"):
        assert dato not in cuerpo


def test_una_solicitud_vencida_se_muestra_con_el_aviso_de_las_24_horas(montar):
    m = montar()
    ana = m.cliente("usuario")
    mensaje(ana, nuevo_id())
    m.banco.reloj.avanzar(timedelta(hours=24))
    assert [h["estado"] for h in ana.get("/api/hilos").json()] == ["sin_respuesta_24h"]


def test_la_lista_tiene_un_tope_de_50(montar):
    m = montar()
    ana = m.cliente("usuario")
    cuenta = m.cuenta_id("usuario")
    ids = []
    for _ in range(55):
        ids.append(nuevo_id())
        m.acceso.reclamar_hilo("ALFA", ids[-1], cuenta, m.banco.reloj.ahora())
        m.banco.reloj.avanzar(timedelta(seconds=1))
    lista = ana.get("/api/hilos").json()
    assert [h["id"] for h in lista] == ids[:4:-1]  # los 50 mas recientes, el ultimo primero


def test_los_hilos_ajenos_de_otra_empresa_no_aparecen(montar):
    m = montar()
    m.acceso.reclamar_hilo("BETA", nuevo_id(), m.cuenta_id("usuario"), m.banco.reloj.ahora())
    assert m.cliente("usuario").get("/api/hilos").json() == []
