"""API HTTP de Ariadna (spec 006). Solo traduce HTTP: las reglas viven en `aplicacion/` y `grafo/`.

    cd backend
    uv run --env-file .env uvicorn ariadna.api:crear_app --factory --host 0.0.0.0 --port 8080
"""

from ariadna.api.fabrica import crear_app

__all__ = ["crear_app"]
