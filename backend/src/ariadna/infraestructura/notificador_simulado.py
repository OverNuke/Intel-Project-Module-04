"""Notificador simulado: guarda los correos en `correos_simulados` y puede fallar a proposito."""

from ariadna.grafo.puertos import Correo, ErrorDeEnvio, Reloj
from ariadna.infraestructura.mesa_db import MesaDB


class NotificadorSimulado:
    def __init__(self, mesa_db: MesaDB, reloj: Reloj) -> None:
        self._mesa_db = mesa_db
        self._reloj = reloj
        self._fallos_pendientes = 0
        self.intentos = 0

    def fallar_siguientes(self, cantidad: int) -> None:
        self._fallos_pendientes = cantidad

    def enviar(self, correo: Correo) -> None:
        self.intentos += 1
        if self._fallos_pendientes > 0:
            self._fallos_pendientes -= 1
            raise ErrorDeEnvio("fallo simulado del envio")
        self._mesa_db.guardar_correo_simulado(correo, self._reloj.ahora().isoformat())
