"""Inicio, lectura, renovacion y cierre de sesion por HTTP (spec 007 §2 y §3): A1, A2, A3, A4, A8, A9."""

from datetime import datetime, timedelta

import pytest

from ayudas_acceso import CORREOS, COOKIE, NOMBRES, Montaje, Segundos, entrar
from ayudas_api import nuevo_id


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


# --- A1: entrar


def test_entrar_da_la_cuenta_y_la_cookie_sin_hash_ni_id(montar):
    m = montar()
    cliente = m.cliente()
    respuesta = entrar(cliente, "usuario")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert set(cuerpo) == {"nombre", "correo", "rol", "expiraEn"}
    assert (cuerpo["nombre"], cuerpo["correo"], cuerpo["rol"]) == (NOMBRES["usuario"], CORREOS["usuario"], "usuario")
    assert datetime.fromisoformat(cuerpo["expiraEn"]).utcoffset() is not None  # con zona
    assert respuesta.headers["cache-control"] == "no-store"
    texto = respuesta.text
    assert "scrypt" not in texto and cliente.cookies[COOKIE] not in texto
    assert m.cuenta_id("usuario") not in texto


def test_la_cookie_es_httponly_samesite_strict_y_sin_vencimiento_propio(montar):
    cookie = entrar(montar().cliente(), "ti").headers["set-cookie"].lower()
    assert cookie.startswith(f"{COOKIE}=")
    assert "httponly" in cookie and "samesite=strict" in cookie and "path=/" in cookie
    assert "secure" not in cookie  # por HTTP (desarrollo local) no puede ir
    assert "max-age" not in cookie and "expires" not in cookie  # el vencimiento lo manda el servidor


def test_por_https_la_cookie_lleva_secure(montar):
    cliente = montar().cliente(base_url="https://testserver")
    assert "secure" in entrar(cliente, "ti").headers["set-cookie"].lower()


def test_leer_la_sesion_da_la_misma_cuenta_y_sin_cookie_es_401(montar):
    m = montar()
    cliente = m.cliente("supervisor")
    cuerpo = cliente.get("/api/sesion").json()
    assert (cuerpo["correo"], cuerpo["rol"], cuerpo["nombre"]) == (
        CORREOS["supervisor"], "supervisor", NOMBRES["supervisor"],
    )
    assert set(cuerpo) == {"nombre", "correo", "rol", "expiraEn"}
    sin = m.cliente().get("/api/sesion")
    assert (sin.status_code, sin.json()) == (401, {"error": "sin_sesion"})


@pytest.mark.parametrize("cuerpo", [{}, {"correo": "a@alfa.example"}, {"correo": 1, "clave": "x"}, {"correo": "a", "clave": "x" * 300},
                                    {**{"correo": "a@alfa.example", "clave": "x"}, "extra": 1}])
def test_un_cuerpo_invalido_es_422_y_no_repite_lo_enviado(montar, cuerpo):
    respuesta = montar().cliente().post("/api/sesion", json=cuerpo)
    assert (respuesta.status_code, respuesta.json()) == (422, {"error": "entrada_invalida"})


# --- A2: credenciales malas


def test_clave_mala_y_correo_inexistente_responden_exactamente_lo_mismo(montar):
    cliente = montar().cliente()
    mala = entrar(cliente, "usuario", clave="una-clave-equivocada")
    inexistente = cliente.post("/api/sesion", json={"correo": "nadie@alfa.example", "clave": "una-clave-equivocada"})
    assert (mala.status_code, mala.json()) == (401, {"error": "credenciales_invalidas"})
    assert (inexistente.status_code, inexistente.json()) == (401, {"error": "credenciales_invalidas"})
    assert "set-cookie" not in mala.headers and "set-cookie" not in inexistente.headers
    assert cliente.get("/api/sesion").status_code == 401


# --- A3: bloqueo


def _fallar(cliente, veces, rol="usuario"):
    for _ in range(veces):
        assert entrar(cliente, rol, clave="una-clave-equivocada").status_code == 401


