"""Corre la consola (`ariadna.consola.main`) y cuenta las llamadas de generación por modelo (script de un solo uso).

    cd backend && PYTHONUTF8=1 uv run --env-file .env python ../diseno/evidencia/sesion_consola_con_conteo.py \\
        --guion ../diseno/evidencia/sesion-consola.txt --carpeta <carpeta temporal fuera del repo>

La sesión sale por stdout, igual que con `python -m ariadna.consola`. El conteo sale por STDERR, una línea por modelo:
cuántas llamadas se intentaron y cuántas terminaron con error. No toca el código de producto: envuelve
`ChatGoogleGenerativeAI._generate` solo dentro de este proceso. No imprime textos de mensajes, llaves ni excepciones.
"""

import sys
from collections import Counter

from langchain_google_genai import ChatGoogleGenerativeAI

from ariadna import consola

intentos: Counter[str] = Counter()
errores: Counter[str] = Counter()
_original = ChatGoogleGenerativeAI._generate


def _contado(self, *args, **kwargs):  # noqa: ANN001, ANN002, ANN003, ANN202
    modelo = str(getattr(self, "model", "?")).removeprefix("models/")
    intentos[modelo] += 1
    try:
        return _original(self, *args, **kwargs)
    except Exception:
        errores[modelo] += 1
        raise


ChatGoogleGenerativeAI._generate = _contado  # type: ignore[method-assign]

codigo = consola.main(sys.argv[1:])

for modelo in sorted(intentos):
    print(f"CONTEO {modelo}: {intentos[modelo]} llamada(s), {errores[modelo]} con error", file=sys.stderr)
if not intentos:
    print("CONTEO: ninguna llamada al modelo", file=sys.stderr)
raise SystemExit(codigo)
