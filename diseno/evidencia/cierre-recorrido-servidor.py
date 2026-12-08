"""Levanta la API real con agentes simulados y un estado temporal fuera del repositorio."""
import os, sys
from pathlib import Path

import uvicorn

from ariadna.api import crear_app

app = crear_app(dict(os.environ), carpeta=Path(sys.argv[1]))
uvicorn.run(app, host="127.0.0.1", port=8099, log_level="warning")
