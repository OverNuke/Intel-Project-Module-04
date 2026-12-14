"""`crear_app`: lee el entorno, arma la aplicacion y devuelve la app para `uvicorn --factory` (spec 006 §10).

Comprueba las claves iniciales de las cuentas ANTES de abrir nada. Los mensajes nombran variables, nunca sus valores.
"""

import os
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from fastapi import FastAPI

from ariadna.agentes.simulados import AgenteDeDiagnostico
from ariadna.api.acceso import leer_claves, leer_saltos_de_proxy
from ariadna.api.app import CONTACTO_SINTETICO, construir_app
from ariadna.api.estaticos import listar_dist
from ariadna.aplicacion.acceso import Acceso, ParametrosScrypt
from ariadna.composicion import ConfiguracionDeEntorno, crear_aplicacion
from ariadna.consola import Salida
from ariadna.grafo.puertos import Agentes, ConjuntoAgentes
from ariadna.infraestructura.acceso_db import AccesoDB
from ariadna.infraestructura.festivos_simulados import FestivosSimulados

MODOS = ("gemini", "simulados")
CARPETA = Path("estado-api")  # relativa a donde se arranca (backend/); *.db no se sube a git
DIST = Path(__file__).resolve().parents[4] / "frontend" / "dist"
AVISO_SIMULADOS = (
    "*** AVISO: ARIADNA_AGENTES=simulados. Respuestas FIJAS, sin Gemini, sin mesa MCP y sin festivos. "
    "Solo para pruebas de carga y diagnóstico. ***"
)


def _agentes_simulados() -> ConjuntoAgentes:
    nombres = ("enrutador", "validador", "clasificador", "redactor")
    grupo = Agentes(**{nombre: AgenteDeDiagnostico(nombre) for nombre in nombres})
    return ConjuntoAgentes(principal=grupo, respaldo=grupo)


def crear_app(
    entorno: Mapping[str, str] | None = None,
    *,
    carpeta: Path | None = None,
    dist: Path | None = None,
    escribir: Callable[[str], Any] | None = None,
    costo_de_clave: ParametrosScrypt | None = None,
) -> FastAPI:
    entorno = os.environ if entorno is None else entorno
    escribir = escribir or Salida(sys.stdout, entorno).escribir
    claves = leer_claves(entorno)
    saltos_de_proxy = leer_saltos_de_proxy(entorno)  # antes de abrir nada, como las claves
    modo = (entorno.get("ARIADNA_AGENTES") or "").strip().lower() or "gemini"
    if modo not in MODOS:
        raise ConfiguracionDeEntorno("ARIADNA_AGENTES debe ser gemini o simulados")
    contacto = (entorno.get("ARIADNA_CONTACTO_SOLICITANTE") or "").strip() or CONTACTO_SINTETICO
    carpeta = carpeta or CARPETA
    anotar = Salida(sys.stderr, entorno).escribir

    if modo == "simulados":
        escribir(AVISO_SIMULADOS)
        real = crear_aplicacion(
            entorno, carpeta, agentes=_agentes_simulados(), festivos=FestivosSimulados([]), anotar=anotar
        )
    else:
        real = crear_aplicacion(entorno, carpeta, anotar=anotar)

    # Las cuentas de ejemplo se (re)crean en cada arranque: con disco que no persiste (Cloud Run) siguen existiendo.
    acceso = Acceso(AccesoDB(carpeta / "acceso.db"), reloj=real.ctx.reloj, costo=costo_de_clave)
    acceso.sembrar(claves, empresa_id=real.ctx.config.empresa_id)
    for linea in real.informe:
        escribir(f"  {linea}")
    dist = dist or DIST
    if not listar_dist(dist):
        escribir("  frontend/dist no existe: se sirve solo la API (compila con `npm run build` en frontend/).")
    else:
        escribir("  frontend: compilado servido en / (los cambios necesitan reiniciar)")

    def cerrar() -> None:
        real.cerrar()
        acceso.cerrar_base()

    return construir_app(
        real.ctx, acceso=acceso, contacto=contacto, agentes=modo, dist=dist, al_cerrar=cerrar,
        anotar=anotar, saltos_de_proxy=saltos_de_proxy,
    )
