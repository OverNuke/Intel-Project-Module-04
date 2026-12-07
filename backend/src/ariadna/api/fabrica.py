"""`crear_app`: lee el entorno, arma la aplicacion y devuelve la app para `uvicorn --factory` (spec 006 §10).

Comprueba las credenciales ANTES de abrir nada. Los mensajes nombran variables, nunca sus valores.
"""

import os
import sys
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from fastapi import FastAPI

from ariadna.agentes.simulados import AgenteDeDiagnostico
from ariadna.api.acceso import leer_credenciales
from ariadna.api.app import CONTACTO_SINTETICO, construir_app
from ariadna.api.estaticos import listar_dist
from ariadna.composicion import ConfiguracionDeEntorno, crear_aplicacion
from ariadna.consola import Salida
from ariadna.grafo.puertos import Agentes, ConjuntoAgentes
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
) -> FastAPI:
    entorno = os.environ if entorno is None else entorno
    escribir = escribir or Salida(sys.stdout, entorno).escribir
    credenciales = leer_credenciales(entorno)
    modo = (entorno.get("ARIADNA_AGENTES") or "").strip().lower() or "gemini"
    if modo not in MODOS:
        raise ConfiguracionDeEntorno("ARIADNA_AGENTES debe ser gemini o simulados")
    contacto = (entorno.get("ARIADNA_CONTACTO_SOLICITANTE") or "").strip() or CONTACTO_SINTETICO
    carpeta = carpeta or CARPETA

    if modo == "simulados":
        escribir(AVISO_SIMULADOS)
        real = crear_aplicacion(entorno, carpeta, agentes=_agentes_simulados(), festivos=FestivosSimulados([]))
    else:
        real = crear_aplicacion(entorno, carpeta)

    for linea in real.informe:
        escribir(f"  {linea}")
    dist = dist or DIST
    if not listar_dist(dist):
        escribir("  frontend/dist no existe: se sirve solo la API (compila con `npm run build` en frontend/).")
    else:
        escribir("  frontend: compilado servido en / (los cambios necesitan reiniciar)")
    return construir_app(
        real.ctx, credenciales=credenciales, contacto=contacto, agentes=modo, dist=dist, al_cerrar=real.cerrar,
        anotar=Salida(sys.stderr, entorno).escribir,
    )
