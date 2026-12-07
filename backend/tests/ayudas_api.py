"""Ayudas de las pruebas de la API (no son pruebas)."""

import base64
import uuid

from ariadna.api.acceso import Credenciales
from ariadna.api.app import construir_app

USUARIO = "aprobador"
CLAVE = "clave-sintetica-de-prueba"  # sintetica: no es la de ningun entorno
FUEGO = "Hay fuego en el cuarto de máquinas y un compañero se quemó"
TEXTO_VPN = "No conecta la VPN desde casa"
SOLICITUDES = "/api/mesa/solicitudes"


def basic(usuario: str = USUARIO, clave: str = CLAVE) -> dict[str, str]:
    return {"Authorization": "Basic " + base64.b64encode(f"{usuario}:{clave}".encode()).decode("ascii")}


def nuevo_id() -> str:
    return str(uuid.uuid4())


def app_de(banco, **opciones):
    return construir_app(banco.ctx, credenciales=Credenciales(USUARIO, CLAVE), agentes="simulados", **opciones)


def mensaje(cliente, id_hilo: str, texto: str = TEXTO_VPN, id_mensaje: str | None = None):
    return cliente.post(f"/api/hilos/{id_hilo}/mensajes", json={"id_mensaje": id_mensaje or nuevo_id(), "texto": texto})
