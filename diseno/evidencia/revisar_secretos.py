"""Comprueba que ningun valor secreto del entorno aparece en los archivos dados. Solo imprime si/no."""
import os
import sys

SECRETOS = ["GOOGLE_API_KEY", "MESA_TOKEN", "LANGSMITH_API_KEY"]
for ruta in sys.argv[1:]:
    datos = open(ruta, "rb").read()
    texto = datos.decode("utf-8")
    for nombre in SECRETOS:
        valor = os.environ.get(nombre, "")
        hallado = bool(valor) and valor in texto
        print(f"{os.path.basename(ruta)}: {nombre} {'APARECE' if hallado else 'no aparece'}")
    print(f"{os.path.basename(ruta)}: CRLF {'SI' if b'\r\n' in datos else 'no'}; BOM {'SI' if datos.startswith(b'\xef\xbb\xbf') else 'no'}; "
          f"invisibles {'SI' if any(c in texto for c in '\u200b\u200c\u200d\ufeff') else 'no'}; "
          f"patron AIza {'SI' if 'AIza' in texto else 'no'}; patron lsv2 {'SI' if 'lsv2_' in texto else 'no'}")
