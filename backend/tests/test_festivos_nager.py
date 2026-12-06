"""Cliente real de Nager.Date (etapa 4; SRS FR-15 y FR-16; registro M6; filtro `global:false` de U3).

Se prueba contra un servidor HTTP LOCAL (biblioteca estandar, 127.0.0.1, puerto libre): sin red y sin llaves. La prueba
contra el servicio real esta marcada `en_linea` y se excluye por defecto (`uv run pytest -m en_linea` la corre).
"""

import json
import threading
import time
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import pytest
from ayudas import armar_contexto, enviar, guion_vpn

from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.infraestructura.festivos_con_reintentos import (
    TIMEOUT_NAGER_S,
    FestivosConReintentos,
)
from ariadna.infraestructura.festivos_nager import (
    MAX_BYTES_RESPUESTA,
    URL_NAGER,
    FestivosNager,
    festivos_validos,
)

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
NAVIDAD = {"date": "2026-12-25", "localName": "Navidad", "name": "Christmas Day", "countryCode": "MX", "global": True}


class ServidorLocal:
    """Un servidor Nager de mentira: contesta lo programado y anota cada peticion."""

    def __init__(self):
        self.estado, self.cuerpo, self.demora = 200, b"[]", 0.0
        self.cabeceras: dict[str, str] = {}
        self.goteo = 0.0  # segundos entre byte y byte del cuerpo (0 = todo de una vez)
        self.peticiones: list[tuple[str, str]] = []
        servidor = self

        class Manejador(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802 - nombre fijado por http.server
                servidor.peticiones.append((self.command, self.path))
                time.sleep(servidor.demora)
                try:
                    self.send_response(servidor.estado)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(servidor.cuerpo)))
                    for nombre, valor in servidor.cabeceras.items():
                        self.send_header(nombre, valor)
                    self.end_headers()
                    if servidor.goteo:
                        for i in range(len(servidor.cuerpo)):  # si el cliente se fue, el siguiente write falla
                            self.wfile.write(servidor.cuerpo[i:i + 1])
                            self.wfile.flush()
                            time.sleep(servidor.goteo)
                    else:
                        self.wfile.write(servidor.cuerpo)
                except OSError:  # el cliente ya se fue (prueba de tiempo agotado)
                    pass

            def log_message(self, *args):  # sin ruido en la salida de pytest
                pass

        self._http = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
        self.url = f"http://127.0.0.1:{self._http.server_address[1]}"
        self._hilo = threading.Thread(target=self._http.serve_forever, daemon=True)
        self._hilo.start()

    def responder(self, cuerpo, estado=200, demora=0.0, cabeceras=None, goteo=0.0):
        self.cuerpo = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo).encode()
        self.estado, self.demora = estado, demora
        self.cabeceras, self.goteo = cabeceras or {}, goteo

    def cerrar(self):
        self._http.shutdown()
        self._http.server_close()


@pytest.fixture
def nager():
    servidor = ServidorLocal()
    yield servidor
    servidor.cerrar()


@pytest.fixture
def cliente(nager):
    festivos = FestivosNager(url_base=nager.url)
    yield festivos
    festivos.cerrar()


# --- El filtro de U3 (`festivosValidos`)

def test_el_filtro_se_queda_con_las_fechas_validas_y_las_devuelve_como_date():
    resultado = festivos_validos([NAVIDAD, {"date": "2026-01-01", "global": True}])
    assert resultado == [date(2026, 12, 25), date(2026, 1, 1)]
    assert all(type(f) is date for f in resultado)  # `dominio/sla.py` rechaza datetime


def test_el_filtro_descarta_los_festivos_que_no_son_globales():
    assert festivos_validos([{"date": "2026-05-10", "global": False}, NAVIDAD]) == [date(2026, 12, 25)]


def test_un_festivo_sin_la_clave_global_cuenta():
    assert festivos_validos([{"date": "2026-02-02"}]) == [date(2026, 2, 2)]


def test_una_cadena_suelta_cuenta_como_festivo_global():
    assert festivos_validos(["2026-09-16"]) == [date(2026, 9, 16)]


@pytest.mark.parametrize("basura", [None, 5, [], {"date": 20260101}, {"date": "26-1-1"},
                                    {"date": "2026-13-45"}, {"date": "2026-02-30"}, "no es fecha", {"global": True}])
