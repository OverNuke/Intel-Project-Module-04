"""Ayudas de las pruebas de la API (no son pruebas). Las de cuentas y sesiones estan en `ayudas_acceso`."""

import uuid

from ariadna.api.app import construir_app

from ayudas_acceso import acceso_de, entrar

FUEGO = "Hay fuego en el cuarto de máquinas y un compañero se quemó"
TEXTO_VPN = "No conecta la VPN desde casa"
SOLICITUDES = "/api/mesa/solicitudes"


def nuevo_id() -> str:
    return str(uuid.uuid4())


def app_de(banco, *, acceso=None, **opciones):
    """La app sobre un banco, con las tres cuentas de ejemplo sembradas y un reloj de sesion propio (el del dominio
    avanza 24 horas en varias pruebas y eso no debe vencer la sesion)."""
    return construir_app(banco.ctx, acceso=acceso or acceso_de(), agentes="simulados", **opciones)


def iniciar_sesion(cliente, rol: str = "ti"):
    """Entra con una cuenta de ejemplo. TI puede escribir en el chat (sus hilos) y decidir en la mesa."""
    respuesta = entrar(cliente, rol)
    assert respuesta.status_code == 200
    return respuesta


def mensaje(cliente, id_hilo: str, texto: str = TEXTO_VPN, id_mensaje: str | None = None):
    return cliente.post(f"/api/hilos/{id_hilo}/mensajes", json={"id_mensaje": id_mensaje or nuevo_id(), "texto": texto})
