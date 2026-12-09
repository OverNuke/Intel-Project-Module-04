"""`scripts/verificar_mesa_remota.py`: llama a `mesa` con y sin token y muestra estado y herramientas (ODD despliegue-mesa, S3).

El script usa solo la biblioteca estandar, para correr desde otra red sin instalar nada. Aqui se prueba contra un
servidor falso que imita lo que hace `mesa` por HTTP (401 sin token, sesion MCP, JSON o SSE). La prueba contra el
servidor real esta en el registro de la tarea despliegue-mesa (fuera del repo) (Evidencia).
"""

import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

RUTA_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "verificar_mesa_remota.py"
TOKEN = "t0ken-sintetico-" + "x" * 30


def _cargar_script():
    especificacion = importlib.util.spec_from_file_location("verificar_mesa_remota", RUTA_SCRIPT)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


@pytest.fixture
def script():
    return _cargar_script()


def _levantar(*, exige_token=True, herramientas=("consultar_catalogo",), sse=False, token=TOKEN):
    rutas: list[str] = []

    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def _responder(self, estado, cuerpo=b"", tipo=None, extra=None):
            self.send_response(estado)
            if tipo:
                self.send_header("Content-Type", tipo)
            for clave, valor in (extra or {}).items():
                self.send_header(clave, valor)
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)

        def do_POST(self):
            rutas.append(self.path)
            largo = int(self.headers.get("Content-Length", 0))
            peticion = json.loads(self.rfile.read(largo) or b"{}")
            if exige_token and self.headers.get("Authorization") != f"Bearer {token}":
                return self._responder(401)
            metodo = peticion.get("method")
            if metodo != "initialize" and not self.headers.get("Mcp-Session-Id"):
                return self._responder(400)  # el servidor real exige la sesion
            if metodo == "notifications/initialized":
                return self._responder(202)
            if metodo == "initialize":
                resultado = {"protocolVersion": "2025-06-18", "capabilities": {}, "serverInfo": {"name": "mesa"}}
            elif metodo == "tools/list":
                resultado = {"tools": [{"name": nombre} for nombre in herramientas]}
            elif metodo == "tools/call":
                resultado = {"content": [], "structuredContent": {"result": [{"categoria": "c"}] * 3}}
            else:
                return self._responder(400)
            mensaje = json.dumps({"jsonrpc": "2.0", "id": peticion.get("id"), "result": resultado})
            extra = {"Mcp-Session-Id": "sesion-1"} if metodo == "initialize" else {}
            if sse:
                cuerpo, tipo = f"event: message\ndata: {mensaje}\n\n".encode(), "text/event-stream"
            else:
                cuerpo, tipo = mensaje.encode(), "application/json"
            self._responder(200, cuerpo, tipo, extra)

    servidor = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return servidor, rutas


@pytest.fixture
def abrir():
    abiertos = []

    def _abrir(**opciones):
        servidor, rutas = _levantar(**opciones)
        abiertos.append(servidor)
        return f"http://127.0.0.1:{servidor.server_address[1]}", rutas

    yield _abrir
    for servidor in abiertos:
        servidor.shutdown()
        servidor.server_close()


def _por_nombre(resultados):
    return {r.nombre: r for r in resultados}


# --- Lo que debe verificar


def test_un_servidor_correcto_pasa_las_tres_comprobaciones(script, abrir):
    url, _ = abrir()
    resultados = script.verificar(url + "/mcp", TOKEN, timeout=5)
    assert [r.ok for r in resultados] == [True, True, True]
    assert [r.nombre for r in resultados] == ["sin token", "token incorrecto", "con token"]
    assert resultados[0].estado == 401 and resultados[1].estado == 401 and resultados[2].estado == 200


def test_con_token_lista_las_herramientas_y_cuenta_el_catalogo(script, abrir):
    url, _ = abrir()
    con_token = _por_nombre(script.verificar(url + "/mcp", TOKEN, timeout=5))["con token"]
    assert con_token.herramientas == ["consultar_catalogo"]
    assert con_token.categorias == 3


def test_entiende_respuestas_sse(script, abrir):
    url, _ = abrir(sse=True)
    con_token = _por_nombre(script.verificar(url + "/mcp", TOKEN, timeout=5))["con token"]
    assert con_token.ok and con_token.herramientas == ["consultar_catalogo"]


def test_si_el_servidor_acepta_sin_token_la_comprobacion_falla(script, abrir):
    url, _ = abrir(exige_token=False)
    resultados = _por_nombre(script.verificar(url + "/mcp", TOKEN, timeout=5))
    assert not resultados["sin token"].ok
    assert not resultados["token incorrecto"].ok


def test_si_lista_una_herramienta_de_mas_falla(script, abrir):
    url, _ = abrir(herramientas=("consultar_catalogo", "registrar_ticket"))
    con_token = _por_nombre(script.verificar(url + "/mcp", TOKEN, timeout=5))["con token"]
    assert not con_token.ok
    assert con_token.herramientas == ["consultar_catalogo", "registrar_ticket"]


def test_un_token_que_el_servidor_no_acepta_falla_con_token(script, abrir):
    url, _ = abrir(token="otro-token-" + "y" * 30)
    con_token = _por_nombre(script.verificar(url + "/mcp", TOKEN, timeout=5))["con token"]
    assert not con_token.ok and con_token.estado == 401


