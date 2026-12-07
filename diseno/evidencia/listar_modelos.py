"""Lista los modelos que admiten generateContent. No genera texto; no imprime la llave."""
import os

from google import genai

cliente = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])
encontrados = []
try:
    for m in cliente.models.list():
        acciones = getattr(m, "supported_actions", None) or []
        if "generateContent" in acciones:
            encontrados.append((m.name.removeprefix("models/"), m.display_name or ""))
except Exception as exc:  # solo la clase y el codigo, sin texto de la excepcion
    codigo = getattr(exc, "code", "?")
    print("ERROR al listar:", type(exc).__name__, codigo)
    raise SystemExit(1)

print("modelos con generateContent:", len(encontrados))
for nombre, titulo in sorted(encontrados):
    print(f"  {nombre} | {titulo}")

print("--- IDs hoy en el entorno (no son secretos) ---")
disponibles = {n for n, _ in encontrados}
for var in ("ARIADNA_MODELO_PRINCIPAL", "ARIADNA_MODELO_REDACTOR", "ARIADNA_MODELO_RESPALDO"):
    valor = os.environ.get(var, "")
    print(var, "=", valor, "->", "EXISTE" if valor in disponibles else "NO aparece en la lista")