def test_cinco_fallos_de_una_cuenta_la_bloquean_15_minutos_tambien_con_la_clave_buena(montar):
    segundos = Segundos()
    m = montar(reloj_de_intentos=segundos)
    cliente = m.cliente()
    _fallar(cliente, 5)
    segundos.avanzar(61)  # ya paso el limite por IP (60 s): lo que queda es el de la cuenta
    bloqueada = entrar(cliente, "usuario")
    assert (bloqueada.status_code, bloqueada.json()) == (429, {"error": "demasiados_intentos"})
    assert 0 < int(bloqueada.headers["retry-after"]) <= 900
    assert entrar(cliente, "ti").status_code == 200  # otra cuenta no se afecta
    segundos.avanzar(900)
    assert entrar(cliente, "usuario").status_code == 200


def test_un_acierto_borra_los_fallos_seguidos_de_la_cuenta(montar):
    segundos = Segundos()
    cliente = montar(reloj_de_intentos=segundos).cliente()
    _fallar(cliente, 4)
    assert entrar(cliente, "usuario").status_code == 200
    segundos.avanzar(61)  # aparte del limite por IP
    _fallar(cliente, 4)
    segundos.avanzar(61)
    assert entrar(cliente, "usuario").status_code == 200  # 8 fallos en total, nunca 5 seguidos


def test_un_correo_inexistente_se_bloquea_igual_para_no_delatar_quien_tiene_cuenta(montar):
    segundos = Segundos()
    cliente = montar(reloj_de_intentos=segundos).cliente()
    malos = [cliente.post("/api/sesion", json={"correo": "nadie@alfa.example", "clave": "una-clave-equivocada"}) for _ in range(5)]
    assert [r.status_code for r in malos] == [401] * 5
    segundos.avanzar(61)
    sexta = cliente.post("/api/sesion", json={"correo": "nadie@alfa.example", "clave": "una-clave-equivocada"})
    assert (sexta.status_code, sexta.json()) == (429, {"error": "demasiados_intentos"})
    assert "retry-after" in sexta.headers


def test_cinco_fallos_desde_una_ip_la_frenan_un_minuto_aunque_cambie_de_cuenta(montar):
    segundos = Segundos()
    cliente = montar(reloj_de_intentos=segundos).cliente()
    for rol in ("usuario", "ti", "supervisor", "usuario", "ti"):
        entrar(cliente, rol, clave="una-clave-equivocada")
    bloqueada = entrar(cliente, "supervisor")  # con la clave buena, de una cuenta sin fallos
    assert (bloqueada.status_code, bloqueada.json()) == (429, {"error": "demasiados_intentos"})
    assert bloqueada.headers["retry-after"] == "60"
    segundos.avanzar(61)
    assert entrar(cliente, "supervisor").status_code == 200


# --- A4: sin sesion


RUTAS_PROTEGIDAS = [
    ("GET", "/api/sesion"), ("POST", "/api/sesion/renovar"), ("DELETE", "/api/sesion"),
    ("GET", "/api/hilos"), ("GET", f"/api/hilos/{nuevo_id()}"), ("POST", f"/api/hilos/{nuevo_id()}/mensajes"),
    ("GET", "/api/mesa/solicitudes"), ("GET", f"/api/mesa/solicitudes/{nuevo_id()}"),
    ("GET", f"/api/mesa/solicitudes/{nuevo_id()}/resultado"),
    ("POST", f"/api/mesa/solicitudes/{nuevo_id()}/aprobar"), ("POST", f"/api/mesa/solicitudes/{nuevo_id()}/rechazar"),
    ("GET", "/api/nada"),  # lo que no existe tampoco confirma que existe
]