def test_una_url_sin_ruta_usa_mcp(script, abrir):
    url, rutas = abrir()
    script.verificar(url, TOKEN, timeout=5)
    assert set(rutas) == {"/mcp"}


# --- main: salida, codigo y secreto


def test_main_devuelve_0_muestra_estado_y_herramientas_y_no_imprime_el_token(script, abrir, capsys):
    url, _ = abrir()
    codigo = script.main([url], env={"MESA_TOKEN": TOKEN})
    salida = capsys.readouterr()
    assert codigo == 0
    assert "401" in salida.out and "200" in salida.out and "consultar_catalogo" in salida.out
    assert TOKEN not in salida.out + salida.err


def test_main_devuelve_1_si_una_comprobacion_falla(script, abrir, capsys):
    url, _ = abrir(exige_token=False)
    assert script.main([url], env={"MESA_TOKEN": TOKEN}) == 1
    assert TOKEN not in "".join(capsys.readouterr())


def test_main_sin_token_configurado_devuelve_2_sin_llamar_a_la_red(script, capsys):
    codigo = script.main(["http://127.0.0.1:9/mcp"], env={})
    salida = capsys.readouterr()
    assert codigo == 2
    assert "MESA_TOKEN" in salida.err


def test_main_sin_url_devuelve_2_y_nombra_mesa_url(script, capsys):
    codigo = script.main([], env={"MESA_TOKEN": TOKEN})
    assert codigo == 2
    assert "MESA_URL" in capsys.readouterr().err


def test_main_toma_la_url_de_mesa_url(script, abrir):
    url, _ = abrir()
    assert script.main([], env={"MESA_TOKEN": TOKEN, "MESA_URL": url}) == 0


# --- El token no viaja en claro: http solo en la maquina local (hallazgo 4 de la revision de mcp-mesa-http)


def _espiar_verificar(script, monkeypatch):
    llamadas: list[str] = []

    def falso(url, token, *, timeout):
        llamadas.append(url)
        return [script.Comprobacion("con token", ok=True, estado=200)]

    monkeypatch.setattr(script, "verificar", falso)
    return llamadas


@pytest.mark.parametrize("url", ["http://mesa-abc123-uc.a.run.app", "http://mesa.example.test:8080/mcp", "http://192.0.2.10"])
def test_main_rechaza_http_fuera_de_la_maquina_local_sin_llamar_a_la_red(script, monkeypatch, capsys, url):
    llamadas = _espiar_verificar(script, monkeypatch)
    codigo = script.main([url], env={"MESA_TOKEN": TOKEN})
    salida = capsys.readouterr()
    assert codigo == 2
    assert llamadas == []
    assert "https" in salida.err
    assert TOKEN not in salida.out + salida.err


@pytest.mark.parametrize(
    "url",
    ["https://mesa-abc123-uc.a.run.app", "http://localhost:8080", "http://127.0.0.1:8080/mcp", "http://[::1]:8080"],
)
def test_main_acepta_https_y_http_solo_en_la_maquina_local(script, monkeypatch, url):
    llamadas = _espiar_verificar(script, monkeypatch)
    assert script.main([url], env={"MESA_TOKEN": TOKEN}) == 0
    assert llamadas == [url]


def test_main_rechaza_una_url_que_no_es_http_ni_https(script, monkeypatch, capsys):
    llamadas = _espiar_verificar(script, monkeypatch)
    assert script.main(["ftp://mesa.example.test"], env={"MESA_TOKEN": TOKEN}) == 2
    assert llamadas == []
    assert "https" in capsys.readouterr().err


# --- Leer el token de un .env sin imprimirlo


def test_cargar_token_lee_un_archivo_env(script, tmp_path):
    env = tmp_path / ".env"
    env.write_bytes(b'# comentario\r\nOTRA=1\r\nMESA_TOKEN="abc123"\r\nMESA_URL=http://x\r\n')
    assert script.cargar_token({}, env) == "abc123"


def test_cargar_token_prefiere_el_entorno_y_quita_espacios(script, tmp_path):
    env = tmp_path / ".env"
    env.write_text("MESA_TOKEN=del-archivo\n", encoding="utf-8")
    assert script.cargar_token({"MESA_TOKEN": "  del-entorno\n"}, env) == "del-entorno"


def test_cargar_token_sin_nada_devuelve_none(script, tmp_path):
    assert script.cargar_token({}, tmp_path / "no-existe.env") is None
    vacio = tmp_path / ".env"
    vacio.write_text("MESA_TOKEN=\n", encoding="utf-8")
    assert script.cargar_token({}, vacio) is None


# --- Formato de la respuesta


def test_leer_respuesta_acepta_json_y_sse(script):
    objeto = {"jsonrpc": "2.0", "id": 1, "result": {"ok": True}}
    assert script.leer_respuesta(json.dumps(objeto).encode(), "application/json") == objeto
    sse = f"event: message\ndata: {json.dumps(objeto)}\n\n".encode()
    assert script.leer_respuesta(sse, "text/event-stream; charset=utf-8") == objeto
