"""La API HTTP (spec 006 §1 a §3): rutas, errores, idempotencia, quien aprueba y que no se filtra nada."""

import json
import logging
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from ariadna.api.acceso import leer_credenciales
from ariadna.composicion import ConfiguracionDeEntorno

from ayudas import armar_contexto, guion_vpn
from ayudas_api import CLAVE, FUEGO, SOLICITUDES, USUARIO, app_de, basic, mensaje, nuevo_id

MARCADOR = "zzmarcadorzz"


class Segundos:
    def __init__(self):
        self.ahora = 1000.0

    def __call__(self):
        return self.ahora


@pytest.fixture
def abrir(tmp_path):
    abiertos = []

    def crear(guiones=None, **opciones):
        carpeta = tmp_path / str(len(abiertos))
        carpeta.mkdir()
        veces = guiones if guiones is not None else {n: s * 4 for n, s in guion_vpn().items()}
        banco = armar_contexto(carpeta, guiones=veces)
        cliente = TestClient(app_de(banco, **opciones))
        cliente.__enter__()
        abiertos.append((banco, cliente))
        return banco, cliente

    yield crear
    for banco, cliente in abiertos:
        cliente.__exit__(None, None, None)
        banco.cerrar()


def _una_pendiente(cliente):
    hilo = nuevo_id()
    assert mensaje(cliente, hilo).status_code == 200
    return hilo, cliente.get(SOLICITUDES, headers=basic()).json()[0]


# --- Chat


def test_un_mensaje_completo_queda_en_revision_con_referencia_y_sin_folio(abrir):
    _, cliente = abrir()
    hilo = nuevo_id()
    respuesta = mensaje(cliente, hilo)
    assert respuesta.status_code == 200
    assert respuesta.headers["cache-control"] == "no-store"
    cuerpo = respuesta.json()
    assert (cuerpo["id"], cuerpo["estado"]) == (hilo, "en_revision")
    assert cuerpo["datos"]["referencia"] == "PROV-0001" and "folio" not in cuerpo["datos"]
    assert [m["autor"] for m in cuerpo["mensajes"]] == ["usuario", "ariadna"]
    assert cliente.get(f"/api/hilos/{hilo}").json() == cuerpo


def test_el_mismo_id_mensaje_no_se_procesa_dos_veces(abrir):
    banco, cliente = abrir()
    hilo, id_mensaje = nuevo_id(), nuevo_id()
    primera = mensaje(cliente, hilo, id_mensaje=id_mensaje).json()
    llamadas = banco.total_llamadas()
    assert mensaje(cliente, hilo, id_mensaje=id_mensaje.upper()).json() == primera
    assert banco.total_llamadas() == llamadas


def test_un_id_mensaje_de_otro_hilo_es_un_conflicto(abrir):
    _, cliente = abrir()
    id_mensaje = nuevo_id()
    mensaje(cliente, nuevo_id(), id_mensaje=id_mensaje)
    respuesta = mensaje(cliente, nuevo_id(), id_mensaje=id_mensaje)
    assert (respuesta.status_code, respuesta.json()) == (409, {"error": "id_mensaje_en_otro_hilo"})


def test_un_hilo_nunca_usado_se_lee_vacio(abrir):
    _, cliente = abrir()
    cuerpo = cliente.get(f"/api/hilos/{nuevo_id()}").json()
    assert (cuerpo["estado"], cuerpo["mensajes"]) == ("seguimiento", [])


@pytest.mark.parametrize("malo", ["nuevo", "en-revision", "12345678-1234-1234-1234-1234567890ag", "a:riesgo"])
def test_un_id_que_no_es_uuid_es_404(abrir, malo):
    _, cliente = abrir()
    for respuesta in (
        cliente.get(f"/api/hilos/{malo}"),
        mensaje(cliente, malo),
        cliente.get(f"{SOLICITUDES}/{malo}", headers=basic()),
        cliente.post(f"{SOLICITUDES}/{malo}/aprobar", headers=basic()),
    ):
        assert (respuesta.status_code, respuesta.json()) == (404, {"error": "no_existe"})


