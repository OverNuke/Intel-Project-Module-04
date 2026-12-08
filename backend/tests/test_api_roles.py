"""Quien puede que (spec 007 §3, §6, §7): roles, origen de la peticion, aprobacion con sesion y empresa (A5, A10 a A12)."""

import pytest

from ariadna.aplicacion import mesa

from ayudas_acceso import CORREOS, SOLICITUDES, Montaje, entrar
from ayudas_api import FUEGO, mensaje, nuevo_id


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


def _una_pendiente(m):
    """Ana levanta una solicitud; TI la ve. Devuelve (id_hilo, id_solicitud)."""
    hilo = nuevo_id()
    assert mensaje(m.cliente("usuario"), hilo).status_code == 200
    return hilo, m.cliente("ti").get(SOLICITUDES).json()[0]["id"]


def _accion(cliente, id_solicitud, accion):
    if accion == "listar":
        return cliente.get(SOLICITUDES)
    if accion == "detalle":
        return cliente.get(f"{SOLICITUDES}/{id_solicitud}")
    if accion == "resultado":
        return cliente.get(f"{SOLICITUDES}/{id_solicitud}/resultado")
    return cliente.post(f"{SOLICITUDES}/{id_solicitud}/{accion}")


ACCIONES = ["listar", "detalle", "resultado", "aprobar", "rechazar"]


# --- A5


@pytest.mark.parametrize("rol", ["usuario", "supervisor"])
@pytest.mark.parametrize("accion", ACCIONES)
def test_usuario_y_supervisor_no_entran_a_la_mesa(montar, monkeypatch, rol, accion):
    m = montar()
    hilo, solicitud = _una_pendiente(m)
    leidos = []
    monkeypatch.setattr(mesa, "leer_borrador", lambda *a, **k: leidos.append(1))
    monkeypatch.setattr(mesa, "listar_solicitudes", lambda *a, **k: leidos.append(1))
    respuesta = _accion(m.cliente(rol), solicitud, accion)
    assert (respuesta.status_code, respuesta.json()) == (403, {"error": "sin_acceso"})
    assert leidos == [] and m.banco.tickets() == []
    assert m.banco.db.leer_aprobacion("ALFA", hilo)["estado"] == "pendiente"


def test_ti_si_entra_a_la_mesa(montar):
    m = montar()
    _, solicitud = _una_pendiente(m)
    ti = m.cliente("ti")
    assert [_accion(ti, solicitud, a).status_code for a in ("listar", "detalle")] == [200, 200]
    assert _accion(ti, solicitud, "aprobar").json()["tipo"] == "aprobada"


def test_el_rol_sale_de_la_sesion_no_de_lo_que_manda_el_cliente(montar):
    m = montar()
    _, solicitud = _una_pendiente(m)
    ana = m.cliente("usuario")
    falsos = {"x-rol": "ti", "x-forwarded-user": CORREOS["ti"], "authorization": "Basic dGk6dGk="}
    respuesta = ana.post(f"{SOLICITUDES}/{solicitud}/aprobar", headers=falsos, json={"rol": "ti", "aprobador_rol": "ti"})
    assert respuesta.status_code == 403 and m.banco.tickets() == []


# --- A10


@pytest.mark.parametrize(
    "extra",
    [{"sec-fetch-site": "cross-site"}, {"sec-fetch-site": "same-site"}, {"origin": "http://otro.example"}, {"origin": "null"}],
)
def test_lo_que_cambia_algo_desde_otro_sitio_se_niega_aunque_la_cookie_sea_buena(montar, extra):
    m = montar()
    _, solicitud = _una_pendiente(m)
    llamadas = m.banco.total_llamadas()
    ti = m.cliente("ti")
    intentos = [
        ti.post(f"{SOLICITUDES}/{solicitud}/aprobar", headers=extra),
        ti.post(f"{SOLICITUDES}/{solicitud}/rechazar", headers=extra),
        ti.post(f"/api/hilos/{nuevo_id()}/mensajes", headers=extra, json={"id_mensaje": nuevo_id(), "texto": "hola"}),
        ti.post("/api/sesion/renovar", headers=extra),
        ti.delete("/api/sesion", headers=extra),
        ti.post("/api/sesion", headers=extra, json={"correo": CORREOS["ti"], "clave": "x"}),
    ]
    for respuesta in intentos:
        assert (respuesta.status_code, respuesta.json()) == (403, {"error": "origen_no_permitido"})
    assert m.banco.tickets() == [] and m.banco.total_llamadas() == llamadas
    assert ti.get("/api/sesion").status_code == 200  # el DELETE de otro sitio no cerro la sesion


@pytest.mark.parametrize(
    "extra",
    [{"sec-fetch-site": "same-origin", "origin": "http://localhost:5173"}, {"origin": "http://testserver"}, {}],
)
def test_desde_el_mismo_sitio_todo_funciona(montar, extra):
    m = montar()
    _, solicitud = _una_pendiente(m)
    ti = m.cliente("ti")
    assert ti.post(f"{SOLICITUDES}/{solicitud}/aprobar", headers=extra).json()["tipo"] == "aprobada"
    assert ti.post("/api/sesion/renovar", headers=extra).status_code == 200


