"""Proceso hijo para las pruebas de reinicio (criterio 16). No es una prueba.

Uso: python _proceso.py <iniciar|aprobar> <carpeta>
Abre `estado.db` y `mesa.db` de la carpeta, hace UNA cosa y termina. Imprime un JSON en la ultima linea.
"""

import json
import os
import sys
from pathlib import Path

os.environ["LANGGRAPH_STRICT_MSGPACK"] = "true"
os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ayudas import armar_contexto, enviar, guion_vpn  # noqa: E402

from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion  # noqa: E402


def main(accion: str, carpeta: Path) -> dict:
    if accion == "iniciar":
        # Solo este proceso tiene guion: si el otro llamara a un agente, fallaria con GuionAgotado.
        banco = armar_contexto(carpeta, guiones=guion_vpn())
        try:
            respuesta = enviar(banco, "No puedo conectarme a la VPN desde casa", contacto="persona@alfa.example")
            return {"respuesta": respuesta.respuesta, "resultado": respuesta.resultado}
        finally:
            banco.cerrar()
    if accion == "aprobar":
        banco = armar_contexto(carpeta)  # agentes sin guion
        try:
            resultado = decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
            return {
                "aplicada": resultado.aplicada,
                "resultado": resultado.respuesta.resultado if resultado.respuesta else None,
                "llamadas": banco.total_llamadas(),
            }
        finally:
            banco.cerrar()
    raise SystemExit(f"accion desconocida: {accion}")


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], Path(sys.argv[2]))))
