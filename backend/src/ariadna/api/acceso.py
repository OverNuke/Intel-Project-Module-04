"""Lo que la web pide para entrar (spec 007): las claves iniciales del entorno, el limite de intentos y el origen.

La clave nunca se imprime: los errores nombran la VARIABLE, nunca su valor.
"""

import math
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from urllib.parse import urlsplit

from ariadna.aplicacion.acceso import LARGO_MINIMO_DE_CLAVE
from ariadna.composicion import ConfiguracionDeEntorno

COOKIE = "ariadna_sesion"
VARIABLES_DE_CLAVE = {
    "usuario": "ARIADNA_CLAVE_USUARIO",
    "ti": "ARIADNA_CLAVE_TI",
    "supervisor": "ARIADNA_CLAVE_SUPERVISOR",
}
POR_IP = {"maximo": 5, "ventana_s": 60, "bloqueo_s": 60}  # spec 006, se conserva
POR_CUENTA = {"maximo": 5, "ventana_s": 15 * 60, "bloqueo_s": 15 * 60}  # spec 007 §2
_PODA_DESDE = 2000  # entradas; por debajo no se gasta tiempo en limpiar


def leer_claves(entorno: Mapping[str, str]) -> dict[str, str]:
    """La clave inicial de cada cuenta de ejemplo. Falta o es corta -> el servidor no arranca."""
    claves = {}
    for rol, variable in VARIABLES_DE_CLAVE.items():
        valor = entorno.get(variable) or ""
        if len(valor) < LARGO_MINIMO_DE_CLAVE or not valor.strip():
            raise ConfiguracionDeEntorno(f"{variable} falta o tiene menos de {LARGO_MINIMO_DE_CLAVE} caracteres")
        claves[rol] = valor
    return claves


class LimiteDeIntentos:
    """Frena a quien falla muchas veces: `maximo` fallos dentro de `ventana_s` bloquean `bloqueo_s` segundos.

    Vive en memoria y se reinicia con el proceso (riesgo conocido). Es de mejor esfuerzo: dos intentos exactamente
    simultaneos pueden pasarse del maximo por uno.
    """

    def __init__(self, maximo: int, ventana_s: float, bloqueo_s: float, *, reloj: Callable[[], float] = time.monotonic):
        self._maximo, self._ventana, self._bloqueo, self._reloj = maximo, ventana_s, bloqueo_s, reloj
        self._candado = threading.Lock()
        self._fallos: dict[str, list[float]] = {}
        self._hasta: dict[str, float] = {}

    def espera(self, llave: str) -> int:
        """Segundos que faltan para poder intentar; 0 si puede."""
        with self._candado:
            hasta = self._hasta.get(llave)
            if hasta is None:
                return 0
            restante = hasta - self._reloj()
            if restante <= 0:
                del self._hasta[llave]
                return 0
            return math.ceil(restante)

    def fallo(self, llave: str) -> None:
        with self._candado:
            ahora = self._reloj()
            recientes = [t for t in self._fallos.get(llave, []) if ahora - t < self._ventana]
            recientes.append(ahora)
            if len(recientes) >= self._maximo:
                self._hasta[llave] = ahora + self._bloqueo
                self._fallos.pop(llave, None)
            else:
                self._fallos[llave] = recientes
            if len(self._fallos) + len(self._hasta) > _PODA_DESDE:
                self._podar(ahora)

    def acierto(self, llave: str) -> None:
        with self._candado:
            self._fallos.pop(llave, None)

    def olvidar(self) -> None:
        with self._candado:
            self._fallos.clear()
            self._hasta.clear()

    def _podar(self, ahora: float) -> None:
        self._fallos = {k: v for k, v in self._fallos.items() if any(ahora - t < self._ventana for t in v)}
        self._hasta = {k: h for k, h in self._hasta.items() if h > ahora}


SALTOS_DE_PROXY_MAXIMOS = 3


def leer_saltos_de_proxy(entorno: Mapping[str, str]) -> int:
    """`ARIADNA_PROXY_SALTOS`: cuantos proxies de confianza hay delante de la app (0 si no hay). Invalido -> no arranca."""
    texto = (entorno.get("ARIADNA_PROXY_SALTOS") or "").strip()
    if not texto:
        return 0
    if not texto.isdecimal() or int(texto) > SALTOS_DE_PROXY_MAXIMOS:
        raise ConfiguracionDeEntorno(f"ARIADNA_PROXY_SALTOS debe ser un entero de 0 a {SALTOS_DE_PROXY_MAXIMOS}")
    return int(texto)


def ip_del_cliente(x_forwarded_for: Sequence[str], par: str, saltos: int) -> str:
    """La IP con la que se cuentan los intentos de entrada.

    Cada proxy AGREGA su entrada al final de `X-Forwarded-For`; lo que va a la izquierda lo escribe quien hace la
    peticion. Con `saltos` proxies de confianza (Cloud Run: 1) solo vale la entrada que esta `saltos` lugares
    desde la derecha. Con 0, o sin cabecera utilizable, se usa el par de la conexion. Si hay menos entradas que
    saltos, la mas cercana al cliente: no se inventa una entrada que no esta.
    """
    if saltos <= 0:
        return par
    entradas = [e.strip() for linea in x_forwarded_for for e in linea.split(",") if e.strip()]
    if not entradas:
        return par
    return entradas[max(len(entradas) - saltos, 0)]


def origen_permitido(cabeceras: Mapping[str, str]) -> bool:
    """La cookie viaja sola: otra web podria pedirle al navegador que apruebe o escriba (falsificacion entre sitios).
    `Sec-Fetch-Site` la pone el navegador y la pagina no puede cambiarla; donde no llega (HTTP fuera de localhost) se
    compara `Origin` con `Host`. Sin ninguna de las dos no es un navegador (curl, pruebas)."""
    sitio = cabeceras.get("sec-fetch-site")
    if sitio:
        return sitio in ("same-origin", "none")
    origen = cabeceras.get("origin")
    if origen is None:
        return True
    return urlsplit(origen).netloc.lower() == cabeceras.get("host", "").lower()
