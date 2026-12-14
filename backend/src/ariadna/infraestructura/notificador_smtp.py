"""Correo real por SMTP para la demostracion (spec 010).

Solo sale a la red lo dirigido al contacto de TI de la empresa, y llega a UN buzon de demostracion; todo lo demas
sigue simulado. La direccion real se pone aqui, en el ultimo paso: no entra a `Correo`, al estado ni a las bases.

De una falla del envio solo se conserva el nombre de la clase: el texto de `smtplib` puede citar la direccion o
la credencial.
"""

import smtplib
import ssl
from collections.abc import Callable
from email.message import EmailMessage
from typing import Any

from ariadna.grafo.puertos import Correo, ErrorDeEnvio, Notificador

SERVIDOR = "smtp.gmail.com"
PUERTO = 465  # TLS desde el primer byte
ESPERA_S = 10  # por cada operacion de red, no para el envio completo


class NotificadorSmtp:
    def __init__(
        self,
        simulado: Notificador,
        *,
        contacto_ti: str,
        usuario: str,
        clave: str,
        buzon: str,
        abrir: Callable[..., Any] = smtplib.SMTP_SSL,
        anotar: Callable[[str], Any] = lambda _: None,
    ) -> None:
        self._simulado = simulado
        self._contacto_ti = contacto_ti
        self._usuario = usuario
        self._clave = clave
        self._buzon = buzon
        self._abrir = abrir  # las pruebas inyectan un transporte falso
        self._anotar = anotar  # solo recibe la clase de la falla

    def entrega_a_personas(self, correo: Correo) -> bool:
        """Solo lo dirigido al contacto de TI sale por SMTP; lo demas sigue simulado (spec 010 y 012)."""
        return correo.destinatario == self._contacto_ti

    def enviar(self, correo: Correo) -> None:
        if not self.entrega_a_personas(correo):
            self._simulado.enviar(correo)
            return
        falla = self._entregar(correo)
        if falla is not None:
            # Se lanza FUERA del `except`: asi la excepcion original no queda encadenada.
            try:
                self._anotar(f"correo: envío fallido ({falla})")
            except Exception:  # noqa: BLE001, S110 - si no se puede anotar, la respuesta no se pierde (D-17)
                pass
            raise ErrorDeEnvio(falla)

    def _entregar(self, correo: Correo) -> str | None:
        """None si el servidor acepto el correo; si no, el nombre de la clase de la falla."""
        aceptado = False
        try:
            mensaje = EmailMessage()
            mensaje["From"] = self._usuario
            mensaje["To"] = self._buzon
            mensaje["Subject"] = " ".join(correo.asunto.split())  # un encabezado no admite saltos de linea
            mensaje.set_content(correo.cuerpo)
            with self._abrir(SERVIDOR, PUERTO, timeout=ESPERA_S, context=ssl.create_default_context()) as smtp:
                smtp.login(self._usuario, self._clave)
                smtp.send_message(mensaje)
                aceptado = True
        except Exception as falla:  # noqa: BLE001 - todo error de envio debe llegar como `ErrorDeEnvio` (D-17)
            if not aceptado:  # despues de aceptado, un fallo al despedirse no deshace el envio
                return type(falla).__name__
        return None
