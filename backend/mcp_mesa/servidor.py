"""Servidor MCP `mesa`: solo lectura, una sola herramienta, `consultar_catalogo` (registro D1, M8).

Dos modos con la misma herramienta: stdio (lo lanza el cliente como proceso hijo) y HTTP (en linea, con
token Bearer). Decisiones del 2026-12-03:
- A: lee solo el CSV del catalogo; nunca abre `mesa.db` (contactos y correos son datos de personas).
- B: la empresa la fija el servidor con `MESA_EMPRESA_ID`; no es parametro de la herramienta, asi el modelo
  no puede pedir el catalogo de otra empresa (BR-16, NFR-30).
`registrar_ticket` y `avisar_por_correo` NO viven aqui: las llama el codigo despues de la aprobacion (D-03).

El token se compara en tiempo constante y no se escribe en ningun mensaje, log ni representacion.
"""

import argparse
import hmac
import os
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Annotated

from fastmcp import FastMCP
from fastmcp.server.auth import AccessToken, TokenVerifier
from mcp.types import ToolAnnotations
from pydantic import Field

from ariadna.agentes.contratos import CategoriaCatalogo
from ariadna.grafo.herramientas import MESA_MAXIMA, EntradaConsultarCatalogo
from mcp_mesa.catalogo import DATOS, leer_catalogo

PUERTO_POR_DEFECTO = 8000  # Cloud Run entrega el suyo en la variable PORT


class ConfiguracionInvalida(ValueError):
    """Falta o sobra algo en el entorno. El mensaje nombra la variable, nunca su valor."""


class VerificadorDeToken(TokenVerifier):
    """Acepta un unico token, el de `MESA_TOKEN`. Sin token configurado no se puede crear (falla cerrado)."""

    def __init__(self, token: str | None) -> None:
        if token is None or not token.strip():
            raise ConfiguracionInvalida("falta MESA_TOKEN: el servidor HTTP no arranca sin token")
        super().__init__()
        self._esperado = token.encode("utf-8")

    async def verify_token(self, token: str) -> AccessToken | None:
        if hmac.compare_digest(token.encode("utf-8"), self._esperado):
            # `token=""` a proposito: el valor recibido no se guarda en ningun objeto que pueda registrarse.
            return AccessToken(token="", client_id="mesa-cliente", scopes=[])
        return None


def crear_servidor(*, empresa_id: str, token: str | None = None, datos: Path = DATOS) -> FastMCP:
    """`token=None`: sin autenticacion (stdio). Con token: cada peticion HTTP debe traerlo (401 si no)."""
    leer_catalogo(empresa_id, "TI", datos=datos)  # una empresa desconocida o un CSV ausente fallan aqui
    autenticacion = VerificadorDeToken(token) if token is not None else None
    # strict_input_validation: un argumento que el esquema no declara (por ejemplo `empresa_id`) se rechaza.
    # mask_error_details: un fallo interno llega al cliente sin rutas ni excepciones; el detalle queda en el log.
    mcp = FastMCP("mesa", auth=autenticacion, strict_input_validation=True, mask_error_details=True)

    @mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False))
    def consultar_catalogo(
        mesa: Annotated[
            str,
            Field(
                min_length=1,
                max_length=MESA_MAXIMA,
                description="Codigo de la mesa de servicio cuyo catalogo se consulta, por ejemplo TI.",
            ),
        ] = "TI",
    ) -> list[CategoriaCatalogo]:
        """Devuelve las categorias y subcategorias del catalogo de servicios de una mesa.

        Cada elemento trae `categoria`, `subcategoria` y `campos_obligatorios` (los datos que hay que pedirle
        al usuario para esa categoria). Usala para elegir la categoria y la subcategoria de una solicitud.
        Solo consulta: no registra nada. El catalogo es el de la empresa a la que sirve este servidor, asi que
        no hay que indicar empresa. Devuelve una lista vacia si la mesa no tiene catalogo.
        """
        entrada = EntradaConsultarCatalogo(mesa=mesa)  # M8: el esquema de `grafo/herramientas.py` manda
        return leer_catalogo(empresa_id, entrada.mesa, datos=datos)

    return mcp


# --- Entorno y arranque


def _variable(env: Mapping[str, str], nombre: str, para: str) -> str:
    valor = (env.get(nombre) or "").strip()
    if not valor:
        raise ConfiguracionInvalida(f"falta {nombre}: {para}")
    return valor


def empresa_desde_entorno(env: Mapping[str, str]) -> str:
    return _variable(env, "MESA_EMPRESA_ID", "la empresa cuyo catalogo sirve el servidor")


def _puerto(texto: str, origen: str) -> int:
    try:
        valor = int(texto)
    except ValueError:
        valor = 0
    if not 1 <= valor <= 65535:
        raise ConfiguracionInvalida(f"{origen} debe ser un entero de 1 a 65535")
    return valor


def puerto_desde_entorno(env: Mapping[str, str]) -> int:
    """`PORT` (Cloud Run lo entrega); vacio o ausente vale 8000. Solo se lee en modo HTTP."""
    texto = (env.get("PORT") or "").strip()
    return _puerto(texto, "PORT") if texto else PUERTO_POR_DEFECTO


def configuracion_http(env: Mapping[str, str]) -> tuple[str, str]:
    """(token, empresa) para el modo HTTP. Sin token no hay servidor en linea."""
    token = _variable(env, "MESA_TOKEN", "el servidor HTTP no arranca sin token")
    return token, empresa_desde_entorno(env)


def main(argv: Sequence[str] | None = None, env: Mapping[str, str] | None = None) -> None:
    env = os.environ if env is None else env
    analizador = argparse.ArgumentParser(prog="python -m mcp_mesa", description="Servidor MCP `mesa` (solo lectura)")
    analizador.add_argument("--http", action="store_true", help="servir por HTTP con token Bearer (por defecto, stdio)")
    analizador.add_argument("--host", default=env.get("MESA_HOST", "127.0.0.1"))
    analizador.add_argument("--port", default=None, help="puerto HTTP (por defecto, PORT o 8000)")
    argumentos = analizador.parse_args(argv)
    try:
        if argumentos.http:
            token, empresa = configuracion_http(env)
            puerto = _puerto(argumentos.port, "--port") if argumentos.port is not None else puerto_desde_entorno(env)
            mcp = crear_servidor(empresa_id=empresa, token=token)
        else:
            mcp = crear_servidor(empresa_id=empresa_desde_entorno(env))
    except ValueError as error:  # ConfiguracionInvalida y "empresa desconocida" son ValueError
        print(f"mesa: {error}", file=sys.stderr)  # stdout es el canal del protocolo en stdio
        raise SystemExit(2) from error
    if argumentos.http:
        # access_log=False: uvicorn escribiria la URL completa, y un cliente mal configurado puede mandar el
        # token en la query. Cloud Run ya registra las peticiones por su lado.
        mcp.run(
            transport="http", host=argumentos.host, port=puerto, show_banner=False,
            uvicorn_config={"access_log": False},
        )
    else:
        mcp.run(show_banner=False)
