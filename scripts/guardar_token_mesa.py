"""Guarda variables de `backend/.env` como versiones de secretos de Cloud Run, sin pasar por PowerShell.

Uso (desde la raiz del repositorio):
    uv run --no-project python scripts/guardar_token_mesa.py --proyecto ID_DEL_PROYECTO
    uv run --no-project python scripts/guardar_token_mesa.py --proyecto ID --secreto ariadna-clave-ti=ARIADNA_CLAVE_TI --secreto ...

Cada `--secreto NOMBRE=VARIABLE` guarda el valor de VARIABLE (del .env) en el secreto NOMBRE; sin `=`, la variable es
MESA_TOKEN. Sin `--secreto` se guarda `mesa-token=MESA_TOKEN`. Si el secreto no existe, se crea.

Por que existe: PowerShell 5.1 puede anteponer una marca BOM (U+FEFF) al texto que canaliza a un programa externo.
`str.strip()` no la quita, asi que el servidor `mesa` esperaba "\\ufeff" + token y rechazaba el token correcto con 401.
Aqui el valor viaja como bytes UTF-8 exactos por la entrada estandar de `gcloud`: sin BOM, sin salto de linea y nunca
en la linea de comandos. Despues se lee la version guardada y se compara; si no coincide, se desactiva la version que
se acaba de crear. Ningun valor se imprime.

Solo usa la biblioteca estandar. Codigos de salida: 0 todo guardado y coincide, 1 algo no coincide o gcloud fallo,
2 falta una variable en el .env, hay dos valores distintos, un par `--secreto` no es valido o no se encontro gcloud
(en ese caso no se llama a gcloud).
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
VARIABLE_POR_DEFECTO = "MESA_TOKEN"
SECRETO_POR_DEFECTO = "mesa-token"
_NOMBRE_SECRETO = re.compile(r"[A-Za-z0-9_-]{1,255}")
_NOMBRE_VARIABLE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_VERSION_CREADA = re.compile(rb"[Vv]ersion \[(\d+)\]")


def leer_token(texto: str, variable: str = VARIABLE_POR_DEFECTO) -> str:
    """El valor de `variable` en un texto tipo .env. Si hay varias lineas, deben valer lo mismo."""
    linea = re.compile(rf"^\s*(?:export\s+)?{re.escape(variable)}\s*=(.*)$")
    valores: set[str] = set()
    for fila in texto.lstrip("\ufeff").splitlines():
        coincidencia = linea.match(fila)
        if coincidencia:
            valor = coincidencia[1].strip()
            if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
                valor = valor[1:-1]
            valores.add(valor.strip())
    valores.discard("")
    if not valores:
        raise ValueError(f"falta {variable} en el .env (o esta vacio)")
    if len(valores) > 1:
        raise ValueError(f"el .env tiene varias lineas {variable} con valores distintos: deja una sola")
    return valores.pop()


def localizar_gcloud() -> str | None:
    encontrado = shutil.which("gcloud") or shutil.which("gcloud.cmd")
    if encontrado:
        return encontrado
    local = os.environ.get("LOCALAPPDATA")
    candidato = Path(local) / "Google" / "Cloud SDK" / "google-cloud-sdk" / "bin" / "gcloud.cmd" if local else None
    return str(candidato) if candidato and candidato.is_file() else None


def _entorno() -> dict[str, str]:
    return {**os.environ, "PYTHONIOENCODING": "utf-8"}  # gcloud imprime con la codificacion de la consola


def _cola(salida: bytes | None) -> str:
    return (salida or b"").decode("utf-8", "replace").strip()[-400:]


def asegurar_secreto(proyecto: str, secreto: str, ejecutar: Callable = subprocess.run, gcloud: str = "gcloud") -> bool:
    """Crea el secreto si no existe. Devuelve True si lo creo."""
    existe = ejecutar([gcloud, "secrets", "describe", secreto, f"--project={proyecto}"], capture_output=True, env=_entorno())
    if existe.returncode == 0:
        return False
    creado = ejecutar(
        [gcloud, "secrets", "create", secreto, "--replication-policy=automatic", f"--project={proyecto}"],
        capture_output=True, env=_entorno(),
    )
    if creado.returncode != 0:
        raise RuntimeError(f"gcloud no pudo crear el secreto {secreto} (codigo {creado.returncode}): {_cola(creado.stderr)}")
    return True


def guardar_token(
    token: str, proyecto: str, secreto: str, ejecutar: Callable = subprocess.run, gcloud: str = "gcloud",
    avisar: Callable[[str], None] = lambda _: None,
) -> bool:
    """Agrega una version con el valor exacto y devuelve True si lo que quedo guardado es identico.

    Si no coincide, desactiva la version recien creada: asi `latest` no se queda apuntando a un valor malo.
    """
    agregar = ejecutar(
        [gcloud, "secrets", "versions", "add", secreto, "--data-file=-", f"--project={proyecto}"],
        input=token.encode("utf-8"), capture_output=True, env=_entorno(),
    )
    if agregar.returncode != 0:
        raise RuntimeError(f"gcloud no pudo agregar la version (codigo {agregar.returncode}): {_cola(agregar.stderr)}")
    leido = ejecutar(
        [gcloud, "secrets", "versions", "access", "latest", f"--secret={secreto}", f"--project={proyecto}"],
        capture_output=True, env=_entorno(),
    )
    if leido.returncode != 0:
        raise RuntimeError(f"la version se agrego, pero gcloud no pudo leerla (codigo {leido.returncode}): {_cola(leido.stderr)}")
    if (leido.stdout or b"").decode("utf-8", "replace").strip("\r\n") == token:
        return True
    numero = _VERSION_CREADA.search((agregar.stderr or b"") + (agregar.stdout or b""))
    if numero is None:
        avisar("la version nueva no coincide y no pude saber su numero: revisala en la consola")
        return False
    version = numero[1].decode()
    desactivada = ejecutar(
        [gcloud, "secrets", "versions", "disable", version, f"--secret={secreto}", f"--project={proyecto}"],
        capture_output=True, env=_entorno(),
    )
    avisar(f"la version {version} no coincidia y " + ("se desactivo" if desactivada.returncode == 0 else "NO se pudo desactivar: hazlo a mano"))
    return False


def _par(texto: str) -> tuple[str, str]:
    nombre, separador, variable = texto.partition("=")
    variable = variable if separador else VARIABLE_POR_DEFECTO
    if not _NOMBRE_SECRETO.fullmatch(nombre) or not _NOMBRE_VARIABLE.fullmatch(variable):
        raise ValueError(f"par no valido: {texto!r} (usa NOMBRE=VARIABLE)")
    return nombre, variable


def main(argv: Sequence[str] | None = None, ejecutar: Callable = subprocess.run) -> int:
    analizador = argparse.ArgumentParser(description="Guarda variables del .env como versiones de secretos de Cloud Run.")
    analizador.add_argument("--proyecto", required=True, help="ID del proyecto de Google Cloud")
    analizador.add_argument("--secreto", action="append", metavar="NOMBRE[=VARIABLE]",
                            help=f"secreto y variable del .env; se puede repetir (por omision {SECRETO_POR_DEFECTO}={VARIABLE_POR_DEFECTO})")
    analizador.add_argument("--env", type=Path, default=ENV_POR_DEFECTO, help="archivo .env (backend/.env)")
    argumentos = analizador.parse_args(argv)

    try:
        pares = [_par(p) for p in (argumentos.secreto or [f"{SECRETO_POR_DEFECTO}={VARIABLE_POR_DEFECTO}"])]
        texto = argumentos.env.read_text(encoding="utf-8-sig")
        valores = [leer_token(texto, variable) for _, variable in pares]  # todo se lee ANTES de llamar a gcloud
    except (OSError, ValueError) as error:
        print(f"no se guardo nada: {error}", file=sys.stderr)
        return 2
    gcloud = localizar_gcloud()
    if gcloud is None:
        print("no se guardo nada: no encuentro gcloud (abre una terminal nueva o instala Google Cloud CLI)", file=sys.stderr)
        return 2

    fallos = 0
    for (secreto, variable), valor in zip(pares, valores, strict=True):
        print(f"{variable} -> {secreto}: {len(valor)} caracteres, no se muestra")
        try:
            if asegurar_secreto(argumentos.proyecto, secreto, ejecutar, gcloud):
                print(f"secreto {secreto} creado")
            coincide = guardar_token(valor, argumentos.proyecto, secreto, ejecutar, gcloud, avisar=print)
        except RuntimeError as error:
            print(error, file=sys.stderr)
            fallos += 1
            continue
        print(f"version guardada en {secreto}; coincide: {'si' if coincide else 'NO'}")
        fallos += 0 if coincide else 1
    return 1 if fallos else 0


if __name__ == "__main__":
    raise SystemExit(main())
