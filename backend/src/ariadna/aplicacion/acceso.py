"""Cuentas, sesiones y duenos de hilo (spec 007). Los casos de uso de la identidad; `api/` solo los llama.

- La clave se guarda con `scrypt` (biblioteca estandar) y sal propia; se verifica con los parametros GUARDADOS en el
  hash, asi se puede subir el costo sin invalidar las cuentas.
- La sesion vive en el servidor. La cookie lleva un id de 256 bits; en la base solo queda su SHA-256.
- Nada de aqui escribe en registros: ni claves, ni hashes, ni correos.
"""

import hashlib
import hmac
import secrets
import threading
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from ariadna.grafo.puertos import Reloj
from ariadna.infraestructura.acceso_db import AccesoDB

INACTIVIDAD = timedelta(minutes=30)
TOPE = timedelta(hours=8)
AVISO = timedelta(minutes=2)  # el frontend avisa 2 minutos antes de `expira_en`
LARGO_MINIMO_DE_CLAVE = 12
ROLES = ("usuario", "ti", "supervisor")

# Cuentas de ejemplo (BR-12): nombres del prototipo, correos de un dominio que no existe.
CUENTAS_SINTETICAS = (
    ("usuario", "ana.ruiz@alfa.example", "Ana Ruiz"),
    ("ti", "luis.herrera@alfa.example", "Luis Herrera"),
    ("supervisor", "sara.molina@alfa.example", "Sara Molina"),
)

_MEMORIA_MAXIMA = 64 * 1024 * 1024  # `scrypt` con n=2**15, r=8 usa 32 MiB
_HASHES_A_LA_VEZ = threading.BoundedSemaphore(4)  # 4 x 32 MiB: un chorro de intentos no agota la memoria
_LARGO_DE_HASH = 32
_LARGO_MAXIMO_DE_COOKIE = 200


@dataclass(frozen=True)
class ParametrosScrypt:
    n: int = 2**15
    r: int = 8
    p: int = 1


@dataclass(frozen=True)
class Cuenta:
    id: str
    empresa_id: str
    correo: str
    nombre: str
    rol: str


@dataclass(frozen=True)
class SesionActiva:
    cuenta: Cuenta
    expira_en: datetime


def _scrypt(clave: str, sal: bytes, n: int, r: int, p: int) -> bytes:
    with _HASHES_A_LA_VEZ:
        return hashlib.scrypt(
            clave.encode("utf-8"), salt=sal, n=n, r=r, p=p, maxmem=_MEMORIA_MAXIMA, dklen=_LARGO_DE_HASH
        )


def hash_de_clave(clave: str, costo: ParametrosScrypt) -> str:
    sal = secrets.token_bytes(16)
    derivado = _scrypt(clave, sal, costo.n, costo.r, costo.p)
    return f"scrypt${costo.n}${costo.r}${costo.p}${sal.hex()}${derivado.hex()}"


def clave_correcta(clave: str, guardado: str) -> bool:
    """Nunca lanza: un hash roto o con parametros imposibles simplemente no valida."""
    try:
        marca, n, r, p, sal, esperado = guardado.split("$")
        n, r, p = int(n), int(r), int(p)
        if marca != "scrypt" or 128 * n * r * p > _MEMORIA_MAXIMA:
            return False
        obtenido = _scrypt(clave, bytes.fromhex(sal), n, r, p)
        return hmac.compare_digest(obtenido, bytes.fromhex(esperado))
    except (ValueError, TypeError, OverflowError, MemoryError):
        return False


def _normal(correo: str) -> str:
    return correo.strip().lower()


