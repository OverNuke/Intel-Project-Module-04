"""mesa.db: tickets, folios, avisos, contactos, medicion y auditoria (P-3, P-8, BR-6, BR-7, H-1).

La conexion usa `isolation_level=None`: Python no abre transacciones por su cuenta y cada
escritura que importa escribe su propio BEGIN / COMMIT, como pide el plan (seccion 6).
"""

import sqlite3
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ariadna.dominio.riesgo import Activacion
from ariadna.grafo.puertos import Correo, Reloj, ResultadoRegistro
from ariadna.infraestructura.esquema import COLUMNAS_MEDICION, COLUMNAS_TICKET, DDL


def _filas(cursor: sqlite3.Cursor) -> list[dict[str, Any]]:
    nombres = [d[0] for d in cursor.description]
    return [dict(zip(nombres, fila, strict=True)) for fila in cursor.fetchall()]


class MesaDB:
    def __init__(self, ruta: str | Path, *, reloj: Reloj) -> None:
        self._reloj = reloj
        self.conexion = sqlite3.connect(ruta, check_same_thread=False, isolation_level=None)
        self.conexion.execute("PRAGMA foreign_keys=ON")
        self.conexion.execute("PRAGMA busy_timeout=5000")
        self.conexion.executescript(DDL)

    def cerrar(self) -> None:
        self.conexion.close()

    # --- Tickets y folios (P-3, H-1)

    def registrar_ticket(self, ticket: Mapping[str, object]) -> ResultadoRegistro:
        """Toma el folio y escribe el ticket en UNA transaccion.

        Si el `id_mensaje` ya tiene ticket, devuelve el mismo folio sin avanzar el consecutivo
        (BR-7). Si algo falla, ROLLBACK: el folio no se consume (H-1).
        """
        desconocidas = set(ticket) - set(COLUMNAS_TICKET) - {"contacto_solicitante"}
        if desconocidas:
            raise ValueError(f"columnas de ticket desconocidas: {sorted(desconocidas)}")
        empresa_id, mesa = str(ticket["empresa_id"]), str(ticket["mesa"])
        c = self.conexion
        c.execute("BEGIN IMMEDIATE")
        try:
            existente = c.execute(
                "SELECT folio FROM tickets WHERE empresa_id = ? AND id_mensaje = ?",
                (empresa_id, ticket["id_mensaje"]),
            ).fetchone()
            if existente:
                c.execute("COMMIT")
                return ResultadoRegistro(existente[0], False)

            ahora = self._reloj.ahora()
            anio = ahora.year
            c.execute(
                "INSERT OR IGNORE INTO folios (empresa_id, mesa, anio, ultimo_consecutivo) "
                "VALUES (?, ?, ?, 0)",
                (empresa_id, mesa, anio),
            )
            c.execute(
                "UPDATE folios SET ultimo_consecutivo = ultimo_consecutivo + 1 "
                "WHERE empresa_id = ? AND mesa = ? AND anio = ?",
                (empresa_id, mesa, anio),
            )
            (consecutivo,) = c.execute(
                "SELECT ultimo_consecutivo FROM folios WHERE empresa_id = ? AND mesa = ? AND anio = ?",
                (empresa_id, mesa, anio),
            ).fetchone()
            folio = f"{empresa_id}-{mesa}-{anio}-{consecutivo:06d}"

            contacto = self.leer_contacto(empresa_id, str(ticket["id_hilo"]))
            valores = {**ticket, "folio": folio, "contacto_solicitante": contacto}
            valores.setdefault("registrado_en", ahora.isoformat())
            columnas = list(valores)
            c.execute(
                f"INSERT INTO tickets ({', '.join(columnas)}) "  # nombres validados arriba
                f"VALUES ({', '.join('?' for _ in columnas)})",
                [valores[k] for k in columnas],
            )
            c.execute("COMMIT")
            return ResultadoRegistro(folio, True)
        except BaseException:
            c.execute("ROLLBACK")
            raise

    def ultimo_consecutivo(self, empresa_id: str, mesa: str, anio: int) -> int:
        fila = self.conexion.execute(
            "SELECT ultimo_consecutivo FROM folios WHERE empresa_id = ? AND mesa = ? AND anio = ?",
            (empresa_id, mesa, anio),
        ).fetchone()
        return fila[0] if fila else 0

    # --- Contacto del solicitante (FR-19): fuera del estado

    def guardar_contacto(self, empresa_id: str, id_hilo: str, contacto: str) -> None:
        self.conexion.execute(
            "INSERT OR REPLACE INTO contactos (empresa_id, id_hilo, contacto) VALUES (?, ?, ?)",
            (empresa_id, id_hilo, contacto),
        )

    def leer_contacto(self, empresa_id: str, id_hilo: str) -> str:
        fila = self.conexion.execute(
            "SELECT contacto FROM contactos WHERE empresa_id = ? AND id_hilo = ?",
            (empresa_id, id_hilo),
        ).fetchone()
        return fila[0] if fila else ""

    # --- Mensajes recibidos (DP-10, BR-7)

    def buscar_mensaje(self, empresa_id: str, id_mensaje: str) -> dict[str, Any] | None:
        cursor = self.conexion.execute(
            "SELECT id_hilo, recibido_en, respuesta FROM mensajes_recibidos "
            "WHERE empresa_id = ? AND id_mensaje = ?",
            (empresa_id, id_mensaje),
        )
        filas = _filas(cursor)
        return filas[0] if filas else None

    def guardar_mensaje(
        self, empresa_id: str, id_mensaje: str, id_hilo: str, recibido_en: str,
        respuesta: str | None,
    ) -> None:
        self.conexion.execute(
            "INSERT OR REPLACE INTO mensajes_recibidos "
            "(empresa_id, id_mensaje, id_hilo, recibido_en, respuesta) VALUES (?, ?, ?, ?, ?)",
            (empresa_id, id_mensaje, id_hilo, recibido_en, respuesta),
        )

    # --- Aprobaciones (BR-11, FR-25)

    def abrir_aprobacion(
        self, empresa_id: str, id_hilo: str, solicitada_en: str, vence_en: str
    ) -> str:
        self.conexion.execute(
            "INSERT OR IGNORE INTO aprobaciones (empresa_id, id_hilo, solicitada_en, vence_en) "
            "VALUES (?, ?, ?, ?)",
            (empresa_id, id_hilo, solicitada_en, vence_en),
        )
        # Si la fila ya existia, el INSERT se ignoro: se devuelve el valor guardado, no el recibido.
        (guardado,) = self.conexion.execute(
            "SELECT vence_en FROM aprobaciones WHERE empresa_id = ? AND id_hilo = ?",
            (empresa_id, id_hilo),
        ).fetchone()
        return guardado

    def cerrar_aprobacion(
        self, empresa_id: str, id_hilo: str, estado: str, decidida_en: str,
        aprobador_rol: str | None,
    ) -> None:
        """Solo cierra una aprobacion pendiente: repetir el nodo no reescribe la decision."""
        self.conexion.execute(
            "UPDATE aprobaciones SET estado = ?, decidida_en = ?, aprobador_rol = ? "
            "WHERE empresa_id = ? AND id_hilo = ? AND estado = 'pendiente'",
            (estado, decidida_en, aprobador_rol, empresa_id, id_hilo),
        )

    def aprobaciones_pendientes(self, empresa_id: str) -> list[dict[str, Any]]:
        cursor = self.conexion.execute(
            "SELECT id_hilo, vence_en FROM aprobaciones "
            "WHERE empresa_id = ? AND estado = 'pendiente' ORDER BY solicitada_en, id_hilo",
            (empresa_id,),
        )
        return _filas(cursor)

    def leer_aprobacion(self, empresa_id: str, id_hilo: str) -> dict[str, Any] | None:
        cursor = self.conexion.execute(
            "SELECT estado, solicitada_en, vence_en, decidida_en, aprobador_rol "
            "FROM aprobaciones WHERE empresa_id = ? AND id_hilo = ?",
            (empresa_id, id_hilo),
        )
        filas = _filas(cursor)
        return filas[0] if filas else None

    # --- Avisos (P-8): se marca SOLO tras un envio exitoso

    def aviso_enviado(self, empresa_id: str, id_hilo: str, tipo: str) -> bool:
        fila = self.conexion.execute(
            "SELECT 1 FROM avisos_enviados WHERE empresa_id = ? AND id_hilo = ? AND tipo = ?",
            (empresa_id, id_hilo, tipo),
        ).fetchone()
        return fila is not None

    def marcar_aviso(self, empresa_id: str, id_hilo: str, tipo: str) -> None:
        self.conexion.execute(
            "INSERT OR IGNORE INTO avisos_enviados (empresa_id, id_hilo, tipo) VALUES (?, ?, ?)",
            (empresa_id, id_hilo, tipo),
        )

    # --- Activaciones, medicion y auditoria

    def guardar_activaciones(
        self, empresa_id: str, id_hilo: str, activaciones: Sequence[Activacion]
    ) -> None:
        for a in activaciones:
            self.conexion.execute(
                "INSERT OR IGNORE INTO activaciones "
                "(empresa_id, id_hilo, criterio_id, fuente, tipo, evidencia) VALUES (?, ?, ?, ?, ?, ?)",
                (empresa_id, id_hilo, a.criterio_id or "", str(a.fuente), str(a.tipo), a.evidencia),
            )

    def medir(self, fila: Mapping[str, object]) -> None:
        desconocidas = set(fila) - set(COLUMNAS_MEDICION)
        if desconocidas:
            raise ValueError(f"columnas de medicion desconocidas: {sorted(desconocidas)}")
        columnas = list(fila)
        self.conexion.execute(
            f"INSERT OR REPLACE INTO medicion ({', '.join(columnas)}) "  # nombres validados arriba
            f"VALUES ({', '.join('?' for _ in columnas)})",
            [fila[k] for k in columnas],
        )

    def auditar(
        self, empresa_id: str, id_hilo: str, veredicto: str, motivo: str, hora: str
    ) -> None:
        self.conexion.execute(
            "INSERT INTO auditoria (empresa_id, id_hilo, veredicto, motivo, hora) "
            "VALUES (?, ?, ?, ?, ?)",
            (empresa_id, id_hilo, veredicto, motivo, hora),
        )

    # --- Correos simulados (los llena el notificador simulado)

    def guardar_correo_simulado(self, correo: Correo, enviado_en: str) -> None:
        self.conexion.execute(
            "INSERT INTO correos_simulados "
            "(tipo, empresa_id, id_hilo, destinatario, asunto, cuerpo, enviado_en) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (correo.tipo, correo.empresa_id, correo.id_hilo, correo.destinatario,
             correo.asunto, correo.cuerpo, enviado_en),
        )

    def correos_simulados(self) -> list[dict[str, Any]]:
        cursor = self.conexion.execute(
            "SELECT tipo, empresa_id, id_hilo, destinatario, asunto, cuerpo, enviado_en "
            "FROM correos_simulados ORDER BY id"
        )
        return _filas(cursor)
