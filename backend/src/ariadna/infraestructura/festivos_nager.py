"""Cliente real de Nager.Date (etapa 4; SRS FR-15 y FR-16; registro M6).

Cumple el puerto `Festivos` (`grafo/puertos.py`): `consultar(anio)` devuelve las fechas o lanza una excepcion, y el nodo
`prioridad_sla` la captura y calcula el SLA sin festivos con la marca "SLA calculado sin festivos" (FR-16). Esa
degradacion NO se reimplementa aqui.

- `GET {url_base}/api/v3/PublicHolidays/{anio}/{pais}`, sin llave (FR-15). `pais` es "MX" por defecto.
- `timeout` es el de M6 (5 s, `TIMEOUT_NAGER_S`) y aplica a cada intento. Los 2 reintentos (1 s y 3 s) los pone la
  envoltura `FestivosConReintentos`: asi un intento y una politica son dos piezas separadas y probables por separado.
- Solo cuentan los festivos que no son `global:false`, igual que `festivosValidos` de U3 (plan 002). Las entradas mal
  formadas se descartan una a una.
- Diferencia deliberada con U3: si la respuesta no es una lista, U3 devolvia `[]`. Aqui FALLA, porque `[]` se leeria como
  "este anio no tiene festivos" y ocultaria la falla de FR-16.
- `timeout` es el plazo TOTAL del intento (conexion, cabeceras y cuerpo), no por lectura: httpx lo aplica por operacion y
  un servidor que gotea un byte cada pocos segundos lo evadiria. Ademas el cuerpo no puede pasar de `MAX_BYTES_RESPUESTA`.
- Sin redirecciones y sin enviar nada del solicitante: la peticion solo lleva el anio y el pais.
"""

import json
import re
import time
from datetime import date
from types import TracebackType
from urllib.parse import urlsplit

import httpx

from ariadna.infraestructura.festivos_con_reintentos import TIMEOUT_NAGER_S

URL_NAGER = "https://date.nager.at"  # servicio publico y sin llave (FR-15)
ANIO_MINIMO, ANIO_MAXIMO = 1900, 2200  # un SLA nunca cae lejos de hoy; esto solo frena un valor absurdo
MAX_BYTES_RESPUESTA = 1_000_000  # una respuesta real pesa ~3 KB: este tope solo frena un cuerpo desbocado
_FECHA = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")  # no `\d`: aceptaria digitos de otros alfabetos
_PAIS = re.compile(r"[A-Z]{2}")  # ISO 3166-1 alfa-2, como pide Nager.Date


def _como_fecha(texto: object) -> date | None:
    if not isinstance(texto, str) or not _FECHA.fullmatch(texto):
        return None
    try:
        return date.fromisoformat(texto)
    except ValueError:  # "2026-02-30": tiene la forma pero no existe
        return None


def _url_valida(url: str) -> bool:
    if any(c.isspace() for c in url):
        return False
    try:
        partes = urlsplit(url)
        partes.port  # noqa: B018 - solo lanza ValueError si el puerto no es valido
    except ValueError:
        return False
    return (
        partes.scheme in ("http", "https")
        and bool(partes.hostname)
        and partes.username is None
        and partes.password is None
        and not partes.query
        and not partes.fragment
    )


def festivos_validos(lista: object) -> list[date]:
    """Porta `festivosValidos` de U3: fechas validas y no `global:false`, como `date`.

    Una cadena suelta cuenta como festivo global. Una entrada mal formada se descarta sin tocar las demas.
    Lanza `ValueError` si `lista` no es una lista.
    """
    if not isinstance(lista, list):
        raise ValueError("la respuesta de Nager.Date no es una lista")
    fechas: list[date] = []
    for entrada in lista:
        if isinstance(entrada, str):
            entrada = {"date": entrada, "global": True}
        if not isinstance(entrada, dict) or entrada.get("global") is False:
            continue
        fecha = _como_fecha(entrada.get("date"))
        if fecha is not None:
            fechas.append(fecha)
    return fechas


class FestivosNager:
    """Uso: `FestivosConReintentos(FestivosNager())`. Cierra con `cerrar()` o con `with`."""

    def __init__(
        self, *, url_base: str = URL_NAGER, pais: str = "MX", timeout: float = TIMEOUT_NAGER_S
    ) -> None:
        if not _url_valida(url_base):
            raise ValueError("url_base debe ser una URL http:// o https:// con host, sin usuario, consulta ni fragmento")
        if not _PAIS.fullmatch(pais):
            raise ValueError(f"pais debe ser un codigo ISO de 2 letras mayusculas, no {pais!r}")
        self._url_base = url_base.rstrip("/")
        self._pais = pais
        self.timeout = timeout
        self._cliente = httpx.Client(timeout=timeout, follow_redirects=False)

    def consultar(self, anio: int) -> list[date]:
        if type(anio) is not int:
            raise TypeError("anio debe ser un entero")
        if not ANIO_MINIMO <= anio <= ANIO_MAXIMO:
            raise ValueError(f"anio fuera de rango ({ANIO_MINIMO} a {ANIO_MAXIMO})")
        limite = time.monotonic() + self.timeout  # plazo total del intento
        with self._cliente.stream("GET", f"{self._url_base}/api/v3/PublicHolidays/{anio}/{self._pais}") as respuesta:
            respuesta.raise_for_status()
            cuerpo = bytearray()
            for trozo in respuesta.iter_bytes():
                cuerpo += trozo
                if len(cuerpo) > MAX_BYTES_RESPUESTA:
                    raise ValueError("la respuesta de Nager.Date es demasiado grande")
                if time.monotonic() > limite:
                    raise httpx.ReadTimeout("el cuerpo de la respuesta no llego dentro del plazo total")
        return festivos_validos(json.loads(bytes(cuerpo)))

    def cerrar(self) -> None:
        self._cliente.close()

    def __enter__(self) -> "FestivosNager":
        return self

    def __exit__(
        self,
        tipo: type[BaseException] | None,
        error: BaseException | None,
        traza: TracebackType | None,
    ) -> None:
        self.cerrar()
