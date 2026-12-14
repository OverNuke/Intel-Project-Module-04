"""Las cifras agregadas de la empresa del servicio (SDD 016, FR-55). Nunca solicitudes una por una."""

from typing import Any

from ariadna.aplicacion.contexto import Contexto
from ariadna.dominio.metricas import resumir


def resumen(ctx: Contexto) -> dict[str, Any]:
    datos = ctx.registro.resumen_de_medicion(ctx.config.empresa_id)
    return resumir(datos["filas"], datos["fuentes"])
