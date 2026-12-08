"""El frontend compilado (`frontend/dist`) desde el mismo servidor (spec 006 §9).

Solo se sirven los archivos listados al arrancar: una ruta que no esta en el diccionario no toca el disco, asi que
no hay recorridos de directorio posibles.
"""

from pathlib import Path

INDICE = "index.html"
# Fijos a proposito: en Windows el registro puede decir que un .js es texto plano y, con `nosniff`, no se ejecuta.
TIPOS = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".ico": "image/x-icon",
    ".woff2": "font/woff2",
}
PAGINAS = ("chat", "mesa")  # las rutas que el enrutador del frontend resuelve en el navegador


def listar_dist(dist: Path | None) -> dict[str, Path]:
    """`ruta relativa -> archivo`. Vacio si no hay compilacion (sin `index.html` no se sirve nada)."""
    if dist is None or not (dist / INDICE).is_file():
        return {}
    raiz = dist.resolve()
    return {
        archivo.relative_to(raiz).as_posix(): archivo
        for archivo in raiz.rglob("*")
        if archivo.is_file() and archivo.resolve().is_relative_to(raiz)
    }


def buscar(archivos: dict[str, Path], ruta: str) -> Path | None:
    """El archivo de esa ruta; si no es un archivo, el indice para que el enrutador del navegador decida.

    Una direccion de pagina (sin extension y fuera de `assets/`) entrega el indice: asi el frontend muestra su
    propia pantalla 404 y el servidor no confirma que rutas existen. Un archivo que falta (`/assets/x.js`,
    `/logo.png`) sigue siendo 404 del servidor.
    """
    if ruta in archivos:
        return archivos[ruta]
    if ruta == "" or ruta.split("/", 1)[0] in PAGINAS:
        return archivos[INDICE]
    primero = ruta.partition("/")[0]
    if primero == "assets" or "." in ruta.rsplit("/", 1)[-1]:
        return None
    return archivos[INDICE]