@pytest.mark.parametrize(
    "cuerpo",
    [
        {"id_mensaje": "UUID", "texto": ""},
        {"id_mensaje": "UUID", "texto": "   \n "},
        {"id_mensaje": "UUID", "texto": MARCADOR + "x" * 4000},
        {"id_mensaje": "UUID", "texto": 7},
        {"id_mensaje": "no-es-uuid", "texto": MARCADOR},
        {"id_mensaje": "UUID", "texto": MARCADOR, "aprobador_rol": "jefe"},
        {"texto": MARCADOR},
        [MARCADOR],
    ],
)
def test_entradas_invalidas_son_422_y_no_repiten_lo_enviado(abrir, cuerpo):
    banco, cliente = abrir()
    if isinstance(cuerpo, dict) and cuerpo.get("id_mensaje") == "UUID":
        cuerpo = {**cuerpo, "id_mensaje": nuevo_id()}
    respuesta = cliente.post(f"/api/hilos/{nuevo_id()}/mensajes", json=cuerpo)
    assert (respuesta.status_code, respuesta.json()) == (422, {"error": "entrada_invalida"})
    assert banco.total_llamadas() == 0


@pytest.mark.parametrize(
    "crudo",
    [b"{no es json " + MARCADOR.encode(), b'{"id_mensaje": "6f1c2a9e-3b7d-4c55-9a10-2f0c7e5b8d41", "texto": "a\\ud800b"}'],
)
def test_un_cuerpo_roto_no_es_un_500(abrir, crudo):
    _, cliente = abrir()
    respuesta = cliente.post(
        f"/api/hilos/{nuevo_id()}/mensajes", content=crudo, headers={"content-type": "application/json"}
    )
    assert (respuesta.status_code, respuesta.json()) == (422, {"error": "entrada_invalida"})


def test_4000_caracteres_si_se_aceptan(abrir):
    _, cliente = abrir()
    assert mensaje(cliente, nuevo_id(), "VPN " * 1000).status_code == 200


def test_un_hilo_a_medias_responde_409(abrir):
    from ariadna.agentes.contratos import ServicioNoDisponible

    _, cliente = abrir(guiones={"enrutador": [ServicioNoDisponible(401)]})
    hilo = nuevo_id()
    assert mensaje(cliente, hilo).json()["estado"] == "hilo_cerrado"
    respuesta = mensaje(cliente, hilo, "¿sigues ahí?")
    assert (respuesta.status_code, respuesta.json()) == (409, {"error": "hilo_interrumpido"})


def test_una_falla_interna_no_filtra_el_texto_ni_en_el_cuerpo_ni_en_el_registro(abrir, caplog, capsys):
    anotadas: list[str] = []
    _, cliente = abrir(guiones={"enrutador": [ValueError(f"fallo con {MARCADOR}")]}, anotar=anotadas.append)
    with caplog.at_level(logging.DEBUG):
        respuesta = mensaje(cliente, nuevo_id(), f"No conecta {MARCADOR}")
    assert (respuesta.status_code, respuesta.json()) == (500, {"error": "interno"})
    salida = capsys.readouterr()
    assert MARCADOR not in caplog.text + salida.out + salida.err + "".join(anotadas)
    assert anotadas == ["ariadna.api: error interno (ValueError)"]


def test_no_existen_registrar_detener_ni_adjuntar(abrir):
    _, cliente = abrir()
    hilo = nuevo_id()
    rutas = (
        f"/api/hilos/{hilo}/registrar", f"/api/hilos/{hilo}/detener", f"/api/hilos/{hilo}/adjuntar",
        "/api/tickets", f"{SOLICITUDES}/{hilo}/registrar",
    )
    for ruta in rutas:
        assert cliente.post(ruta, headers=basic(), json={}).status_code in (404, 405)
    assert cliente.get("/api/inexistente").json() == {"error": "no_existe"}
    for apagada in ("/docs", "/redoc", "/openapi.json"):
        assert cliente.get(apagada).status_code == 404


def test_salud(abrir):
    _, cliente = abrir()
    assert cliente.get("/api/salud").json() == {"estado": "ok", "agentes": "simulados"}


# --- La mesa


