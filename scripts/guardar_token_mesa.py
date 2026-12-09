"""Guarda MESA_TOKEN de `backend/.env` como una version nueva del secreto de Cloud Run, sin pasar por PowerShell.

Uso (desde la raiz del repositorio):
    uv run --no-project python scripts/guardar_token_mesa.py --proyecto ID_DEL_PROYECTO

Por que existe: PowerShell 5.1 puede anteponer una marca BOM (U+FEFF) al texto que canaliza a un programa externo.
`str.strip()` no la quita, asi que el servidor `mesa` esperaba "\\ufeff" + token y rechazaba el token correcto con 401.
Aqui el token viaja como bytes UTF-8 exactos por la entrada estandar de `gcloud`: sin BOM, sin salto de linea y nunca
en la linea de comandos. Despues se lee la version guardada y se compara; el token no se imprime.

Solo usa la biblioteca estandar. Codigos de salida: 0 guardado y coincide, 1 guardado pero no coincide o gcloud fallo,
2 falta el token en el .env, hay dos distintos o no se encontro gcloud (no se llama a gcloud).
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ENV_POR_DEFECTO = RAIZ / "backend" / ".env"
SECRETO_POR_DEFECTO = "mesa-token"
_LINEA = re.compile(r"^\s*(?:export\s+)?MESA_TOKEN\s*=(.*)$")


def leer_token(texto: str) -> str:
    """El valor de MESA_TOKEN en un texto tipo .env. Si hay varias lineas, deben valer lo mismo."""
    valores: set[str] = set()
    for linea in texto.lstrip("﻿").splitlines():
        coincidencia = _LINEA.match(linea)
        if coincidencia:
            valor = coincidencia[1].strip()
            if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
                valor = valor[1:-1]
            valores.add(valor.strip())
    valores.discard("")
    if not valores:
        raise ValueError("falta MESA_TOKEN en el .env (o esta vacio)")
    if len(valores) > 1:
        raise ValueError("el .env tiene varias lineas MESA_TOKEN con valores distintos: deja una sola")
    return valores.pop()


def localizar_gcloud() -> str | None:
    encontrado = shutil.which("gcloud") or shutil.which("gcloud.cmd")
    if encontrado:
        return encontrado
    local = os.environ.get("LOCALAPPDATA")
    candidato = Path(local) / "Google" / "Cloud SDK" / "google-cloud-sdk" / "bin" / "gcloud.cmd" if local else None
    return str(candidato) if candidato and candidato.is_file() else None


def guardar_token(
    token: str, proyecto: str, secreto: str, ejecutar: Callable = subprocess.run, gcloud: str = "gcloud"
) -> bool:
    """Agrega una version con el token exacto y devuelve True si lo que quedo guardado es identico."""
    entorno = {**os.environ, "PYTHONIOENCODING": "utf-8"}  # gcloud imprime con la codificacion de la consola
    agregar = ejecutar(
        [gcloud, "secrets", "versions", "add", secreto, "--data-file=-", f"--project={proyecto}"],
        input=token.encode("utf-8"), capture_output=True, env=entorno,
    )
    if agregar.returncode != 0:
        detalle = (agregar.stderr or b"").decode("utf-8", "replace").strip()[-400:]
        raise RuntimeError(f"gcloud no pudo agregar la version (codigo {agregar.returncode}): {detalle}")
    leido = ejecutar(
        [gcloud, "secrets", "versions", "access", "latest", f"--secret={secreto}", f"--project={proyecto}"],
        capture_output=True, env=entorno,
    )
    if leido.returncode != 0:
        detalle = (leido.stderr or b"").decode("utf-8", "replace").strip()[-400:]
        raise RuntimeError(f"la version se agrego, pero gcloud no pudo leerla (codigo {leido.returncode}): {detalle}")
    guardado = (leido.stdout or b"").decode("utf-8", "replace").strip("\r\n")
    return guardado == token


def main(argv: Sequence[str] | None = None, ejecutar: Callable = subprocess.run) -> int:
    analizador = argparse.ArgumentParser(description="Guarda MESA_TOKEN del .env como version del secreto de Cloud Run.")
    analizador.add_argument("--proyecto", required=True, help="ID del proyecto de Google Cloud")
    analizador.add_argument("--secreto", default=SECRETO_POR_DEFECTO, help=f"nombre del secreto ({SECRETO_POR_DEFECTO})")
    analizador.add_argument("--env", type=Path, default=ENV_POR_DEFECTO, help="archivo .env (backend/.env)")
    argumentos = analizador.parse_args(argv)

    try:
        token = leer_token(argumentos.env.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        print(f"no se guardo nada: {error}", file=sys.stderr)
        return 2
    gcloud = localizar_gcloud()
    if gcloud is None:
        print("no se guardo nada: no encuentro gcloud (abre una terminal nueva o instala Google Cloud CLI)", file=sys.stderr)
        return 2

    print(f"token: {len(token)} caracteres, no se muestra")
    try:
        coincide = guardar_token(token, argumentos.proyecto, argumentos.secreto, ejecutar, gcloud)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    print(f"version guardada en {argumentos.secreto}; coincide: {'si' if coincide else 'NO'}")
    return 0 if coincide else 1


if __name__ == "__main__":
    raise SystemExit(main())
