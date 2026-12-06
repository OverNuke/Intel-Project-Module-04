"""Figura 12: ninguna llave, token o correo real puede salir por un `print` o un log, y `.env` no se sube.

La consola escribe SOLO por `Salida.escribir`, que oculta los secretos del entorno. Estas pruebas lo fijan.
"""

import ast
import shutil
import subprocess
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src" / "ariadna"
RAIZ = Path(__file__).resolve().parent.parent.parent


def _modulos():
    return sorted(SRC.rglob("*.py"))


def test_ningun_modulo_de_src_llama_a_print():
    llamadas = [
        f"{m.relative_to(SRC)}:{n.lineno}"
        for m in _modulos() for n in ast.walk(ast.parse(m.read_text(encoding="utf-8")))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "print"
    ]
    assert llamadas == []


def test_ningun_modulo_de_src_usa_logging_ni_pprint_ni_traceback():
    prohibidos = {"logging", "pprint", "traceback"}
    usos = []
    for m in _modulos():
        for n in ast.walk(ast.parse(m.read_text(encoding="utf-8"))):
            nombres = [a.name.split(".")[0] for a in n.names] if isinstance(n, ast.Import) else (
                [(n.module or "").split(".")[0]] if isinstance(n, ast.ImportFrom) else [])
            usos += [f"{m.relative_to(SRC)}: {x}" for x in nombres if x in prohibidos]
    assert usos == []


def test_la_consola_solo_escribe_a_la_salida_dentro_de_salida_escribir():
    arbol = ast.parse((SRC / "consola.py").read_text(encoding="utf-8"))
    dentro = set()
    for clase in (n for n in ast.walk(arbol) if isinstance(n, ast.ClassDef) and n.name == "Salida"):
        for metodo in (n for n in clase.body if isinstance(n, ast.FunctionDef) and n.name == "escribir"):
            dentro |= {id(x) for x in ast.walk(metodo)}
    fuera = [
        n.lineno for n in ast.walk(arbol)
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
        and n.func.attr in {"write", "writelines", "print_exc"} and id(n) not in dentro
    ]
    assert fuera == []
    assert "sys.stdout" not in (SRC / "consola.py").read_text(encoding="utf-8").replace("stdout or sys.stdout", "")


def test_la_consola_nunca_pasa_una_excepcion_ni_el_entorno_a_la_salida():
    # `repr(exc)`/`str(exc)` y volcar `os.environ` son las dos formas tipicas de filtrar un secreto.
    texto = (SRC / "consola.py").read_text(encoding="utf-8")
    for peligroso in ("str(exc", "repr(exc", "str(error", "os.environ)", "dict(entorno)", "entorno.items()"):
        assert peligroso not in texto, peligroso


# --- .gitignore (necesita git y el repositorio; si no, se omite)


@pytest.mark.skipif(shutil.which("git") is None or not (RAIZ / ".git").exists(), reason="sin git o sin repositorio")
@pytest.mark.parametrize(
    ("ruta", "ignorado"),
    [(".env", True), (".env.local", True), (".env.produccion", True), ("backend/.env", True),
     (".env.example", False), ("backend/.env.example", False)],
)
def test_env_se_ignora_y_env_example_no(ruta, ignorado):
    resultado = subprocess.run(["git", "check-ignore", "-q", ruta], cwd=RAIZ, check=False)
    assert (resultado.returncode == 0) is ignorado
