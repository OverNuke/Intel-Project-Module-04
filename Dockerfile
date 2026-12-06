# Servidor MCP `mesa` (solo lectura, datos sinteticos) para Cloud Run.
# Contexto de construccion: la raiz del repo. Imagen minima: no lleva langgraph, langchain ni pruebas.
FROM python:3.13-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/backend:/app/backend/src \
    MESA_HOST=0.0.0.0

WORKDIR /app/backend

# Versiones fijas: se usan como restricciones las de backend/requirements.txt (sin la linea editable "-e .").
COPY backend/requirements.txt /tmp/requirements.txt
RUN grep -v '^-e' /tmp/requirements.txt > /tmp/restricciones.txt \
    && pip install -c /tmp/restricciones.txt fastmcp==4.2.6 pydantic tzdata

# Solo lo que `mesa` necesita. No se copia ningun otro CSV de datos/.
COPY backend/mcp_mesa ./mcp_mesa
COPY backend/src/ariadna ./src/ariadna
COPY backend/datos/catalogo_servicios.csv ./datos/catalogo_servicios.csv

RUN useradd --no-create-home --uid 10001 mesa
USER mesa

# Cloud Run entrega PORT; MESA_TOKEN y MESA_EMPRESA_ID llegan como variables del servicio.
CMD ["python", "-m", "mcp_mesa", "--http"]
