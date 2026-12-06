"""Reintentos de Nager.Date (registro M6; FR-16, US-14, T-18).

Envuelve cualquier proveedor que cumpla el puerto `Festivos`: 1 intento y 1 reintento por cada espera (2 reintentos,
esperas de 1 y 3 s). Si se agotan, relanza la ultima excepcion; el nodo `prioridad_sla` ya la captura y calcula el SLA
sin festivos con la marca "SLA calculado sin festivos", y el flujo continua (FR-16). Esa degradacion NO se
reimplementa aqui.

Que cuenta como falla: cualquier `Exception` del proveedor (tiempo agotado, red, 5xx), igual que en el nodo. Una
`KeyboardInterrupt` no se reintenta. La espera se inyecta (`dormir`) para que las pruebas no duerman.

`TIMEOUT_NAGER_S` es el tiempo de espera de cada intento y lo aplica `FestivosNager` (etapa 4, `festivos_nager.py`);
esta envoltura pone los reintentos. Peor caso con el servicio caido: 3 x 5 s + 1 s + 3 s = 19 s en la primera
consulta; la del anio siguiente ya no se intenta porque la primera relanza.
"""

import time
from collections.abc import Callable, Collection, Sequence
from datetime import date

from ariadna.grafo.puertos import Festivos

TIMEOUT_NAGER_S = 5
ESPERAS_NAGER: tuple[float, ...] = (1, 3)


class FestivosConReintentos:
    def __init__(
        self,
        proveedor: Festivos,
        *,
        esperas: Sequence[float] = ESPERAS_NAGER,
        dormir: Callable[[float], None] = time.sleep,
    ) -> None:
        self._proveedor = proveedor
        self._esperas = tuple(esperas)
        self._dormir = dormir

    def consultar(self, anio: int) -> Collection[date]:
        for intento in range(len(self._esperas) + 1):
            if intento > 0:
                self._dormir(self._esperas[intento - 1])
            try:
                return self._proveedor.consultar(anio)
            except Exception:
                if intento == len(self._esperas):
                    raise  # agotados: el nodo de SLA lo captura y marca "SLA calculado sin festivos"
        raise AssertionError("inalcanzable")  # pragma: no cover - el bucle siempre retorna o relanza
