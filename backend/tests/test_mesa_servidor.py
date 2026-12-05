"""Servidor `mesa` (registro D1, M8): solo `consultar_catalogo`, solo lectura, token Bearer por HTTP.

Las pruebas de HTTP usan el servidor real en otro proceso y en un puerto libre (fixture `servidor_http` de
`conftest.py`): un 401 solo cuenta si lo devuelve el servidor real. Los tokens de aqui son sinteticos.
"""

import asyncio
import inspect
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from mcp_mesa import servidor
from mcp_mesa.catalogo import ARCHIVO, DATOS
from mcp_mesa.servidor import ConfiguracionInvalida, VerificadorDeToken, crear_servidor

from ariadna.grafo.herramientas import MESA_MAXIMA

BACKEND = Path(__file__).resolve().parent.parent
TOKEN = "token-unitario-sintetico-4b1d"
TOKEN_MALO = "token-incorrecto-1c7e"


def correr(corrutina):
    return asyncio.run(corrutina)


# --- El servidor en memoria: herramientas y esquema


def _herramientas():
    async def listar():
        async with Client(crear_servidor(empresa_id="ALFA")) as cliente:
            return await cliente.list_tools()

    return correr(listar())


def test_expone_solo_consultar_catalogo():
    assert [h.name for h in _herramientas()] == ["consultar_catalogo"]


def test_las_herramientas_de_escritura_no_existen():
    nombres = {h.name for h in _herramientas()}
    assert nombres.isdisjoint({"registrar_ticket", "avisar_por_correo", "consultar_festivos"})


def test_la_herramienta_se_declara_de_solo_lectura():
    anotaciones = _herramientas()[0].annotations
    assert anotaciones.read_only_hint is True
    assert anotaciones.destructive_hint is not True


def test_el_esquema_solo_tiene_mesa_con_el_largo_de_m8_y_cierra_los_extras():
    esquema = _herramientas()[0].input_schema
    assert set(esquema["properties"]) == {"mesa"}
    assert esquema["properties"]["mesa"]["maxLength"] == MESA_MAXIMA
    assert esquema.get("additionalProperties") is False


def test_la_descripcion_orienta_al_modelo():
    descripcion = _herramientas()[0].description.lower()
    assert "catalogo" in descripcion
    assert "categor" in descripcion


def _llamar(argumentos: dict):
    async def llamar():
        async with Client(crear_servidor(empresa_id="ALFA")) as cliente:
            return await cliente.call_tool("consultar_catalogo", argumentos)

    return correr(llamar())


def test_devuelve_el_catalogo_de_la_empresa_del_servidor():
    resultado = _llamar({"mesa": "TI"})
    assert len(resultado.data) == 22
    assert {"categoria", "subcategoria", "campos_obligatorios"} <= set(vars(resultado.data[0]))


def test_la_mesa_es_ti_por_defecto():
    assert len(_llamar({}).data) == 22


def test_una_mesa_sin_catalogo_devuelve_una_lista_vacia():
    assert _llamar({"mesa": "NO-EXISTE"}).data == []


@pytest.mark.parametrize("extra", ["empresa_id", "folio", "inventado"])
def test_rechaza_campos_extra_y_en_especial_empresa_id(extra):
    with pytest.raises(ToolError):
        _llamar({"mesa": "TI", extra: "BETA"})


def test_rechaza_una_mesa_demasiado_larga():
    with pytest.raises(ToolError):
        _llamar({"mesa": "T" * (MESA_MAXIMA + 1)})


def test_un_error_interno_no_revela_rutas_del_servidor(tmp_path):
    """El servidor se publica en linea: si algo falla por dentro, el cliente no debe ver rutas ni detalles."""
    shutil.copy(DATOS / ARCHIVO, tmp_path / ARCHIVO)

    async def llamar():
        mcp = crear_servidor(empresa_id="ALFA", datos=tmp_path)
        (tmp_path / ARCHIVO).unlink()  # el archivo desaparece despues de arrancar
        async with Client(mcp) as cliente:
            return await cliente.call_tool("consultar_catalogo", {"mesa": "TI"})

    with pytest.raises(ToolError) as error:
        correr(llamar())
    mensaje = str(error.value)
    assert tmp_path.name not in mensaje  # la ruta puede venir con barras escapadas: se busca el nombre
    assert ARCHIVO not in mensaje
    assert "No such file" not in mensaje and "FileNotFoundError" not in mensaje


def test_una_empresa_desconocida_no_arranca():
    with pytest.raises(ValueError, match="empresa desconocida"):
        crear_servidor(empresa_id="GAMMA")


# --- El verificador de token


def test_el_verificador_acepta_solo_el_token_exacto():
    verificador = VerificadorDeToken(TOKEN)
    assert correr(verificador.verify_token(TOKEN)) is not None
    assert correr(verificador.verify_token(TOKEN_MALO)) is None
    assert correr(verificador.verify_token("")) is None
    assert correr(verificador.verify_token(TOKEN + "x")) is None
    assert correr(verificador.verify_token(TOKEN[:-1])) is None


def test_el_verificador_compara_en_tiempo_constante():
    assert "compare_digest" in inspect.getsource(VerificadorDeToken)


@pytest.mark.parametrize("token", ["", "   ", None])
def test_el_verificador_no_se_crea_sin_token(token):
    with pytest.raises(ConfiguracionInvalida, match="MESA_TOKEN"):
        VerificadorDeToken(token)


