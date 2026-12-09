"""Spec 011: ¿el filtro nuevo deja a la vista algo que el anterior ocultaba? Y las frases del verificador.

Desde backend/:  PYTHONUTF8=1 uv run python ../diseno/evidencia/claves-diferencial.py
El filtro anterior se lee del commit base con `git show`. Todo es sintético.
"""

import itertools
import runpy
import subprocess
import sys
import types
from pathlib import Path

from ariadna.dominio import guardian as nuevo

BASE = "8e09a72"
fuente = subprocess.run(
    ["git", "show", f"{BASE}:backend/src/ariadna/dominio/guardian.py"], capture_output=True, check=True
).stdout.decode("utf-8")
anterior = types.ModuleType("guardian_anterior")
sys.modules[anterior.__name__] = anterior
exec(compile(fuente, anterior.__name__, "exec"), anterior.__dict__)

PALABRAS = ("contraseña", "clave", "token", "pin", "password", "llave", "contrasenia", "credenciales")
MODIFICADORES = ("", " actual", " temporal", " nueva")
# " de", " para" y " del" dejan el dato justo detrás: ahí el complemento puede llevarse su primer grupo.
COMPLEMENTOS = ("", " de", " para", " del", " de la oficina", " de mi tarjeta", " del sistema", " de la cuenta de correo")
CONECTORES = (" es ", " es: ", ": ", " = ", " son ", " era ", " era: ", " a ", " a: ", " ", ", ", " -> ")
RELLENOS = ("", "la misma de mi token: ", "una dos tres ", "la anterior mas el pin: ")
DATOS = (
    ("4111 2222 3333 4444", ("4111", "2222", "3333", "4444")),  # grupos distintos: se sabe cuál queda
    ("83 1234 5678", ("83", "1234", "5678")),
    ("345678 9012", ("345678", "9012")),
    ("soy Wolfgang Schmidt", ("Wolfgang", "Schmidt")),
    ("Ana López", ("López",)),
    ("ana.perez@alfa.example", ("ana.perez",)),
    ("012345678901234567", ("012345678901234567",)),
    ("Foo#1234", ("Foo#1234",)),
    ("solecito", ("solecito",)),
    ("sk" + "-abcdefghijklmnopqrstuv1234", ("abcdefghijklmnop",)),
)

total, peores = 0, []
for p, m, c, k, r, (valor, piezas) in itertools.product(
    PALABRAS, MODIFICADORES, COMPLEMENTOS, CONECTORES, RELLENOS, DATOS
):
    texto = f"la {p}{m}{c}{k}{r}{valor}"
    antes = anterior.guardar(texto).texto_enmascarado
    despues = nuevo.guardar(texto).texto_enmascarado
    total += 1
    if any(pieza not in antes and pieza in despues for pieza in piezas):
        peores.append((texto, antes, despues))

print(f"== Diferencial contra {BASE}: {total} combinaciones; ocultan MENOS que antes: {len(peores)}")
for texto, antes, despues in peores[:15]:
    print(f"  {texto!r}\n    antes:   {antes!r}\n    despues: {despues!r}")

frases = runpy.run_path(str(Path(__file__).with_name("claves-frases-verificador.py")))


def visible(secreto, salida):
    """Criterio estricto: basta con que quede a la vista un trozo del secreto."""
    return secreto in salida or any(len(t) > 3 and t in salida for t in secreto.replace(",", " ").split())


for rotulo, filtro in (("anterior", anterior), ("nuevo", nuevo)):
    ocultas = [i for i, _, _, t, s in frases["FUGAS"] if not visible(s, filtro.guardar(t).texto_enmascarado)]
    iguales = [t for t in frases["CONTROLES"] if filtro.guardar(t).texto_enmascarado == t]
    print(f"== Frases del verificador, filtro {rotulo}: ocultas {len(ocultas)}/{len(frases['FUGAS'])}; "
          f"controles sin cambios {len(iguales)}/{len(frases['CONTROLES'])}")
print("== Siguen visibles con el filtro nuevo (id, ¿la spec lo promete?, salida)")
for i, _, prometida, texto, secreto in frases["FUGAS"]:
    salida = nuevo.guardar(texto).texto_enmascarado
    if visible(secreto, salida):
        print(f"  {i} {prometida} {salida.replace(secreto, '<secreto>')!r}")
print("== Controles que cambia el filtro nuevo")
for texto in frases["CONTROLES"]:
    salida = nuevo.guardar(texto).texto_enmascarado
    if salida != texto:
        marca = "ya antes" if anterior.guardar(texto).texto_enmascarado != texto else "NUEVO"
        print(f"  [{marca}] {texto!r} -> {salida!r}")
