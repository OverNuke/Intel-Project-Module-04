import os

VARIABLES = [
    "GOOGLE_API_KEY",
    "ARIADNA_MODELO_PRINCIPAL",
    "ARIADNA_MODELO_RESPALDO",
    "ARIADNA_MODELO_REDACTOR",
    "MESA_TRANSPORT",
    "MESA_URL",
    "MESA_TOKEN",
    "MESA_EMPRESA_ID",
    "LANGSMITH_API_KEY",
    "ARIADNA_LLAMADAS_POR_MINUTO",
    "ARIADNA_LLAMADAS_POR_DIA",
]
for nombre in VARIABLES:
    print(nombre, "definida" if os.environ.get(nombre) else "no definida")

APAGADO = ("", "false", "0", "no")
for nombre in ("LANGSMITH_TRACING", "LANGCHAIN_TRACING_V2"):
    valor = os.environ.get(nombre, "").strip().lower()
    print(nombre, "apagado" if valor in APAGADO else "ACTIVO")