# --- A11


def _cuenta_aprobadora(m, id_hilo):
    return m.banco.consulta(
        "SELECT aprobador_rol, aprobador_cuenta_id FROM aprobaciones WHERE empresa_id = 'ALFA' AND id_hilo = ?", id_hilo
    )[0]


def test_ti_aprueba_un_ticket_un_folio_y_se_guarda_el_rol_y_la_cuenta_pero_no_el_correo(montar):
    m = montar()
    hilo, solicitud = _una_pendiente(m)
    ti = m.cliente("ti")
    assert ti.post(f"{SOLICITUDES}/{solicitud}/aprobar").json() == {"tipo": "aprobada", "folio": "ALFA-TI-2026-000001"}
    assert tuple(_cuenta_aprobadora(m, hilo)) == ("agente_mesa_ti", m.cuenta_id("ti"))
    assert len(m.banco.tickets()) == 1
    todo = str(m.banco.consulta("SELECT * FROM tickets")) + str(m.banco.consulta("SELECT * FROM aprobaciones"))
    for dato in (CORREOS["ti"], "Luis Herrera", CORREOS["usuario"], "Ana Ruiz"):
        assert dato not in todo
    segunda = ti.post(f"{SOLICITUDES}/{solicitud}/aprobar").json()
    assert (segunda["tipo"], segunda["decision"]) == ("ya_decidida", "aprobada")
    assert tuple(_cuenta_aprobadora(m, hilo)) == ("agente_mesa_ti", m.cuenta_id("ti"))  # la segunda no reescribe


def test_rechazar_tambien_guarda_la_cuenta_y_no_crea_ticket(montar):
    m = montar()
    hilo, solicitud = _una_pendiente(m)
    assert m.cliente("ti").post(f"{SOLICITUDES}/{solicitud}/rechazar").json() == {"tipo": "rechazada"}
    assert tuple(_cuenta_aprobadora(m, hilo)) == ("agente_mesa_ti", m.cuenta_id("ti"))
    assert m.banco.tickets() == []


def test_si_la_decision_llega_tarde_no_se_atribuye_a_nadie(montar):
    from datetime import timedelta

    m = montar()
    hilo = nuevo_id()
    assert mensaje(m.cliente("usuario"), hilo).status_code == 200
    ti = m.cliente("ti")  # se abre ANTES de vencer el plazo: al abrir un cliente la app expira lo vencido
    solicitud = ti.get(SOLICITUDES).json()[0]["id"]
    m.banco.reloj.avanzar(timedelta(hours=24))  # el reloj del dominio; la sesion tiene el suyo
    assert m.banco.db.leer_aprobacion("ALFA", hilo)["estado"] == "pendiente"  # nadie la ha expirado todavia
    assert ti.post(f"{SOLICITUDES}/{solicitud}/aprobar").json() == {"tipo": "llego_tarde"}
    assert m.banco.db.leer_aprobacion("ALFA", hilo)["estado"] == "expirada"
    assert _cuenta_aprobadora(m, hilo)[1] is None and m.banco.tickets() == []


def test_el_cuerpo_no_decide_el_rol_del_aprobador(montar):
    m = montar()
    hilo, solicitud = _una_pendiente(m)
    m.cliente("ti").post(f"{SOLICITUDES}/{solicitud}/rechazar", json={"aprobador_rol": "director"})
    assert _cuenta_aprobadora(m, hilo)[0] == "agente_mesa_ti"


# --- A12


def test_una_cuenta_de_otra_empresa_no_toca_el_grafo_ni_las_tablas(montar):
    m = montar()
    m.acceso.crear_cuenta("BETA", "otra.persona@beta.example", "Otra Persona", "ti", "clave-sintetica-beta-1")
    cliente = m.cliente()
    assert cliente.post("/api/sesion", json={"correo": "otra.persona@beta.example", "clave": "clave-sintetica-beta-1"}).status_code == 200
    llamadas = m.banco.total_llamadas()
    hilo = nuevo_id()
    respuestas = [
        mensaje(cliente, hilo, FUEGO), cliente.get(f"/api/hilos/{hilo}"), cliente.get("/api/hilos"),
        cliente.get(SOLICITUDES), cliente.post(f"{SOLICITUDES}/{nuevo_id()}/aprobar"),
    ]
    for respuesta in respuestas:
        assert (respuesta.status_code, respuesta.json()) == (403, {"error": "sin_acceso"})
    assert m.banco.total_llamadas() == llamadas
    assert m.banco.consulta("SELECT COUNT(*) FROM mensajes_recibidos")[0][0] == 0
    assert m.acceso.db.conexion.execute("SELECT COUNT(*) FROM hilos").fetchone()[0] == 0
    assert cliente.get("/api/sesion").json()["correo"] == "otra.persona@beta.example"  # entrar y salir si puede


def test_las_cuentas_sembradas_siguen_a_la_empresa_del_servidor(montar):
    m = montar(empresa_id="ALFA")
    assert entrar(m.cliente(), "usuario").status_code == 200
    assert mensaje(m.cliente("usuario"), nuevo_id()).status_code == 200
