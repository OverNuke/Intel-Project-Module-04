"""Comprueba en un navegador que la CSP del servidor no rompe el frontend compilado (spec 006 §9).

    cd backend && uv run python ../diseno/evidencia/api_csp.py <salida.txt>

Necesita `frontend/dist` y `frontend/node_modules` (Playwright). Si falta el navegador de la version de Playwright,
define CHROMIUM_EXE con uno ya instalado. Agentes simulados, datos en una carpeta temporal, clave aleatoria que no
se escribe.
"""

import os
import secrets
import socket
import subprocess
import sys
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path

import uvicorn

from ariadna.api import crear_app

ESTE = Path(__file__).resolve()
DIST = ESTE.parents[2] / "frontend" / "dist"


def main(destino: Path) -> int:
    usuario, clave = "aprobador-csp", secrets.token_urlsafe(24)
    entorno = {"ARIADNA_AGENTES": "simulados", "MESA_APROBADOR_USUARIO": usuario, "MESA_APROBADOR_CLAVE": clave}
    with tempfile.TemporaryDirectory() as temporal:
        app = crear_app(entorno, carpeta=Path(temporal), dist=DIST, escribir=lambda _: None)
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            puerto = s.getsockname()[1]
        servidor = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=puerto, log_level="critical"))
        hilo = threading.Thread(target=servidor.run, daemon=True)
        hilo.start()
        while not servidor.started:
            time.sleep(0.05)
        hecho = subprocess.run(
            ["node", str(ESTE.with_suffix(".cjs")), f"http://127.0.0.1:{puerto}"],
            env={**os.environ, "U": usuario, "P": clave}, capture_output=True, check=False,
        )
        servidor.should_exit = True
        hilo.join(10)
    salida = (
        f"CSP del servidor sobre frontend/dist en Chromium, {datetime.now():%Y-%m-%d %H:%M}.\n"
        "El frontend de esta rama usa su API simulada: esto NO prueba la integracion con la API.\n\n"
        + (hecho.stdout + hecho.stderr).decode("utf-8", errors="replace").replace("\r\n", "\n")
        + f"\nCodigo de salida: {hecho.returncode}\n"
    )
    destino.write_bytes(salida.encode("utf-8"))
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(salida)
    return hecho.returncode


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]).resolve()))
