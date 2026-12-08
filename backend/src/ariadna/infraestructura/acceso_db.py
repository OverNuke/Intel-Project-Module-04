"""acceso.db: cuentas, sesiones y duenos de hilo (spec 007). Solo datos sinteticos (BR-12).

Es un archivo aparte de `mesa.db`: asi `MesaDB`, que implementa los puertos del grafo, no se ensancha con identidad.
Las fechas son texto ISO en UTC con microsegundos: asi se comparan y se ordenan como texto sin equivocarse.

Ninguna operacion de aqui espera otro candado: `AccesoDB` es una hoja en el orden de candados (spec 007 plan).
"""

import sqlite3
import threading
from collections.abc import Callable
from functools import wraps
from pathlib import Path
from typing import Any

DDL = """
CREATE TABLE IF NOT EXISTS cuentas (
    id TEXT PRIMARY KEY,
    empresa_id TEXT NOT NULL,
    correo TEXT NOT NULL UNIQUE COLLATE NOCASE,
    nombre TEXT NOT NULL,
    rol TEXT NOT NULL CHECK (rol IN ('usuario', 'ti', 'supervisor')),
    clave_hash TEXT NOT NULL,
    creada_en TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sesiones (
    id_hash TEXT PRIMARY KEY,
    cuenta_id TEXT NOT NULL REFERENCES cuentas (id) ON DELETE CASCADE,
    creada_en TEXT NOT NULL,
    ultima_actividad TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS sesiones_por_cuenta ON sesiones (cuenta_id);
CREATE TABLE IF NOT EXISTS hilos (
    empresa_id TEXT NOT NULL,
    id_hilo TEXT NOT NULL,
    cuenta_id TEXT NOT NULL REFERENCES cuentas (id),
    creado_en TEXT NOT NULL,
    actualizado_en TEXT NOT NULL,
    PRIMARY KEY (empresa_id, id_hilo)
);
CREATE INDEX IF NOT EXISTS hilos_por_cuenta ON hilos (empresa_id, cuenta_id, actualizado_en);
"""

_CUENTA = "SELECT id, empresa_id, correo, nombre, rol, clave_hash FROM cuentas"


def _filas(cursor: sqlite3.Cursor) -> list[dict[str, Any]]:
    nombres = [d[0] for d in cursor.description]
    return [dict(zip(nombres, fila, strict=True)) for fila in cursor.fetchall()]


def _serializado[F: Callable[..., Any]](metodo: F) -> F:
    @wraps(metodo)
    def con_candado(self: "AccesoDB", *args: Any, **kwargs: Any) -> Any:
        with self._candado:
            return metodo(self, *args, **kwargs)

    return con_candado  # type: ignore[return-value]