def test_aprobar_da_un_folio_una_vez_y_el_chat_lo_muestra(abrir):
    banco, cliente = abrir()
    hilo, solicitud = _una_pendiente(cliente)
    base = f"{SOLICITUDES}/{solicitud['id']}"
    assert cliente.get(base, headers=basic()).json()["referencia"] == "PROV-0001"
    assert cliente.get(f"{base}/resultado", headers=basic()).json() == {"error": "sin_decision"}

    assert cliente.post(f"{base}/aprobar", headers=basic()).json() == {"tipo": "aprobada", "folio": "ALFA-TI-2026-000001"}
    repetida = cliente.post(f"{base}/aprobar", headers=basic()).json()
    assert (repetida["tipo"], repetida["decision"]) == ("ya_decidida", "aprobada")
    assert cliente.get(f"{base}/resultado", headers=basic()).json()["tipo"] == "aprobada"
    assert cliente.get(base, headers=basic()).status_code == 404
    assert cliente.get(SOLICITUDES, headers=basic()).json() == []
    chat = cliente.get(f"/api/hilos/{hilo}").json()
    assert (chat["estado"], chat["datos"]["folio"]) == ("aprobada", "ALFA-TI-2026-000001")
    assert len(banco.tickets()) == 1


def test_rechazar_no_crea_ticket_y_el_rol_lo_pone_el_codigo(abrir):
    banco, cliente = abrir()
    hilo, solicitud = _una_pendiente(cliente)
    respuesta = cliente.post(
        f"{SOLICITUDES}/{solicitud['id']}/rechazar", headers=basic(), json={"aprobador_rol": "director"}
    )
    assert respuesta.json() == {"tipo": "rechazada"}
    assert banco.db.leer_aprobacion("ALFA", hilo)["aprobador_rol"] == "agente_mesa_ti"
    assert banco.tickets() == []
    assert cliente.get(f"/api/hilos/{hilo}").json()["estado"] == "rechazada"


def test_listar_expira_lo_vencido(abrir):
    banco, cliente = abrir()
    hilo, solicitud = _una_pendiente(cliente)
    banco.reloj.avanzar(timedelta(hours=24))
    assert cliente.get(SOLICITUDES, headers=basic()).json() == []
    assert banco.db.leer_aprobacion("ALFA", hilo)["estado"] == "expirada"
    assert cliente.post(f"{SOLICITUDES}/{solicitud['id']}/aprobar", headers=basic()).json() == {"tipo": "llego_tarde"}


def test_leer_un_hilo_vencido_deja_el_aviso_de_las_24_horas(abrir):
    banco, cliente = abrir()
    hilo, _ = _una_pendiente(cliente)
    banco.reloj.avanzar(timedelta(hours=24))
    chat = cliente.get(f"/api/hilos/{hilo}").json()
    assert chat["estado"] == "sin_respuesta_24h"
    assert chat["mensajes"][-1]["id"] == f"{hilo}:decision"


def test_al_arrancar_se_expira_lo_vencido(abrir, tmp_path):
    banco, cliente = abrir()
    hilo, _ = _una_pendiente(cliente)
    banco.reloj.avanzar(timedelta(hours=24))
    with TestClient(app_de(banco)):
        assert banco.db.leer_aprobacion("ALFA", hilo)["estado"] == "expirada"


def test_la_api_nunca_devuelve_el_contacto_ni_datos_sin_enmascarar(abrir):
    _, cliente = abrir(contacto="contacto-secreto@alfa.example")
    hilo = nuevo_id()
    texto = "Soy Ana López, correo ana.lopez@alfa.example, ext. 4521. No conecta la VPN."
    cuerpos = [mensaje(cliente, hilo, texto).text, cliente.get(f"/api/hilos/{hilo}").text]
    lista = cliente.get(SOLICITUDES, headers=basic())
    cuerpos.append(lista.text)
    base = f"{SOLICITUDES}/{lista.json()[0]['id']}"
    cuerpos += [cliente.get(base, headers=basic()).text, cliente.post(f"{base}/aprobar", headers=basic()).text]
    cuerpos.append(cliente.get(f"/api/hilos/{hilo}").text)
    for dato in ("Ana López", "ana.lopez@alfa.example", "4521", "contacto-secreto"):
        assert all(dato not in cuerpo for cuerpo in cuerpos), dato


def test_la_emergencia_llega_con_su_aviso(abrir):
    _, cliente = abrir()
    cuerpo = mensaje(cliente, nuevo_id(), FUEGO).json()
    assert (cuerpo["estado"], cuerpo["avisoFijo"]) == ("emergencia", "emergencia")


# --- Quien aprueba