def test_http_exige_token():
    with pytest.raises(ConfiguracionInvalida, match="MESA_TOKEN"):
        servidor.configuracion_http({"MESA_TOKEN": "  ", "MESA_EMPRESA_ID": "ALFA"})


def test_http_exige_empresa():
    with pytest.raises(ConfiguracionInvalida, match="MESA_EMPRESA_ID"):
        servidor.configuracion_http({"MESA_TOKEN": TOKEN})


def test_la_configuracion_http_recorta_espacios():
    assert servidor.configuracion_http({"MESA_TOKEN": f" {TOKEN}\n", "MESA_EMPRESA_ID": " ALFA "}) == (TOKEN, "ALFA")


# --- El servidor HTTP de verdad, en otro proceso


def _post_sin_cliente(url: str, autorizacion: str | None) -> int:
    cuerpo = json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "0"}},
    }).encode()
    cabeceras = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if autorizacion is not None:
        cabeceras["Authorization"] = autorizacion
    try:
        with urllib.request.urlopen(urllib.request.Request(url, cuerpo, cabeceras), timeout=10) as respuesta:
            return respuesta.status
    except urllib.error.HTTPError as error:
        return error.code


def test_sin_token_responde_401(servidor_http):
    assert _post_sin_cliente(servidor_http["url"], None) == 401


def test_con_un_token_incorrecto_responde_401(servidor_http):
    assert _post_sin_cliente(servidor_http["url"], f"Bearer {TOKEN_MALO}") == 401


def test_con_un_bearer_vacio_responde_401(servidor_http):
    assert _post_sin_cliente(servidor_http["url"], "Bearer ") == 401


def test_con_otro_esquema_de_autorizacion_responde_401(servidor_http):
    assert _post_sin_cliente(servidor_http["url"], f"Basic {servidor_http['token']}") == 401


def test_con_el_token_correcto_responde_algo_distinto_de_401(servidor_http):
    assert _post_sin_cliente(servidor_http["url"], f"Bearer {servidor_http['token']}") != 401


def test_con_el_token_correcto_funciona(servidor_http):
    async def usar():
        async with Client(servidor_http["url"], auth=servidor_http["token"]) as cliente:
            herramientas = await cliente.list_tools()
            resultado = await cliente.call_tool("consultar_catalogo", {"mesa": "TI"})
            return [h.name for h in herramientas], len(resultado.data)

    assert correr(usar()) == (["consultar_catalogo"], 22)


def test_el_token_no_aparece_en_ningun_log(servidor_http):
    async def usar():
        async with Client(servidor_http["url"], auth=servidor_http["token"]) as cliente:
            await cliente.list_tools()

    _post_sin_cliente(servidor_http["url"], f"Bearer {TOKEN_MALO}")
    correr(usar())
    registro = servidor_http["salida"].read_bytes().decode("utf-8", errors="replace")
    assert servidor_http["token"] not in registro
    assert TOKEN_MALO not in registro


def test_un_token_enviado_por_query_tampoco_aparece_en_el_log(servidor_http):
    """Un cliente mal configurado puede mandar el token en la URL: el log de acceso no debe escribirla."""
    _post_sin_cliente(f"{servidor_http['url']}?token={servidor_http['token']}", None)
    registro = servidor_http["salida"].read_bytes().decode("utf-8", errors="replace")
    assert servidor_http["token"] not in registro


# --- PORT y --port se validan con un mensaje limpio (verificador independiente, W2)


@pytest.mark.parametrize("texto", ["abc", "0", "-1", "65536", "99999", "8000.5"])
def test_un_puerto_invalido_se_rechaza_nombrando_la_variable(texto):
    with pytest.raises(ConfiguracionInvalida, match="PORT"):
        servidor.puerto_desde_entorno({"PORT": texto})


@pytest.mark.parametrize(("entorno", "esperado"), [({}, 8000), ({"PORT": ""}, 8000), ({"PORT": " 8080 "}, 8080)])
def test_el_puerto_sale_del_entorno_o_vale_8000(entorno, esperado):
    assert servidor.puerto_desde_entorno(entorno) == esperado


def test_http_con_un_port_invalido_sale_con_mensaje_limpio_y_codigo_2(capsys):
    entorno = {"MESA_TOKEN": TOKEN, "MESA_EMPRESA_ID": "ALFA", "PORT": "abc"}
    with pytest.raises(SystemExit) as salida:
        servidor.main(["--http"], env=entorno)
    assert salida.value.code == 2
    assert "PORT" in capsys.readouterr().err


def test_stdio_no_lee_port(monkeypatch):
    """En stdio no hay puerto: un PORT roto en el entorno no debe impedir arrancar."""
    llamadas = []
    monkeypatch.setattr(servidor.FastMCP, "run", lambda self, *a, **k: llamadas.append((a, k)))
    servidor.main([], env={"MESA_EMPRESA_ID": "ALFA", "PORT": "abc"})
    assert len(llamadas) == 1


def test_http_no_arranca_sin_token():
    entorno = {k: v for k, v in os.environ.items() if k not in ("MESA_TOKEN", "MESA_EMPRESA_ID")}
    entorno |= {"MESA_EMPRESA_ID": "ALFA", "PYTHONIOENCODING": "utf-8"}
    proceso = subprocess.run(
        [sys.executable, "-m", "mcp_mesa", "--http", "--port", "8000"],  # sale antes de abrir el puerto
        cwd=BACKEND, env=entorno, capture_output=True, text=True, timeout=60, check=False,
    )
    assert proceso.returncode != 0
    assert "MESA_TOKEN" in proceso.stderr