def _huella(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8", errors="surrogatepass")).hexdigest()


def _iso(fecha: datetime) -> str:
    return fecha.astimezone(UTC).isoformat(timespec="microseconds")


def _cuenta(fila: Mapping[str, Any]) -> Cuenta:
    return Cuenta(fila["id"], fila["empresa_id"], fila["correo"], fila["nombre"], fila["rol"])


class Acceso:
    def __init__(self, db: AccesoDB, *, reloj: Reloj, costo: ParametrosScrypt | None = None) -> None:
        self.db = db
        self._reloj = reloj
        self._costo = costo or ParametrosScrypt()
        # Para un correo que no existe tambien se hace una verificacion, con el mismo costo: asi no se delata por tiempo.
        self._falso = hash_de_clave(secrets.token_urlsafe(16), self._costo)

    # --- Cuentas

    def crear_cuenta(self, empresa_id: str, correo: str, nombre: str, rol: str, clave: str) -> Cuenta:
        if rol not in ROLES:
            raise ValueError(f"rol desconocido: {rol}")
        if len(clave) < LARGO_MINIMO_DE_CLAVE:
            raise ValueError(f"la clave de {rol} tiene menos de {LARGO_MINIMO_DE_CLAVE} caracteres")
        cuenta = Cuenta(str(uuid.uuid4()), empresa_id, _normal(correo), nombre, rol)
        self.db.crear_cuenta(
            cuenta.id, empresa_id, cuenta.correo, nombre, rol, hash_de_clave(clave, self._costo), _iso(self._reloj.ahora())
        )
        return cuenta

    def sembrar(self, claves: Mapping[str, str], *, empresa_id: str) -> None:
        """Crea las cuentas que falten y pone al dia clave y empresa de las que existen (idempotente)."""
        for rol, _, _ in CUENTAS_SINTETICAS:  # se valida TODO antes de escribir algo
            clave = claves.get(rol) or ""
            if len(clave) < LARGO_MINIMO_DE_CLAVE:
                raise ValueError(f"falta la clave de {rol} o tiene menos de {LARGO_MINIMO_DE_CLAVE} caracteres")
        for rol, correo, nombre in CUENTAS_SINTETICAS:
            fila = self.db.cuenta_por_correo(correo)
            if fila is None:
                self.crear_cuenta(empresa_id, correo, nombre, rol, claves[rol])
                continue
            if not clave_correcta(claves[rol], fila["clave_hash"]):
                self.db.cambiar_clave(fila["id"], hash_de_clave(claves[rol], self._costo))  # y cierra sus sesiones
            if fila["empresa_id"] != empresa_id:
                self.db.cambiar_empresa(fila["id"], empresa_id)

    # --- Sesiones

    def iniciar_sesion(self, correo: str, clave: str) -> tuple[str, SesionActiva] | None:
        """(cookie, sesion) o None. Clave mala y correo inexistente son indistinguibles."""
        ahora = self._reloj.ahora()
        self.db.borrar_sesiones_vencidas(_iso(ahora - INACTIVIDAD), _iso(ahora - TOPE))
        fila = self.db.cuenta_por_correo(_normal(correo))
        correcta = clave_correcta(clave, fila["clave_hash"] if fila else self._falso)
        if fila is None or not correcta:
            return None
        token = secrets.token_urlsafe(32)
        self.db.crear_sesion(_huella(token), fila["id"], _iso(ahora))
        return token, SesionActiva(_cuenta(fila), min(ahora + INACTIVIDAD, ahora + TOPE))

    def sesion(self, token: str | None, *, tocar: bool = False) -> SesionActiva | None:
        """La sesion vigente de esa cookie, o None. Con `tocar` cuenta como actividad (solo si sigue vigente)."""
        if not isinstance(token, str) or not token or len(token) > _LARGO_MAXIMO_DE_COOKIE:
            return None
        huella = _huella(token)
        fila = self.db.buscar_sesion(huella)
        if fila is None:
            return None
        ahora = self._reloj.ahora()
        creada = datetime.fromisoformat(fila["creada_en"])
        ultima = datetime.fromisoformat(fila["ultima_actividad"])
        if ahora >= min(ultima + INACTIVIDAD, creada + TOPE):
            self.db.borrar_sesion(huella)
            return None
        if tocar:
            self.db.tocar_sesion(huella, _iso(ahora))
            ultima = ahora
        return SesionActiva(_cuenta(fila), min(ultima + INACTIVIDAD, creada + TOPE))

    def tocar(self, token: str | None) -> None:
        self.sesion(token, tocar=True)

    def renovar(self, token: str | None) -> SesionActiva | None:
        """El «Seguir conectado»: cuenta como actividad. Nunca pasa del tope de 8 horas."""
        return self.sesion(token, tocar=True)

    def cerrar(self, token: str | None) -> None:
        if isinstance(token, str) and token and len(token) <= _LARGO_MAXIMO_DE_COOKIE:
            self.db.borrar_sesion(_huella(token))

    # --- Hilos con dueno

    def dueno(self, empresa_id: str, id_hilo: str) -> str | None:
        return self.db.dueno_de(empresa_id, id_hilo)

    def reclamar_hilo(self, empresa_id: str, id_hilo: str, cuenta_id: str, ahora: datetime) -> bool:
        """True si el hilo queda en manos de `cuenta_id` (ya era suyo o lo gano ahora)."""
        return self.db.reclamar_hilo(empresa_id, id_hilo, cuenta_id, _iso(ahora)) == cuenta_id

    def actualizar_hilo(self, empresa_id: str, id_hilo: str, ahora: datetime) -> None:
        self.db.actualizar_hilo(empresa_id, id_hilo, _iso(ahora))

    def mis_hilos(self, empresa_id: str, cuenta_id: str, limite: int) -> list[dict[str, Any]]:
        return [
            {"id_hilo": f["id_hilo"], "actualizado_en": datetime.fromisoformat(f["actualizado_en"])}
            for f in self.db.hilos_de(empresa_id, cuenta_id, limite)
        ]

    def cerrar_base(self) -> None:
        self.db.cerrar()


def sembrar_cuentas(acceso: Acceso, claves: Mapping[str, str], *, empresa_id: str) -> None:
    acceso.sembrar(claves, empresa_id=empresa_id)
