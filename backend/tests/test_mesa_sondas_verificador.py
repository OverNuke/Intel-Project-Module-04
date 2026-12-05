"""Sondas del verificador independiente de mcp-mesa-http (S1, decision B). Las derivo la sesion de verificacion,
no el escritor: cubren superficie HTTP y aislamiento entre empresas que las otras pruebas no tocan.
"""

import asyncio
import http.client
import json
from urllib.parse import urlparse

import pytest
from fastmcp import Client

from mcp_mesa.servidor import crear_servidor

INICIAR = json.dumps({
    "jsonrpc": "2.0", "id": 1, "method": "initialize",
    "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "p", "version": "1"}},
})
LLAMAR = json.dumps({
    "jsonrpc": "2.0", "id": 2, "method": "tools/call",
    "params": {"name": "consultar_catalogo", "arguments": {}},
})
CABECERAS = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
ENCABEZADO_CSV = "empresa_id,mesa,categoria,subcategoria,tipo_default,palabras_clave,campos_obligatorios,promovible,sensible\n"


def _post(servidor, ruta="/mcp", extra=None, cuerpo=INICIAR):
    destino = urlparse(servidor["url"])
    conexion = http.client.HTTPConnection(destino.hostname, destino.port, timeout=20)
    try:
        conexion.request("POST", ruta, cuerpo, {**CABECERAS, **(extra or {})})
        respuesta = conexion.getresponse()
        return respuesta.status, respuesta.getheader("mcp-session-id")
    finally:
        conexion.close()


@pytest.mark.parametrize(
    "extra",
    [{}, {"Authorization": "Bearer "}, {"Authorization": "Basic dXNlcjpwYXNz"}, {"Authorization": "Bearer mal"}],
)
def test_sin_un_token_valido_responde_401(servidor_http, extra):
    assert _post(servidor_http, extra=extra)[0] == 401


def test_el_token_en_la_query_no_autentica(servidor_http):
    assert _post(servidor_http, ruta=f"/mcp?token={servidor_http['token']}")[0] == 401


def test_una_sesion_ya_abierta_no_sirve_sin_token(servidor_http):
    _, sesion = _post(servidor_http, extra={"Authorization": f"Bearer {servidor_http['token']}"})
    assert _post(servidor_http, extra={"mcp-session-id": sesion or ""}, cuerpo=LLAMAR)[0] == 401


@pytest.mark.parametrize("ruta", ["/", "/sse", "/health", "/docs", "/.well-known/oauth-protected-resource"])
def test_ninguna_otra_ruta_devuelve_datos(servidor_http, ruta):
    assert _post(servidor_http, ruta=ruta)[0] in (404, 405)


def test_un_servidor_no_sirve_el_catalogo_de_otra_empresa(tmp_path):
    """Decision B con datos que SI difieren (en el CSV real ALFA y BETA son identicos)."""
    (tmp_path / "catalogo_servicios.csv").write_text(
        ENCABEZADO_CSV
        + "ALFA,TI,CatA,SubA,incidente,x,a|b,no,no\n"
        + "BETA,TI,CatB,SubB,incidente,x,c,no,no\n",
        encoding="utf-8",
    )

    async def usar():
        async with Client(crear_servidor(empresa_id="ALFA", datos=tmp_path)) as cliente:
            bien = await cliente.call_tool("consultar_catalogo", {"mesa": "TI"})
            mal = await cliente.call_tool(
                "consultar_catalogo", {"mesa": "TI", "empresa_id": "BETA"}, raise_on_error=False
            )
            return [f["categoria"] for f in bien.structured_content["result"]], mal.is_error

    assert asyncio.run(usar()) == (["CatA"], True)