@pytest.mark.parametrize(("metodo", "ruta"), RUTAS_PROTEGIDAS)
@pytest.mark.parametrize("cookie", [None, "no-existe", "x" * 5000])
def test_sin_sesion_o_con_una_cookie_inventada_todo_es_401(montar, metodo, ruta, cookie):
    m = montar()
    cliente = m.cliente()
    if cookie:
        cliente.cookies.set(COOKIE, cookie)
    respuesta = cliente.request(metodo, ruta, json={} if metodo == "POST" else None)
    assert (respuesta.status_code, respuesta.json()) == (401, {"error": "sin_sesion"})
    assert m.banco.total_llamadas() == 0


def test_la_salud_y_el_inicio_de_sesion_no_piden_sesion(montar):
    cliente = montar().cliente()
    assert cliente.get("/api/salud").status_code == 200
    assert entrar(cliente, "ti").status_code == 200


# --- A8: vencimiento y renovar


def test_sin_actividad_la_sesion_vence_a_los_30_minutos_por_http(montar):
    m = montar()
    cliente = m.cliente("usuario")
    m.reloj.avanzar(timedelta(minutes=29))
    assert cliente.get("/api/hilos").status_code == 200  # esto SI cuenta como actividad
    m.reloj.avanzar(timedelta(minutes=29))
    assert cliente.get("/api/hilos").status_code == 200
    m.reloj.avanzar(timedelta(minutes=31))
    assert cliente.get("/api/hilos").json() == {"error": "sin_sesion"}


def test_leer_la_sesion_no_cuenta_como_actividad(montar):
    """Si contara, el contador del aviso de expiracion se renovaria solo cada vez que se consulta."""
    m = montar()
    cliente = m.cliente("usuario")
    m.reloj.avanzar(timedelta(minutes=20))
    assert cliente.get("/api/sesion").status_code == 200
    m.reloj.avanzar(timedelta(minutes=11))
    assert cliente.get("/api/sesion").status_code == 401


def test_renovar_da_la_cuenta_y_un_vencimiento_nuevo(montar):
    m = montar()
    cliente = m.cliente("usuario")
    antes = datetime.fromisoformat(cliente.get("/api/sesion").json()["expiraEn"])
    m.reloj.avanzar(timedelta(minutes=28))
    renovada = cliente.post("/api/sesion/renovar")
    assert renovada.status_code == 200 and set(renovada.json()) == {"nombre", "correo", "rol", "expiraEn"}
    assert datetime.fromisoformat(renovada.json()["expiraEn"]) == antes + timedelta(minutes=28)
    m.reloj.avanzar(timedelta(minutes=29))
    assert cliente.get("/api/hilos").status_code == 200  # sin renovar, a los 57 minutos ya habria vencido


def test_renovar_una_sesion_vencida_es_401(montar):
    m = montar()
    cliente = m.cliente("usuario")
    m.reloj.avanzar(timedelta(minutes=31))
    assert cliente.post("/api/sesion/renovar").json() == {"error": "sin_sesion"}


# --- A9: cerrar


def test_cerrar_la_sesion_borra_la_fila_la_cookie_y_la_cookie_vieja_ya_no_sirve(montar):
    m = montar()
    cliente = m.cliente("usuario")
    vieja = cliente.cookies[COOKIE]
    cerrada = cliente.delete("/api/sesion")
    assert cerrada.status_code == 204 and cerrada.content == b""
    assert COOKIE in cerrada.headers["set-cookie"] and ("max-age=0" in cerrada.headers["set-cookie"].lower()
                                                        or "1970" in cerrada.headers["set-cookie"])
    assert m.acceso.db.conexion.execute("SELECT COUNT(*) FROM sesiones").fetchone()[0] == 0
    otro = m.cliente()
    otro.cookies.set(COOKIE, vieja)
    assert otro.get("/api/hilos").json() == {"error": "sin_sesion"}


def test_cada_cuenta_tiene_su_propia_sesion_y_cerrar_una_no_cierra_otra(montar):
    m = montar()
    ana, luis = m.cliente("usuario"), m.cliente("ti")
    assert ana.delete("/api/sesion").status_code == 204
    assert luis.get("/api/sesion").json()["rol"] == "ti"
