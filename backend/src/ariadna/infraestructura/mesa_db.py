"""mesa.db: tickets, folios, avisos, contactos, medicion y auditoria (P-3, P-8, BR-6, BR-7, H-1).

La conexion usa `isolation_level=None`: Python no abre transacciones por su cuenta y cada
escritura que importa escribe su propio BEGIN / COMMIT, como pide el plan (seccion 6).

Una sola conexion la comparten todos los hilos del servidor (spec 006 §7). Las transacciones son de la CONEXION y
no del hilo: sin un candado, el BEGIN de un hilo atrapa las escrituras de otro. Por eso todo metodo que toca la base
toma `self._candado`. Es reentrante porque `registrar_ticket` llama a `leer_contacto` dentro de su transaccion.
"""

import sqlite3
import threading
import uuid
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from functools import wraps
from pathlib import Path
from typing import Any

from ariadna.dominio.metricas import grupo
from ariadna.dominio.riesgo import Activacion
from ariadna.grafo.puertos import Correo, Reloj, ResultadoRegistro
from ariadna.infraestructura.esquema import COLUMNAS_MEDICION, COLUMNAS_NUEVAS, COLUMNAS_TICKET, DDL


def _filas(cursor: sqlite3.Cursor) -> list[dict[str, Any]]:
    nombres = [d[0] for d in cursor.description]
    return [dict(zip(nombres, fila, strict=True)) for fila in cursor.fetchall()]


_FICHA = (
    "SELECT id_hilo, id_solicitud, referencia, resumen, categoria, prioridad, estado, solicitada_en, vence_en, "
    "decidida_en, aprobador_rol FROM aprobaciones WHERE empresa_id = ?"
)

# Lo que la web puede ver de un ticket. Se nombran las columnas para que `contacto_solicitante` (BR-9) y
# `cerrado_por_cuenta_id` no salgan nunca de la base por una consulta de lectura.
_TICKET = (
    "SELECT folio, id_hilo, resumen, descripcion, categoria, prioridad, fecha_limite_sla, registrado_en, "
    "cerrado_en, solucion FROM tickets WHERE empresa_id = ?"
)


def _serializado[F: Callable[..., Any]](metodo: F) -> F:
    @wraps(metodo)
    def con_candado(self: "MesaDB", *args: Any, **kwargs: Any) -> Any:
        with self._candado:
            return metodo(self, *args, **kwargs)

    return con_candado  # type: ignore[return-value]


