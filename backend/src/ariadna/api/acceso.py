"""Quien aprueba (spec 006 §3): HTTP Basic, limite de intentos fallidos y origen de la peticion.

La clave nunca se imprime: los errores nombran la VARIABLE y `Credenciales` no se muestra en `repr`.
"""

import base64
import binascii
import hmac
import threading
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from ariadna.composicion import ConfiguracionDeEntorno

LARGO_MINIMO_DE_CLAVE = 12
INTENTOS_MAXIMOS = 5
VENTANA_S = 60
DESAFIO = 'Basic realm="Mesa de TI", charset="UTF-8"'


@dataclass(frozen=True)
class Credenciales:
    usuario: str = field(repr=False)
    clave: str = field(repr=False)


def leer_credenciales(entorno: Mapping[str, str]) -> Credenciales:
    usuario = (entorno.get("MESA_APROBADOR_USUARIO") or "").strip()
    clave = entorno.get("MESA_APROBADOR_CLAVE") or ""
    if not usuario or ":" in usuario:
        raise ConfiguracionDeEntorno("MESA_APROBADOR_USUARIO falta o contiene ':'")
    if len(clave) < LARGO_MINIMO_DE_CLAVE:
        raise ConfiguracionDeEntorno(
            f"MESA_APROBADOR_CLAVE falta o tiene menos de {LARGO_MINIMO_DE_CLAVE} caracteres"
        )
    return Credenciales(usuario, clave)


class Portero:
    """Comprueba la cabecera `Authorization` y frena a quien falla muchas veces desde la misma IP.

    La cuenta vive en memoria: se reinicia con el proceso.
    """

    def __init__(self, credenciales: Credenciales, *, reloj: Callable[[], float] = time.monotonic) -> None:
        self._credenciales = credenciales
        self._reloj = reloj
        self._candado = threading.Lock()
        self._fallos: dict[str, list[float]] = {}

    def olvidar(self) -> None:
        with self._candado:
            self._fallos.clear()

    def _es_correcta(self, cabecera: str) -> bool:
        esquema, _, dato = cabecera.partition(" ")
        if esquema.lower() != "basic":
            return False
        try:
            usuario, separador, clave = base64.b64decode(dato.strip(), validate=True).partition(b":")
        except (binascii.Error, ValueError):
            return False
        # `&` y no `and`: se comparan siempre los dos, para no delatar por tiempo cual fallo.
        return bool(separador) & (
            hmac.compare_digest(usuario, self._credenciales.usuario.encode("utf-8"))
            & hmac.compare_digest(clave, self._credenciales.clave.encode("utf-8"))
        )

    def revisar(self, ip: str, cabecera: str | None) -> int | None:
        """None si puede pasar; si no, el codigo HTTP (401 o 429)."""
        if not cabecera:
            return 401  # el navegador siempre pide una vez sin credenciales: no es un intento
        with self._candado:
            ahora = self._reloj()
            fallos = [t for t in self._fallos.pop(ip, []) if ahora - t < VENTANA_S]
            if len(fallos) >= INTENTOS_MAXIMOS:
                self._fallos[ip] = fallos
                return 429  # tambien con la clave buena: si no, el limite no frena a quien adivina
            if self._es_correcta(cabecera):
                if fallos:
                    self._fallos[ip] = fallos
                return None
            self._fallos[ip] = [*fallos, ahora]
            return 401


def origen_permitido(cabeceras: Mapping[str, str]) -> bool:
    """El navegador manda las credenciales Basic solo: otra web podria pedirle que apruebe (falsificacion entre
    sitios). `Sec-Fetch-Site` la pone el navegador y la pagina no puede cambiarla; donde no llega (HTTP fuera de
    localhost) se compara `Origin` con `Host`. Sin ninguna de las dos no es un navegador (curl, pruebas)."""
    sitio = cabeceras.get("sec-fetch-site")
    if sitio:
        return sitio in ("same-origin", "none")
    origen = cabeceras.get("origin")
    if origen is None:
        return True
    return urlsplit(origen).netloc.lower() == cabeceras.get("host", "").lower()
