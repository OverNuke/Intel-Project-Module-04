"""Un candado por llave (un hilo de conversacion, un id_mensaje). Llaves distintas no se estorban (spec 006 §7)."""

import threading
from collections.abc import Iterator
from contextlib import contextmanager


class CandadosPorLlave:
    def __init__(self) -> None:
        self._guardia = threading.Lock()
        self._candados: dict[str, list] = {}  # llave -> [candado, cuantos lo usan o esperan]

    @contextmanager
    def tomar(self, llave: str) -> Iterator[None]:
        with self._guardia:
            entrada = self._candados.setdefault(llave, [threading.Lock(), 0])
            entrada[1] += 1
        try:
            with entrada[0]:
                yield
        finally:
            with self._guardia:
                entrada[1] -= 1
                if entrada[1] == 0:
                    del self._candados[llave]  # sin usuarios: no se acumulan candados de hilos viejos