def test_el_filtro_descarta_las_entradas_mal_formadas_sin_romper_las_buenas(basura):
    assert festivos_validos([basura, NAVIDAD] if basura != [] else [NAVIDAD]) == [date(2026, 12, 25)]


@pytest.mark.parametrize("no_lista", [None, {}, {"date": "2026-01-01"}, "2026-01-01", 5])
def test_una_respuesta_que_no_es_lista_falla_para_que_el_sla_lleve_la_marca(no_lista):
    # Diferencia deliberada con U3 (que devolvia []): FR-16 pide marcar "SLA calculado sin festivos" si la consulta falla.
    with pytest.raises(ValueError, match="lista"):
        festivos_validos(no_lista)


# --- El cliente

def test_pide_los_festivos_de_mexico_del_anio_con_get(nager, cliente):
    nager.responder([NAVIDAD])
    assert cliente.consultar(2026) == [date(2026, 12, 25)]
    assert nager.peticiones == [("GET", "/api/v3/PublicHolidays/2026/MX")]


def test_el_anio_va_en_la_ruta(nager, cliente):
    nager.responder([])
    cliente.consultar(2027)
    assert nager.peticiones == [("GET", "/api/v3/PublicHolidays/2027/MX")]


def test_el_pais_se_puede_cambiar_pero_por_defecto_es_mexico(nager):
    festivos = FestivosNager(url_base=nager.url, pais="US")
    try:
        festivos.consultar(2026)
    finally:
        festivos.cerrar()
    assert nager.peticiones == [("GET", "/api/v3/PublicHolidays/2026/US")]


def test_aplica_el_filtro_global_false_a_la_respuesta_real(nager, cliente):
    nager.responder([NAVIDAD, {**NAVIDAD, "date": "2026-05-10", "global": False}])
    assert cliente.consultar(2026) == [date(2026, 12, 25)]


@pytest.mark.parametrize("estado", [404, 429, 500, 503])
def test_un_error_http_se_relanza(nager, cliente, estado):
    nager.responder([], estado=estado)
    with pytest.raises(httpx.HTTPStatusError) as capturado:
        cliente.consultar(2026)
    assert capturado.value.response.status_code == estado


def test_un_json_roto_se_relanza(nager, cliente):
    nager.responder(b"<html>no es json</html>")
    with pytest.raises(ValueError):
        cliente.consultar(2026)


def test_una_respuesta_que_no_es_lista_se_relanza_desde_el_cliente(nager, cliente):
    nager.responder({"error": "otra cosa"})
    with pytest.raises(ValueError, match="lista"):
        cliente.consultar(2026)


def test_el_tiempo_de_espera_corta_un_servidor_lento(nager):
    nager.responder([NAVIDAD], demora=1.5)
    festivos = FestivosNager(url_base=nager.url, timeout=0.2)
    try:
        inicio = time.monotonic()
        with pytest.raises(httpx.TimeoutException):
            festivos.consultar(2026)
        assert time.monotonic() - inicio < 1.2  # cortó por el tiempo de espera, no esperó la respuesta
    finally:
        festivos.cerrar()


def test_sin_servidor_falla_con_error_de_conexion():
    servidor = ServidorLocal()
    url = servidor.url
    servidor.cerrar()  # el puerto queda libre: nadie escucha
    festivos = FestivosNager(url_base=url, timeout=2)
    try:
        with pytest.raises(httpx.TransportError):
            festivos.consultar(2026)
    finally:
        festivos.cerrar()


def test_el_tiempo_de_espera_por_defecto_es_el_de_m6_y_la_url_es_la_publica():
    assert FestivosNager().timeout == TIMEOUT_NAGER_S == 5
    assert URL_NAGER == "https://date.nager.at"


@pytest.mark.parametrize("url", ["", "date.nager.at", "ftp://date.nager.at", "file:///etc/passwd"])
def test_rechaza_una_url_base_que_no_sea_http_o_https(url):
    with pytest.raises(ValueError, match="http"):
        FestivosNager(url_base=url)


