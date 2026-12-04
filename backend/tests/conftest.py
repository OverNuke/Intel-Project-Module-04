"""Lectura de las semillas CSV para las pruebas. El dominio nunca lee archivos."""

import csv
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

# Se fijan al importar el conftest, antes de que cualquier prueba importe langgraph.
# Asignar (no setdefault): aunque el entorno diga otra cosa, las pruebas no usan la red (NFR-12).
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
os.environ["LANGGRAPH_STRICT_MSGPACK"] = "true"

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"


def _leer_csv(nombre: str) -> list[dict[str, str]]:
    # utf-8-sig tolera un BOM si alguien guarda el archivo desde Excel.
    with (DATOS / nombre).open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo))


@pytest.fixture(scope="session")
def leer_csv():
    return _leer_csv


# --- El servidor `mesa` por HTTP, en otro proceso (lo usan test_mesa_servidor y test_cliente_mesa)

TOKEN_DE_PRUEBA = "token-sintetico-de-prueba-9f3a"  # sintetico: no es el de ningun entorno


def _puerto_libre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _esperar_puerto(puerto: int, proceso: subprocess.Popen, segundos: float = 30.0) -> None:
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        if proceso.poll() is not None:
            raise AssertionError(f"el servidor termino antes de abrir el puerto (codigo {proceso.returncode})")
        try:
            socket.create_connection(("127.0.0.1", puerto), timeout=0.5).close()
            return
        except OSError:
            time.sleep(0.2)
    raise AssertionError("el servidor no abrio el puerto a tiempo")


@pytest.fixture(scope="session")
def servidor_http(tmp_path_factory):
    """`python -m mcp_mesa --http` en un puerto libre. Un 401 solo cuenta si lo devuelve el servidor real."""
    carpeta = tmp_path_factory.mktemp("mesa_http")
    puerto = _puerto_libre()
    salida = carpeta / "salida.log"
    entorno = {**os.environ, "MESA_TOKEN": TOKEN_DE_PRUEBA, "MESA_EMPRESA_ID": "ALFA", "PYTHONIOENCODING": "utf-8"}
    with salida.open("wb") as registro:
        proceso = subprocess.Popen(
            [sys.executable, "-m", "mcp_mesa", "--http", "--port", str(puerto)],
            cwd=RAIZ, env=entorno, stdout=registro, stderr=subprocess.STDOUT,
        )
        try:
            _esperar_puerto(puerto, proceso)
            yield {"url": f"http://127.0.0.1:{puerto}/mcp", "salida": salida, "token": TOKEN_DE_PRUEBA}
        finally:
            proceso.terminate()
            try:
                proceso.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proceso.kill()
                proceso.wait()
