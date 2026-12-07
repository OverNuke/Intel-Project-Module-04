"""Llama a elegir_mesa con el entorno real. Muestra solo las lineas que devuelve y el esquema de MESA_URL."""
import os
from urllib.parse import urlparse

from ariadna.composicion import elegir_mesa

url = urlparse(os.environ.get("MESA_URL", ""))
local = (url.hostname or "") in ("localhost", "127.0.0.1", "::1")
print("MESA_URL esquema:", url.scheme or "(vacio)", "| host local:", "si" if local else "no")

try:
    eleccion = elegir_mesa(os.environ, empresa_id=os.environ["MESA_EMPRESA_ID"])
except Exception as exc:  # solo la clase
    print("ERROR:", type(exc).__name__)
    raise SystemExit(1)

for linea in eleccion.lineas:
    print(linea)
print("en_linea:", eleccion.en_linea)