class MesaDB:
    def __init__(self, ruta: str | Path, *, reloj: Reloj) -> None:
        self._reloj = reloj
        self._candado = threading.RLock()
        self.conexion = sqlite3.connect(ruta, check_same_thread=False, isolation_level=None)
        self.conexion.execute("PRAGMA foreign_keys=ON")
        self.conexion.execute("PRAGMA busy_timeout=5000")
        self.conexion.execute("PRAGMA journal_mode=WAL")
        self.conexion.executescript(DDL)
        self._migrar()

    def _migrar(self) -> None:
        """Agrega las columnas que falten. Se puede repetir: lo que ya existe no se toca."""
        c = self.conexion
        c.execute("BEGIN IMMEDIATE")
        try:
            for tabla, columnas in COLUMNAS_NUEVAS.items():  # nombres fijos del codigo
                existentes = {fila[1] for fila in c.execute(f"PRAGMA table_info({tabla})")}
                for columna in columnas:
                    if columna not in existentes:
                        c.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} TEXT")
            c.execute("CREATE UNIQUE INDEX IF NOT EXISTS aprobaciones_por_solicitud ON aprobaciones (id_solicitud)")
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise

    @_serializado
    def cerrar(self) -> None:
        self.conexion.close()

    # --- Tickets y folios (P-3, H-1)

    @_serializado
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

    @_serializado
    def ultimo_consecutivo(self, empresa_id: str, mesa: str, anio: int) -> int:
        fila = self.conexion.execute(
            "SELECT ultimo_consecutivo FROM folios WHERE empresa_id = ? AND mesa = ? AND anio = ?",
            (empresa_id, mesa, anio),
        ).fetchone()
        return fila[0] if fila else 0

    # --- Lectura y cierre de tickets (spec 008). El grafo no los usa: por eso no estan en el puerto `Registro`.

    @_serializado
    def listar_tickets(self, empresa_id: str, limite: int) -> list[dict[str, Any]]:
        """Los abiertos primero; en cada grupo, los mas recientes. Asi el limite recorta antes los cerrados."""
        cursor = self.conexion.execute(
            f"{_TICKET} ORDER BY cerrado_en IS NOT NULL, registrado_en DESC, rowid DESC LIMIT ?", (empresa_id, limite)
        )
        return _filas(cursor)

    @_serializado
    def leer_ticket(self, empresa_id: str, folio: str) -> dict[str, Any] | None:
        filas = _filas(self.conexion.execute(f"{_TICKET} AND folio = ?", (empresa_id, folio)))
        return filas[0] if filas else None

    @_serializado
    def cerrar_ticket(
        self, empresa_id: str, folio: str, *, cerrado_en: str, cuenta_id: str, solucion: str
    ) -> bool:
        """Cierra un ticket abierto. Es irreversible: un solo UPDATE condicionado a que nadie lo haya cerrado.

        True si cambio una fila. False si no existe, es de otra empresa o ya estaba cerrado; en ese caso no se
        sobrescribe nada.
        """
        cursor = self.conexion.execute(
            "UPDATE tickets SET estado = 'cerrado', cerrado_en = ?, cerrado_por_cuenta_id = ?, solucion = ? "
            "WHERE empresa_id = ? AND folio = ? AND cerrado_en IS NULL",
            (cerrado_en, cuenta_id, solucion, empresa_id, folio),
        )
        return cursor.rowcount == 1

    # --- Contacto del solicitante (FR-19): fuera del estado

    @_serializado
    def guardar_contacto(self, empresa_id: str, id_hilo: str, contacto: str) -> None:
        self.conexion.execute(
            "INSERT OR REPLACE INTO contactos (empresa_id, id_hilo, contacto) VALUES (?, ?, ?)",
            (empresa_id, id_hilo, contacto),
        )

    @_serializado
    def leer_contacto(self, empresa_id: str, id_hilo: str) -> str:
        fila = self.conexion.execute(
            "SELECT contacto FROM contactos WHERE empresa_id = ? AND id_hilo = ?",
            (empresa_id, id_hilo),
        ).fetchone()
        return fila[0] if fila else ""

    # --- Mensajes recibidos (DP-10, BR-7)

    @_serializado
    def buscar_mensaje(self, empresa_id: str, id_mensaje: str) -> dict[str, Any] | None:
        cursor = self.conexion.execute(
            "SELECT id_hilo, recibido_en, respuesta FROM mensajes_recibidos "
            "WHERE empresa_id = ? AND id_mensaje = ?",
            (empresa_id, id_mensaje),
        )
        filas = _filas(cursor)
        return filas[0] if filas else None

    @_serializado
    def guardar_mensaje(
        self, empresa_id: str, id_mensaje: str, id_hilo: str, recibido_en: str,
        respuesta: str | None, *, texto_enmascarado: str | None = None, resultado: str | None = None,
        hilo_origen: str | None = None,
    ) -> None:
        self.conexion.execute(
            "INSERT OR REPLACE INTO mensajes_recibidos "
            "(empresa_id, id_mensaje, id_hilo, recibido_en, respuesta, texto_enmascarado, resultado, hilo_origen) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (empresa_id, id_mensaje, id_hilo, recibido_en, respuesta, texto_enmascarado, resultado, hilo_origen),
        )

    @_serializado
    def origen_usado(self, empresa_id: str, hilo_origen: str, salvo_hilo: str | None = None) -> bool:
        """`True` si desde esa conversacion fallida ya se envio un formulario a otro hilo (spec 015)."""
        fila = self.conexion.execute(
            "SELECT 1 FROM mensajes_recibidos WHERE empresa_id = ? AND hilo_origen = ? AND id_hilo IS NOT ?",
            (empresa_id, hilo_origen, salvo_hilo),
        ).fetchone()
        return fila is not None

    @_serializado
    def conversacion(self, empresa_id: str, id_hilo: str) -> list[dict[str, Any]]:
        """Los turnos del hilo en el orden en que se atendieron. Solo texto enmascarado (BR-9)."""
        cursor = self.conexion.execute(
            "SELECT id_mensaje, recibido_en, texto_enmascarado, respuesta, resultado FROM mensajes_recibidos "
            "WHERE empresa_id = ? AND id_hilo = ? ORDER BY rowid",
            (empresa_id, id_hilo),
        )
        return _filas(cursor)

    # --- Aprobaciones (BR-11, FR-25)

    @_serializado
    def abrir_aprobacion(
        self, empresa_id: str, id_hilo: str, solicitada_en: str, vence_en: str
    ) -> str:
        """Abre la aprobacion una sola vez y devuelve el `vence_en` GUARDADO.

        La referencia provisional (`PROV-NNNN`, spec 006) se toma en la misma transaccion y solo si la fila es nueva.
        No es un folio (BR-11).
        """
        c = self.conexion
        c.execute("BEGIN IMMEDIATE")
        try:
            existente = c.execute(
                "SELECT vence_en FROM aprobaciones WHERE empresa_id = ? AND id_hilo = ?", (empresa_id, id_hilo)
            ).fetchone()
            if existente:
                c.execute("COMMIT")
                return existente[0]  # el valor guardado, no el recibido (spec 004 N-1)
            c.execute("INSERT OR IGNORE INTO referencias (empresa_id, ultimo) VALUES (?, 0)", (empresa_id,))
            c.execute("UPDATE referencias SET ultimo = ultimo + 1 WHERE empresa_id = ?", (empresa_id,))
            (numero,) = c.execute("SELECT ultimo FROM referencias WHERE empresa_id = ?", (empresa_id,)).fetchone()
            c.execute(
                "INSERT INTO aprobaciones (empresa_id, id_hilo, solicitada_en, vence_en, id_solicitud, referencia) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (empresa_id, id_hilo, solicitada_en, vence_en, str(uuid.uuid4()), f"PROV-{numero:04d}"),
            )
            c.execute("COMMIT")
            return vence_en
        except BaseException:
            c.execute("ROLLBACK")
            raise

    @_serializado
    def describir_aprobacion(
        self, empresa_id: str, id_hilo: str, *, resumen: str, categoria: str, prioridad: str | None
    ) -> None:
        """Lo que la mesa ve en su lista. Solo sobre una aprobacion pendiente; repetirlo es inocuo."""
        self.conexion.execute(
            "UPDATE aprobaciones SET resumen = ?, categoria = ?, prioridad = ? "
            "WHERE empresa_id = ? AND id_hilo = ? AND estado = 'pendiente'",
            (resumen, categoria, prioridad, empresa_id, id_hilo),
        )

    @_serializado
    def ficha_de_aprobacion(self, empresa_id: str, id_hilo: str) -> dict[str, Any] | None:
        filas = _filas(self.conexion.execute(f"{_FICHA} AND id_hilo = ?", (empresa_id, id_hilo)))
        return filas[0] if filas else None

    @_serializado
    def buscar_solicitud(self, empresa_id: str, id_solicitud: str) -> dict[str, Any] | None:
        filas = _filas(self.conexion.execute(f"{_FICHA} AND id_solicitud = ?", (empresa_id, id_solicitud)))
        return filas[0] if filas else None

    @_serializado
    def solicitudes_pendientes(self, empresa_id: str) -> list[dict[str, Any]]:
        """Las que la mesa puede ver en la web, la que vence antes primero.

        Quedan fuera las de antes de la migracion (sin id) y la que todavia no termina de describirse."""
        cursor = self.conexion.execute(
            f"{_FICHA} AND estado = 'pendiente' AND id_solicitud IS NOT NULL AND resumen IS NOT NULL", (empresa_id,)
        )
        return sorted(_filas(cursor), key=lambda f: (datetime.fromisoformat(f["vence_en"]), f["referencia"]))

    @_serializado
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

    @_serializado
    def anotar_aprobador(self, empresa_id: str, id_hilo: str, cuenta_id: str) -> None:
        """La cuenta que esta decidiendo (spec 007 §6). Solo sobre una aprobacion pendiente: quien llega despues de que
        se decidio no reescribe a quien decidio."""
        self.conexion.execute(
            "UPDATE aprobaciones SET aprobador_cuenta_id = ? WHERE empresa_id = ? AND id_hilo = ? AND estado = 'pendiente'",
            (cuenta_id, empresa_id, id_hilo),
        )

    @_serializado
    def soltar_aprobador(self, empresa_id: str, id_hilo: str) -> None:
        """Quita la cuenta si la aprobacion NO termino decidida (llego tarde, se interrumpio): nadie decidio nada."""
        self.conexion.execute(
            "UPDATE aprobaciones SET aprobador_cuenta_id = NULL "
            "WHERE empresa_id = ? AND id_hilo = ? AND estado NOT IN ('aprobada', 'rechazada')",
            (empresa_id, id_hilo),
        )

    @_serializado
    def aprobaciones_pendientes(self, empresa_id: str) -> list[dict[str, Any]]:
        cursor = self.conexion.execute(
            "SELECT id_hilo, vence_en FROM aprobaciones "
            "WHERE empresa_id = ? AND estado = 'pendiente' ORDER BY solicitada_en, id_hilo",
            (empresa_id,),
        )
        return _filas(cursor)

    @_serializado
    def leer_aprobacion(self, empresa_id: str, id_hilo: str) -> dict[str, Any] | None:
        cursor = self.conexion.execute(
            "SELECT estado, solicitada_en, vence_en, decidida_en, aprobador_rol "
            "FROM aprobaciones WHERE empresa_id = ? AND id_hilo = ?",
            (empresa_id, id_hilo),
        )
        filas = _filas(cursor)
        return filas[0] if filas else None

    # --- Avisos (P-8): se marca SOLO tras un envio exitoso

    @_serializado
    def activaciones_de(self, empresa_id: str, id_hilo: str) -> list[dict[str, Any]]:
        cursor = self.conexion.execute(
            "SELECT criterio_id, fuente, tipo FROM activaciones WHERE empresa_id = ? AND id_hilo = ? ORDER BY rowid",
            (empresa_id, id_hilo),
        )
        return _filas(cursor)

    @_serializado
    def aviso_enviado(self, empresa_id: str, id_hilo: str, tipo: str) -> bool:
        fila = self.conexion.execute(
            "SELECT 1 FROM avisos_enviados WHERE empresa_id = ? AND id_hilo = ? AND tipo = ?",
            (empresa_id, id_hilo, tipo),
        ).fetchone()
        return fila is not None

    @_serializado
    def marcar_aviso(self, empresa_id: str, id_hilo: str, tipo: str, entregado: bool = False) -> None:
        # INSERT OR IGNORE (P-8): la segunda activacion conserva lo que paso con el primer envio.
        self.conexion.execute(
            "INSERT OR IGNORE INTO avisos_enviados (empresa_id, id_hilo, tipo, entregado) VALUES (?, ?, ?, ?)",
            (empresa_id, id_hilo, tipo, "1" if entregado else None),
        )

    @_serializado
    def aviso_entregado(self, empresa_id: str, id_hilo: str, tipo: str) -> bool:
        """`True` solo si el aviso salio a una persona. Las filas anteriores a la columna cuentan como «no»."""
        fila = self.conexion.execute(
            "SELECT entregado FROM avisos_enviados WHERE empresa_id = ? AND id_hilo = ? AND tipo = ?",
            (empresa_id, id_hilo, tipo),
        ).fetchone()
        return fila is not None and fila[0] == "1"

    # --- Activaciones, medicion y auditoria

    @_serializado
    def guardar_activaciones(
        self, empresa_id: str, id_hilo: str, activaciones: Sequence[Activacion]
    ) -> None:
        for a in activaciones:
            self.conexion.execute(
                "INSERT OR IGNORE INTO activaciones "
                "(empresa_id, id_hilo, criterio_id, fuente, tipo, evidencia) VALUES (?, ?, ?, ?, ?, ?)",
                (empresa_id, id_hilo, a.criterio_id or "", str(a.fuente), str(a.tipo), a.evidencia),
            )

    @_serializado
    def medir(self, fila: Mapping[str, object], *, conservar_solicitud: bool = False) -> None:
        """Una fila por hilo. Con `conservar_solicitud` no reemplaza una que ya sea una solicitud terminada."""
        desconocidas = set(fila) - set(COLUMNAS_MEDICION)
        if desconocidas:
            raise ValueError(f"columnas de medicion desconocidas: {sorted(desconocidas)}")
        if conservar_solicitud:
            previas = _filas(self.conexion.execute(
                "SELECT decision_aprobacion, motivo_rechazo_o_transferencia, registrado_en FROM medicion "
                "WHERE empresa_id = ? AND id_hilo = ?",
                (fila["empresa_id"], fila["id_hilo"]),
            ))
            if previas and grupo(previas[0]) is not None:  # la misma regla que cuenta las cifras
                return
        columnas = list(fila)
        self.conexion.execute(
            f"INSERT OR REPLACE INTO medicion ({', '.join(columnas)}) "  # nombres validados arriba
            f"VALUES ({', '.join('?' for _ in columnas)})",
            [fila[k] for k in columnas],
        )

    @_serializado
    def resumen_de_medicion(self, empresa_id: str) -> dict[str, Any]:
        """Lo que piden las cifras de «Seguimiento del agente» (SDD 016): sin textos, cuentas ni identificadores.

        Una conversacion que fallo y de la que salio un formulario ya medido no se cuenta dos veces. Un formulario
        bloqueado no es una solicitud, asi que no descarta a la que fallo.
        """
        filas = _filas(self.conexion.execute(
            "SELECT canal, decision_aprobacion, motivo_rechazo_o_transferencia, preguntas_seguimiento, "
            "recibido_en, registrado_en FROM medicion AS m WHERE empresa_id = ? AND NOT EXISTS ("
            "SELECT 1 FROM mensajes_recibidos AS r JOIN medicion AS f "
            "ON f.empresa_id = r.empresa_id AND f.id_hilo = r.id_hilo "
            "WHERE r.empresa_id = m.empresa_id AND r.hilo_origen = m.id_hilo "
            "AND f.motivo_rechazo_o_transferencia IS NOT 'bloqueado')",
            (empresa_id,),
        ))
        fuentes = self.conexion.execute(
            "SELECT fuente, COUNT(DISTINCT id_hilo) FROM activaciones WHERE empresa_id = ? GROUP BY fuente",
            (empresa_id,),
        ).fetchall()
        return {"filas": filas, "fuentes": dict(fuentes)}

    @_serializado
    def auditar(
        self, empresa_id: str, id_hilo: str, veredicto: str, motivo: str, hora: str
    ) -> None:
        self.conexion.execute(
            "INSERT INTO auditoria (empresa_id, id_hilo, veredicto, motivo, hora) "
            "VALUES (?, ?, ?, ?, ?)",
            (empresa_id, id_hilo, veredicto, motivo, hora),
        )

    # --- Correos simulados (los llena el notificador simulado)

    @_serializado
    def guardar_correo_simulado(self, correo: Correo, enviado_en: str) -> None:
        self.conexion.execute(
            "INSERT INTO correos_simulados "
            "(tipo, empresa_id, id_hilo, destinatario, asunto, cuerpo, enviado_en) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (correo.tipo, correo.empresa_id, correo.id_hilo, correo.destinatario,
             correo.asunto, correo.cuerpo, enviado_en),
        )

    @_serializado
    def correos_simulados(self) -> list[dict[str, Any]]:
        cursor = self.conexion.execute(
            "SELECT tipo, empresa_id, id_hilo, destinatario, asunto, cuerpo, enviado_en "
            "FROM correos_simulados ORDER BY id"
        )
        return _filas(cursor)