class AccesoDB:
    def __init__(self, ruta: str | Path) -> None:
        self._candado = threading.RLock()
        self.conexion = sqlite3.connect(ruta, check_same_thread=False, isolation_level=None)
        self.conexion.execute("PRAGMA foreign_keys=ON")
        self.conexion.execute("PRAGMA busy_timeout=5000")
        self.conexion.execute("PRAGMA journal_mode=WAL")
        self.conexion.executescript(DDL)

    @_serializado
    def cerrar(self) -> None:
        self.conexion.close()

    # --- Cuentas

    @_serializado
    def crear_cuenta(
        self, id_cuenta: str, empresa_id: str, correo: str, nombre: str, rol: str, clave_hash: str, creada_en: str
    ) -> None:
        self.conexion.execute(
            "INSERT INTO cuentas (id, empresa_id, correo, nombre, rol, clave_hash, creada_en) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (id_cuenta, empresa_id, correo, nombre, rol, clave_hash, creada_en),
        )

    @_serializado
    def cuenta_por_correo(self, correo: str) -> dict[str, Any] | None:
        filas = _filas(self.conexion.execute(f"{_CUENTA} WHERE correo = ?", (correo,)))
        return filas[0] if filas else None

    @_serializado
    def cambiar_clave(self, id_cuenta: str, clave_hash: str) -> None:
        """Cambia el hash y cierra TODAS las sesiones de esa cuenta, en una sola transaccion."""
        c = self.conexion
        c.execute("BEGIN IMMEDIATE")
        try:
            c.execute("UPDATE cuentas SET clave_hash = ? WHERE id = ?", (clave_hash, id_cuenta))
            c.execute("DELETE FROM sesiones WHERE cuenta_id = ?", (id_cuenta,))
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise

    @_serializado
    def cambiar_empresa(self, id_cuenta: str, empresa_id: str) -> None:
        self.conexion.execute("UPDATE cuentas SET empresa_id = ? WHERE id = ?", (empresa_id, id_cuenta))

    # --- Sesiones (el id de la cookie nunca se guarda: solo su huella)

    @_serializado
    def crear_sesion(self, id_hash: str, cuenta_id: str, ahora: str) -> None:
        self.conexion.execute(
            "INSERT INTO sesiones (id_hash, cuenta_id, creada_en, ultima_actividad) VALUES (?, ?, ?, ?)",
            (id_hash, cuenta_id, ahora, ahora),
        )

    @_serializado
    def buscar_sesion(self, id_hash: str) -> dict[str, Any] | None:
        cursor = self.conexion.execute(
            "SELECT s.creada_en, s.ultima_actividad, c.id, c.empresa_id, c.correo, c.nombre, c.rol "
            "FROM sesiones s JOIN cuentas c ON c.id = s.cuenta_id WHERE s.id_hash = ?",
            (id_hash,),
        )
        filas = _filas(cursor)
        return filas[0] if filas else None

    @_serializado
    def tocar_sesion(self, id_hash: str, ahora: str) -> None:
        self.conexion.execute("UPDATE sesiones SET ultima_actividad = ? WHERE id_hash = ?", (ahora, id_hash))

    @_serializado
    def borrar_sesion(self, id_hash: str) -> None:
        self.conexion.execute("DELETE FROM sesiones WHERE id_hash = ?", (id_hash,))

    @_serializado
    def borrar_sesiones_vencidas(self, inactivas_desde: str, creadas_desde: str) -> None:
        """Quita las que ya no pueden servir: sin actividad desde `inactivas_desde` o creadas antes de `creadas_desde`."""
        self.conexion.execute(
            "DELETE FROM sesiones WHERE ultima_actividad < ? OR creada_en < ?", (inactivas_desde, creadas_desde)
        )

    # --- Hilos con dueno

    @_serializado
    def dueno_de(self, empresa_id: str, id_hilo: str) -> str | None:
        fila = self.conexion.execute(
            "SELECT cuenta_id FROM hilos WHERE empresa_id = ? AND id_hilo = ?", (empresa_id, id_hilo)
        ).fetchone()
        return fila[0] if fila else None

    @_serializado
    def reclamar_hilo(self, empresa_id: str, id_hilo: str, cuenta_id: str, ahora: str) -> str:
        """El primero que llega se queda con el hilo; devuelve quien lo tiene (puede no ser `cuenta_id`)."""
        self.conexion.execute(
            "INSERT OR IGNORE INTO hilos (empresa_id, id_hilo, cuenta_id, creado_en, actualizado_en) "
            "VALUES (?, ?, ?, ?, ?)",
            (empresa_id, id_hilo, cuenta_id, ahora, ahora),
        )
        return self.dueno_de(empresa_id, id_hilo)  # type: ignore[return-value]

    @_serializado
    def actualizar_hilo(self, empresa_id: str, id_hilo: str, ahora: str) -> None:
        self.conexion.execute(
            "UPDATE hilos SET actualizado_en = ? WHERE empresa_id = ? AND id_hilo = ?", (ahora, empresa_id, id_hilo)
        )

    @_serializado
    def hilos_de(self, empresa_id: str, cuenta_id: str, limite: int) -> list[dict[str, Any]]:
        cursor = self.conexion.execute(
            "SELECT id_hilo, actualizado_en FROM hilos WHERE empresa_id = ? AND cuenta_id = ? "
            "ORDER BY actualizado_en DESC, creado_en DESC, id_hilo DESC LIMIT ?",
            (empresa_id, cuenta_id, limite),
        )
        return _filas(cursor)
