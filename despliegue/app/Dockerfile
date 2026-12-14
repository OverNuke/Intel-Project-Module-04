# Ariadna completa (API + web compilada) para Cloud Run. Contexto de construccion: la raiz del repo.
#   docker build --platform linux/amd64 --provenance=false -f despliegue/app/Dockerfile -t IMAGEN .
# El .dockerignore de esta imagen es despliegue/app/Dockerfile.dockerignore (lista permitida). El Dockerfile de la raiz
# es solo del servidor `mesa`.

# --- Etapa 1: compilar la web (frontend/dist). `npm run build` tambien revisa los tipos.
FROM node:22-slim AS web
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- Etapa 2: el backend y la web ya compilada. La API sirve /app/frontend/dist en "/" (api/fabrica.py: DIST).
FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app/backend:/app/backend/src

WORKDIR /app/backend

# Versiones fijas de backend/requirements.txt, sin la linea editable "-e .": el paquete se usa por PYTHONPATH.
COPY backend/requirements.txt /tmp/requirements.txt
RUN grep -v '^-e' /tmp/requirements.txt > /tmp/requisitos.txt && pip install -r /tmp/requisitos.txt

COPY backend/src ./src
COPY backend/mcp_mesa ./mcp_mesa
COPY backend/datos ./datos
COPY --from=web /app/frontend/dist /app/frontend/dist

# Sin privilegios. El estado (SQLite) vive en estado-api/, en el disco del contenedor: se pierde al dormirse el servicio.
RUN useradd --no-create-home --uid 10001 ariadna \
    && mkdir estado-api \
    && chown ariadna estado-api
USER ariadna

# Cloud Run entrega PORT y termina el TLS: --proxy-headers hace que la cookie de sesion lleve `Secure`. Con
# --forwarded-allow-ips='*' uvicorn toma la PRIMERA entrada de X-Forwarded-For, y esa la escribe el cliente; por eso el
# limite de intentos no usa `client` sino la ultima entrada (la que agrega Cloud Run): ARIADNA_PROXY_SALTOS=1.
# Las claves, GOOGLE_API_KEY y MESA_TOKEN llegan como secretos del servicio, no en la imagen.
ENV ARIADNA_PROXY_SALTOS=1
CMD ["sh", "-c", "exec uvicorn ariadna.api:crear_app --factory --host 0.0.0.0 --port ${PORT:-8080} --proxy-headers --forwarded-allow-ips='*'"]