@pytest.mark.parametrize(
    "cabeceras",
    [{}, basic(clave="otra-clave-cualquiera"), basic(usuario="otro"), {"Authorization": "Basic no-es-base64!"},
     {"Authorization": "Bearer algo"}],
)
def test_sin_credenciales_buenas_la_mesa_responde_401(abrir, cabeceras):
    banco, cliente = abrir()
    hilo, solicitud = _una_pendiente(cliente)
    base = f"{SOLICITUDES}/{solicitud['id']}"
    for respuesta in (
        cliente.get(SOLICITUDES, headers=cabeceras),
        cliente.get(base, headers=cabeceras),
        cliente.post(f"{base}/aprobar", headers=cabeceras),
    ):
        assert (respuesta.status_code, respuesta.json()) == (401, {"error": "no_autorizado"})
        assert respuesta.headers["www-authenticate"].startswith('Basic realm="Mesa de TI"')
        cliente.app.state.portero.olvidar()  # aqui se prueba el 401, no el limite
    assert banco.db.leer_aprobacion("ALFA", hilo)["estado"] == "pendiente" and banco.tickets() == []


def test_cinco_fallos_bloquean_la_ip_durante_un_minuto(abrir):
    segundos = Segundos()
    _, cliente = abrir(reloj_de_intentos=segundos)
    for _ in range(5):
        assert cliente.get(SOLICITUDES, headers=basic(clave="mala-mala-mala")).status_code == 401
    bloqueada = cliente.get(SOLICITUDES, headers=basic())  # tambien la buena: si no, el limite no sirve
    assert (bloqueada.status_code, bloqueada.json()) == (429, {"error": "demasiados_intentos"})
    assert bloqueada.headers["retry-after"] == "60"
    segundos.ahora += 61
    assert cliente.get(SOLICITUDES, headers=basic()).status_code == 200


def test_pedir_sin_credenciales_no_cuenta_como_intento(abrir):
    _, cliente = abrir()
    for _ in range(20):
        assert cliente.get(SOLICITUDES).status_code == 401
    assert cliente.get(SOLICITUDES, headers=basic()).status_code == 200


@pytest.mark.parametrize(
    "extra",
    [{"sec-fetch-site": "cross-site"}, {"sec-fetch-site": "same-site"}, {"origin": "http://otro.example"},
     {"origin": "null"}],
)
def test_aprobar_desde_otro_sitio_se_niega_aunque_las_credenciales_sean_buenas(abrir, extra):
    banco, cliente = abrir()
    _, solicitud = _una_pendiente(cliente)
    for accion in ("aprobar", "rechazar"):
        respuesta = cliente.post(f"{SOLICITUDES}/{solicitud['id']}/{accion}", headers={**basic(), **extra})
        assert (respuesta.status_code, respuesta.json()) == (403, {"error": "origen_no_permitido"})
    assert banco.tickets() == []


@pytest.mark.parametrize(
    "extra",
    [{"sec-fetch-site": "same-origin", "origin": "http://localhost:5173"}, {"origin": "http://testserver"}, {}],
)
def test_desde_el_mismo_sitio_si_se_aprueba(abrir, extra):
    _, cliente = abrir()
    _, solicitud = _una_pendiente(cliente)
    respuesta = cliente.post(f"{SOLICITUDES}/{solicitud['id']}/aprobar", headers={**basic(), **extra})
    assert respuesta.json()["tipo"] == "aprobada"


@pytest.mark.parametrize(
    ("entorno", "variable"),
    [
        ({"MESA_APROBADOR_CLAVE": CLAVE}, "MESA_APROBADOR_USUARIO"),
        ({"MESA_APROBADOR_USUARIO": USUARIO}, "MESA_APROBADOR_CLAVE"),
        ({"MESA_APROBADOR_USUARIO": USUARIO, "MESA_APROBADOR_CLAVE": "corta-12345"}, "MESA_APROBADOR_CLAVE"),
        ({"MESA_APROBADOR_USUARIO": "a:b", "MESA_APROBADOR_CLAVE": CLAVE}, "MESA_APROBADOR_USUARIO"),
    ],
)
def test_sin_las_variables_de_la_mesa_no_hay_credenciales_y_no_se_citan_valores(entorno, variable):
    with pytest.raises(ConfiguracionDeEntorno) as problema:
        leer_credenciales(entorno)
    assert variable in str(problema.value)
    for valor in entorno.values():
        assert valor not in str(problema.value)


def test_las_credenciales_no_se_muestran_al_imprimirlas():
    credenciales = leer_credenciales({"MESA_APROBADOR_USUARIO": USUARIO, "MESA_APROBADOR_CLAVE": CLAVE})
    assert CLAVE not in repr(credenciales) and CLAVE not in str(credenciales)
    assert json.dumps(str(credenciales))
