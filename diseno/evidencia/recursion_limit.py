"""Mide, sobre el grafo REAL, el minimo `recursion_limit` que no lanza GraphRecursionError en cada tramo (registro M3).

Uso, desde backend/:   uv run python ../diseno/evidencia/recursion_limit.py
Todo con modelos y correo simulados y datos sinteticos. Cada tramo se corre con limites crecientes (1, 2, 3...) hasta
que deja de desbordar. El contador de LangGraph es por llamada a `invoke`: una pausa lo reinicia.
Lo que NO demuestra: que un modelo real no dé recorridos distintos. El recorrido lo fija el codigo del grafo (los
reintentos de formato y de preguntas estan acotados por codigo), no el modelo.
"""

import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend" / "tests"))

from ayudas import CAMPOS_VPN, DESCRIPCION_VPN, armar_contexto, enviar, guion_vpn  # noqa: E402
from langgraph._internal._config import DEFAULT_RECURSION_LIMIT  # noqa: E402
from langgraph.errors import GraphRecursionError  # noqa: E402

from ariadna.aplicacion import enviar_mensaje as em  # noqa: E402
from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion  # noqa: E402

CONFIGURADO = em.RECURSION_LIMIT
TEXTO = "No puedo conectarme a la VPN desde casa"
BUENA = {"resumen": "[Red y VPN] No conecta a la VPN — desde casa", "descripcion": DESCRIPCION_VPN}
MALA = {"resumen": "x" * 101, "descripcion": DESCRIPCION_VPN}
PREGUNTA = "¿Desde cuándo no puedes conectarte a la VPN?"
SIN_FECHA = {**CAMPOS_VPN, "desde_cuando": None}
CLASIFICACION = {"categoria": "Red y VPN", "subcategoria": "VPN", "impacto": "Medio", "urgencia": "Media"}


def validador(campos, faltantes=(), pregunta=None):
    return {"categoria_candidata": "Red y VPN", "campos": campos, "faltantes": list(faltantes), "pregunta": pregunta}


def con_redacciones(*salidas):
    guion = guion_vpn()
    guion["redactor"] = list(salidas)
    return guion


def con_una_pregunta():
    guion = guion_vpn()
    guion["validador"] = [validador(SIN_FECHA, ["desde_cuando"], PREGUNTA), validador(CAMPOS_VPN)]
    guion["clasificador"] = [CLASIFICACION, CLASIFICACION]
    guion["redactor"] = [MALA, BUENA]
    return guion


# Cada tramo: (que se corre, guion, `reanuda`). Si `reanuda`, la primera llamada va con limite amplio y el limite
# probado se aplica solo a la llamada que reanuda.
def nueva_llamada(banco):
    return enviar(banco, TEXTO)


def reanudar_tras_una_pregunta(banco):
    enviar(banco, TEXTO, id_mensaje="m1")
    em.RECURSION_LIMIT = PROBADO[0]
    return enviar(banco, "desde ayer", id_mensaje="m2")


def reanudar_tras_aprobar(banco):
    enviar(banco, TEXTO)
    em.RECURSION_LIMIT = PROBADO[0]
    return decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True).respuesta


TRAMOS = {
    "A. llamada nueva, sin preguntas, 1 reintento de formato: llega a la aprobacion":
        (nueva_llamada, lambda: con_redacciones(MALA, BUENA), False),
    "B. reanudar tras una pregunta, 1 reintento de formato: llega a la aprobacion":
        (reanudar_tras_una_pregunta, con_una_pregunta, True),
    "C. reanudar tras aprobar (registrar, responder_folio, medir)":
        (reanudar_tras_aprobar, guion_vpn, True),
    "D. llamada nueva que termina en transferir (2 redacciones invalidas)":
        (nueva_llamada, lambda: con_redacciones(MALA, MALA), False),
}
PROBADO = [0]


def pasa(correr, guion, limite, reanuda):
    PROBADO[0] = limite
    em.RECURSION_LIMIT = 100 if reanuda else limite
    with tempfile.TemporaryDirectory() as carpeta:
        banco = armar_contexto(Path(carpeta), guiones=guion())
        try:
            # `enviar_mensaje` captura el desborde y devuelve la respuesta estandar; `decidir_aprobacion` no lo captura.
            return correr(banco).resultado != "limite_de_pasos"
        except GraphRecursionError:
            return False
        finally:
            banco.cerrar()


print(f"langgraph {version('langgraph')}: valor por defecto de recursion_limit = {int(DEFAULT_RECURSION_LIMIT)}")
print("minimo recursion_limit que no desborda, por tramo (grafo real):")
medidos = {}
for nombre, (correr, guion, reanuda) in TRAMOS.items():
    medidos[nombre] = next(n for n in range(1, 60) if pasa(correr, guion, n, reanuda))
    print(f"  {medidos[nombre]:>3}  {nombre}")
mas_largo = max(medidos.values())
print(f"tramo legal mas largo: {mas_largo}; valor configurado: {CONFIGURADO}; margen: {CONFIGURADO - mas_largo}")
