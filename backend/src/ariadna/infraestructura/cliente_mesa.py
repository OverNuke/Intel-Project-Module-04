"""Cliente MCP de `mesa` con transporte configurable (registro D1, M8). Un solo modulo, a proposito.

`MESA_TRANSPORT` elige como se llega al servidor, y el resto del codigo no se entera:
- `stdio` (por defecto): lanza `python -m mcp_mesa` como proceso hijo. Pide `MESA_EMPRESA_ID`, que es la
  empresa que sirve ese proceso (decision B del 2026-12-03).
- `http`: se conecta a `MESA_URL` con el token de `MESA_TOKEN` como Bearer.

El cliente no envia ni acepta `empresa_id`: la empresa la fija el servidor (BR-16, NFR-30). El token vive solo
en el entorno: no sale en `repr`, ni en los mensajes de error, ni en ningun log.
"""

import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import TracebackType
from typing import Literal

from fastmcp import Client
from fastmcp.client.transports import StdioTransport, StreamableHttpTransport

from ariadna.agentes.contratos import CategoriaCatalogo
from ariadna.grafo.herramientas import EntradaConsultarCatalogo

Transporte = Literal["stdio", "http"]
TRANSPORTES: tuple[Transporte, ...] = ("stdio", "http")
BACKEND = Path(__file__).resolve().parents[3]  # backend/: ahi vive `mcp_mesa/` (ADR-0002)


class ConfiguracionInvalida(ValueError):
    """Falta o sobra algo en el entorno. El mensaje nombra la variable, nunca su valor."""


def _texto(entorno: Mapping[str, str], nombre: str) -> str:
    return (entorno.get(nombre) or "").strip()


@dataclass(frozen=True)
class ConfiguracionMesa:
    transporte: Transporte = "stdio"
    url: str | None = None
    token: str | None = field(default=None, repr=False)  # secreto: fuera de repr y de str
    empresa_id: str | None = None  # solo para stdio: la empresa del proceso hijo

    @classmethod
    def desde_entorno(cls, entorno: Mapping[str, str]) -> "ConfiguracionMesa":
        transporte = _texto(entorno, "MESA_TRANSPORT").lower() or "stdio"
        if transporte not in TRANSPORTES:
            raise ConfiguracionInvalida(
                f"MESA_TRANSPORT debe ser uno de {' | '.join(TRANSPORTES)}, no {transporte!r}"
            )
        if transporte == "stdio":
            empresa = _texto(entorno, "MESA_EMPRESA_ID")
            if not empresa:
                raise ConfiguracionInvalida("falta MESA_EMPRESA_ID: la empresa cuyo catalogo sirve `mesa` por stdio")
            return cls(transporte="stdio", empresa_id=empresa)

        url = _texto(entorno, "MESA_URL")
        if not url:
            raise ConfiguracionInvalida("falta MESA_URL: la direccion del servidor `mesa` por HTTP")
        if not url.startswith(("http://", "https://")):
            raise ConfiguracionInvalida("MESA_URL debe empezar con http:// o https://")
        token = _texto(entorno, "MESA_TOKEN")
        if not token:
            raise ConfiguracionInvalida("falta MESA_TOKEN: el servidor `mesa` por HTTP exige token Bearer")
        return cls(transporte="http", url=url, token=token)


class ClienteMesa:
    """Uso: `async with ClienteMesa(configuracion) as cliente: await cliente.consultar_catalogo("TI")`."""

    def __init__(self, configuracion: ConfiguracionMesa) -> None:
        self._configuracion = configuracion
        self._cliente: Client | None = None

    def _transporte(self) -> StdioTransport | StreamableHttpTransport:
        c = self._configuracion
        if c.transporte == "http":
            return StreamableHttpTransport(c.url or "", auth=c.token)  # fastmcp antepone "Bearer " solo
        # `keep_alive=False`: el proceso hijo muere con el cliente (por defecto sobreviviria).
        return StdioTransport(
            command=sys.executable,
            args=["-m", "mcp_mesa"],
            env={"MESA_EMPRESA_ID": c.empresa_id or "", "PYTHONIOENCODING": "utf-8"},
            cwd=str(BACKEND),
            keep_alive=False,
        )

    async def __aenter__(self) -> "ClienteMesa":
        self._cliente = Client(self._transporte())
        await self._cliente.__aenter__()
        return self

    async def __aexit__(
        self, tipo: type[BaseException] | None, error: BaseException | None, traza: TracebackType | None
    ) -> None:
        if self._cliente is not None:
            await self._cliente.__aexit__(tipo, error, traza)
            self._cliente = None

    def _abierto(self) -> Client:
        if self._cliente is None:
            raise RuntimeError("usa `async with ClienteMesa(...)` antes de consultar")
        return self._cliente

    async def herramientas(self) -> list[str]:
        return [h.name for h in await self._abierto().list_tools()]

    async def consultar_catalogo(self, mesa: str = "TI") -> list[CategoriaCatalogo]:
        entrada = EntradaConsultarCatalogo(mesa=mesa)  # M8: se valida aqui, antes de salir a la red
        resultado = await self._abierto().call_tool("consultar_catalogo", entrada.model_dump())
        return [CategoriaCatalogo.model_validate(fila) for fila in resultado.structured_content["result"]]