@pytest.mark.parametrize("pais", ["", "M", "MEX", "mx", "M1"])
def test_rechaza_un_pais_que_no_sea_iso_alfa_2_en_mayusculas(pais):
    with pytest.raises(ValueError, match="pais"):
        FestivosNager(pais=pais)


# --- Plazo total, tamano, redirecciones y validaciones (hallazgos de la verificacion independiente)

def test_el_tiempo_de_espera_es_total_y_un_servidor_que_gotea_bytes_no_lo_evade(nager):
    # httpx aplica el tiempo de espera por lectura: un byte cada 0.25 s nunca lo dispararia. El plazo es del intento entero.
    nager.responder(b"[" + b" " * 60 + b"]", goteo=0.25)  # tardaria ~15 s en llegar
    festivos = FestivosNager(url_base=nager.url, timeout=0.6)
    try:
        inicio = time.monotonic()
        with pytest.raises(httpx.TimeoutException):
            festivos.consultar(2026)
        assert time.monotonic() - inicio < 3
    finally:
        festivos.cerrar()


def test_un_cuerpo_mas_grande_que_el_tope_se_rechaza(nager, cliente):
    nager.responder(b"[" + b"1," * (MAX_BYTES_RESPUESTA // 2) + b"1]")
    with pytest.raises(ValueError, match="grande"):
        cliente.consultar(2026)


def test_el_tope_de_tamano_deja_pasar_una_respuesta_real_de_nager(nager, cliente):
    assert MAX_BYTES_RESPUESTA >= 100 * len(json.dumps([NAVIDAD] * 20))  # holgado para ~20 festivos
    nager.responder([NAVIDAD] * 20)
    assert len(cliente.consultar(2026)) == 20


def test_no_sigue_redirecciones(nager, cliente):
    nager.responder([], estado=302, cabeceras={"Location": "/otra-ruta"})
    with pytest.raises(httpx.HTTPStatusError) as capturado:
        cliente.consultar(2026)
    assert capturado.value.response.status_code == 302
    assert len(nager.peticiones) == 1  # no fue a la otra ruta


@pytest.mark.parametrize("anio", [True, 2026.0, "2026", None])
def test_el_anio_debe_ser_un_entero_de_verdad(cliente, anio):
    with pytest.raises(TypeError):
        cliente.consultar(anio)


@pytest.mark.parametrize("anio", [1899, 2201, 0, -1, 10**20])
def test_el_anio_fuera_de_rango_se_rechaza_sin_hacer_la_peticion(nager, cliente, anio):
    with pytest.raises(ValueError, match="anio"):
        cliente.consultar(anio)
    assert nager.peticiones == []


@pytest.mark.parametrize("url", ["http://", "https://", "http://usuario:clave" + chr(64) + "date.nager.at",  # usuario y clave en la URL; sin la arroba literal (test_datos.py)
                                 "https://date.nager.at?q=1",
                                 "https://date.nager.at#x", "https://date.nager.at/ruta con espacio"])
def test_rechaza_una_url_base_con_usuario_consulta_fragmento_espacios_o_sin_host(url):
    with pytest.raises(ValueError, match="url_base"):
        FestivosNager(url_base=url)


@pytest.mark.parametrize("url", ["http://127.0.0.1:99999", "http://127.0.0.1:abc"])
def test_rechaza_una_url_base_con_puerto_invalido(url):
    with pytest.raises(ValueError, match="url_base"):
        FestivosNager(url_base=url)


def test_acepta_una_url_base_con_puerto_y_ruta_previa():
    FestivosNager(url_base="http://127.0.0.1:8080/nager/").cerrar()


@pytest.mark.parametrize(
    "fecha",
    [
        "".join(chr(c) for c in (0xFF12, 0xFF10, 0xFF12, 0xFF16)) + "-12-25",  # digitos de ancho completo
        "".join(chr(c) for c in (0x0662, 0x0660, 0x0662, 0x0666)) + "-12-25",  # digitos arabigo-indicos
        "2026-12-25" + chr(10),
        " 2026-12-25",
        "2026-12-25 ",
    ],
    ids=["fullwidth", "arabigo-indico", "salto-final", "espacio-inicial", "espacio-final"],
)
def test_el_filtro_solo_acepta_digitos_ascii_y_ningun_caracter_sobrante(fecha):
    assert festivos_validos([{"date": fecha, "global": True}]) == []


@pytest.mark.parametrize("valor", [0, None, "false", "", "False", []])
def test_solo_un_false_de_verdad_descarta_el_festivo_igual_que_en_u3(valor):
    # U3: `f.global !== false`. Cualquier otra cosa (0, null, "false"...) cuenta como festivo.
    assert festivos_validos([{"date": "2026-12-25", "global": valor}]) == [date(2026, 12, 25)]


# --- Con el grafo real: reintentos y marca (T-18, FR-16)

@pytest.fixture
def abrir(tmp_path):
    bancos = []

    def _abrir(**kwargs):
        banco = armar_contexto(tmp_path, **kwargs)
        bancos.append(banco)
        return banco

    yield _abrir
    for banco in bancos:
        banco.cerrar()


def con_reintentos(nager):
    dormidas = []
    base = FestivosNager(url_base=nager.url)
    return FestivosConReintentos(base, dormir=dormidas.append), dormidas, base


def test_con_nager_caido_hace_3_peticiones_y_el_ticket_lleva_la_marca(abrir, nager):
    nager.responder([], estado=503)
    festivos, dormidas, base = con_reintentos(nager)
    try:
        banco = abrir(guiones=guion_vpn(), festivos=festivos)
        assert enviar(banco, TEXTO_VPN).resultado == "en_aprobacion"
        assert len(nager.peticiones) == 3 and dormidas == [1, 3]  # 1 intento + 2 reintentos; el anio siguiente no se pide
        decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
        assert banco.consulta("SELECT nota_sla, estado FROM tickets") == [("SLA calculado sin festivos", "registrado")]
    finally:
        base.cerrar()


def test_con_nager_lento_tambien_lleva_la_marca(abrir, nager):
    nager.responder([NAVIDAD], demora=1.5)
    dormidas = []
    base = FestivosNager(url_base=nager.url, timeout=0.2)
    try:
        banco = abrir(guiones=guion_vpn(), festivos=FestivosConReintentos(base, dormir=dormidas.append))
        enviar(banco, TEXTO_VPN)
        decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
        assert banco.consulta("SELECT nota_sla FROM tickets") == [("SLA calculado sin festivos",)]
        assert dormidas == [1, 3]
    finally:
        base.cerrar()


def test_un_festivo_real_mueve_la_fecha_limite_y_no_hay_marca(abrir, nager):
    # Viernes 4-dic festivo: la fecha limite pasa del lunes 7 al martes 8 (igual que test_grafo_modo.py).
    nager.responder([{**NAVIDAD, "date": "2026-12-04"}])
    festivos, dormidas, base = con_reintentos(nager)
    try:
        banco = abrir(guiones=guion_vpn(), festivos=festivos)
        enviar(banco, TEXTO_VPN)
        valores = banco.ctx.grafo.get_state({"configurable": {"thread_id": "h1"}}).values
        assert valores["fecha_limite"] == "2026-12-08T10:00:00-06:00" and valores["nota_sla"] is None
        assert dormidas == [] and len(nager.peticiones) == 2  # este anio y el siguiente
    finally:
        base.cerrar()


def test_un_festivo_no_global_no_mueve_la_fecha_limite(abrir, nager):
    nager.responder([{**NAVIDAD, "date": "2026-12-04", "global": False}])
    festivos, _, base = con_reintentos(nager)
    try:
        banco = abrir(guiones=guion_vpn(), festivos=festivos)
        enviar(banco, TEXTO_VPN)
        valores = banco.ctx.grafo.get_state({"configurable": {"thread_id": "h1"}}).values
        assert valores["fecha_limite"] == "2026-12-07T10:00:00-06:00" and valores["nota_sla"] is None
    finally:
        base.cerrar()


# --- Contra el servicio real (excluida por defecto: `uv run pytest -m en_linea`)

@pytest.mark.en_linea
def test_el_servicio_real_devuelve_los_festivos_de_mexico_de_2026():
    festivos = FestivosNager()
    try:
        resultado = festivos.consultar(2026)
    finally:
        festivos.cerrar()
    assert date(2026, 1, 1) in resultado and date(2026, 12, 25) in resultado
    assert all(type(f) is date and f.year == 2026 for f in resultado)
