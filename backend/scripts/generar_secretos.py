"""Genera MESA_TOKEN y las claves de las cuentas de ejemplo (ARIADNA_CLAVE_*) y las escribe en el .env, sin mostrarlas.

    cd backend
    uv run python -m scripts.generar_secretos           # llena solo los que esten vacios o falten
    uv run python -m scripts.generar_secretos --rotar   # reemplaza todos

Se genera UNA vez y se guarda: el servidor `mesa` y Ariadna son dos procesos que deben leer el MISMO token, por
eso no se genera al arrancar. Despues de rotar hay que reiniciar los dos. Las claves de Ana (usuario), Luis (TI) y
Sara (supervisor) se consultan abriendo el .env: son las claves INICIALES de las cuentas de ejemplo. La base solo
guarda su hash; al reiniciar con otra clave, la API actualiza el hash y cierra las sesiones de esa cuenta (spec 007).

De este script solo salen nombres de variables, nunca valores. Ante cualquier duda no escribe nada.
"""

import argparse
import os
import re
import secrets
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parents[1] / ".env"
# Nombre -> bytes al azar. `token_urlsafe` solo usa letras, numeros, - y _: no necesita comillas en el .env.
SECRETOS = {"MESA_TOKEN": 32, "ARIADNA_CLAVE_USUARIO": 32, "ARIADNA_CLAVE_TI": 32, "ARIADNA_CLAVE_SUPERVISOR": 32}
_MARCA_DE_ORDEN = b"\xef\xbb\xbf"  # la que a veces agrega el Bloc de notas
# Despues del `=`: nada, comillas vacias (o solo con espacios) o solo un comentario.
_VACIO = re.compile(r"""\s*(?:"\s*"|'\s*')?(?:\s+#.*)?\s*""")
# El comentario del final: un `#` con espacio antes que no este dentro de comillas. Se prueban primero las comillas.
_COMENTARIO = re.compile(r"""(?:\s*"(?:\\.|[^"\\])*"|\s*'[^']*'|.*?)(?P<comentario>[ \t]+#.*?)?[ \t]*""")


class NoSePuede(Exception):
    """El mensaje nombra archivos o variables, nunca valores."""


def _definicion(nombre: str) -> re.Pattern[str]:
    return re.compile(rf"(?P<antes>\s*(?:export\s+)?){nombre}\s*=(?P<resto>.*)")


def completar(texto: str, *, rotar: bool) -> tuple[str, dict[str, str]]:
    """Devuelve el texto nuevo y, por variable, que se hizo. El resto de las lineas no se toca."""
    salto = "\r\n" if "\r\n" in texto else "\n"
    lineas = texto.split("\n")  # cada linea conserva su "\r" si lo tenia
    hecho: dict[str, str] = {}
    faltan: list[str] = []

    for nombre, largo in SECRETOS.items():
        patron = _definicion(nombre)
        donde = [(i, m) for i, linea in enumerate(lineas) if (m := patron.fullmatch(linea.removesuffix("\r")))]
        if len(donde) > 1:
            raise NoSePuede(f"{nombre} aparece más de una vez: deja una sola línea y vuelve a ejecutar")
        if not donde:
            faltan.append(f"{nombre}={secrets.token_urlsafe(largo)}")
            hecho[nombre] = "generado (no estaba: se agregó al final)"
            continue
        i, encontrada = donde[0]
        vacio = _VACIO.fullmatch(encontrada["resto"]) is not None
        if not vacio and not rotar:
            hecho[nombre] = "ya tenía valor, sin cambios (usa --rotar para reemplazarlo)"
            continue
        retorno = "\r" if lineas[i].endswith("\r") else ""
        final = _COMENTARIO.fullmatch(encontrada["resto"])
        comentario = (final["comentario"] or "") if final else ""
        lineas[i] = f"{encontrada['antes']}{nombre}={secrets.token_urlsafe(largo)}{comentario}{retorno}"
        hecho[nombre] = "generado" if vacio else "reemplazado"

    nuevo = "\n".join(lineas)
    if faltan:
        if nuevo and not nuevo.endswith("\n"):
            nuevo += salto
        nuevo += "".join(linea + salto for linea in faltan)
    return nuevo, hecho


def _escribir(ruta: Path, contenido: bytes) -> None:
    """Todo o nada: se escribe a un temporal al lado (`.env.*`, ignorado por git) y se cambia de nombre.

    `fsync` obliga a que el contenido llegue al disco ANTES del cambio de nombre: sin el, un corte de luz podria
    dejar el .env vacio, con las demas llaves perdidas.
    """
    descriptor, temporal = tempfile.mkstemp(dir=ruta.parent, prefix=".env.", suffix=".tmp")
    try:
        with os.fdopen(descriptor, "wb") as salida:
            salida.write(contenido)
            salida.flush()  # de Python al sistema operativo
            os.fsync(salida.fileno())  # del sistema operativo al disco
        os.replace(temporal, ruta)
    finally:
        Path(temporal).unlink(missing_ok=True)  # si el cambio de nombre se hizo, ya no existe


def generar(ruta: Path, *, rotar: bool) -> dict[str, str]:
    if ruta.name.endswith(".example"):
        raise NoSePuede("no se escriben secretos en un archivo .example: ese sí se sube a git")
    if not ruta.is_file():
        raise NoSePuede(f"{ruta} no existe: créalo a partir de .env.example")
    crudo = ruta.read_bytes()
    marca = _MARCA_DE_ORDEN if crudo.startswith(_MARCA_DE_ORDEN) else b""
    try:
        texto = crudo[len(marca):].decode("utf-8")
    except UnicodeDecodeError:
        raise NoSePuede(f"{ruta.name} no está en UTF-8: guárdalo en UTF-8 y vuelve a ejecutar") from None
    nuevo, hecho = completar(texto, rotar=rotar)
    if nuevo != texto:
        _escribir(ruta, marca + nuevo.encode("utf-8"))
    return hecho


def main(argv: Sequence[str] | None = None) -> int:
    analizador = argparse.ArgumentParser(
        prog="python -m scripts.generar_secretos",
        description="Genera MESA_TOKEN y ARIADNA_CLAVE_* en el .env sin mostrarlos.",
    )
    analizador.add_argument("--archivo", type=Path, default=ARCHIVO, help="por omisión, backend/.env")
    analizador.add_argument("--rotar", action="store_true", help="reemplazar los valores que ya existan")
    argumentos = analizador.parse_args(argv)
    for salida in (sys.stdout, sys.stderr):
        if hasattr(salida, "reconfigure"):
            salida.reconfigure(errors="replace")  # una consola antigua de Windows no debe romperlo por un acento
    try:
        hecho = generar(argumentos.archivo, rotar=argumentos.rotar)
    except NoSePuede as problema:
        print(f"No se cambió nada: {problema}", file=sys.stderr)
        return 2
    except OSError as problema:
        print(f"No se cambió nada: no se pudo leer o escribir ({type(problema).__name__})", file=sys.stderr)
        return 2
    for nombre, que in hecho.items():
        print(f"{nombre}: {que}")
    if any(que.startswith(("generado", "reemplazado")) for que in hecho.values()):
        print("Reinicia el servidor mesa y la API para que lean los valores nuevos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
