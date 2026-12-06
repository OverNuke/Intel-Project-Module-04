"""Nager.Date: 2 reintentos (esperas de 1 y 3 s) y, si se agotan, SLA sin festivos (registro M6; FR-16, US-14, T-18).

El servicio es simulado (`FestivosSimulados`); la espera se inyecta, asi que ninguna prueba duerme de verdad.
El tiempo de espera de 5 s (`TIMEOUT_NAGER_S`) lo aplicara el cliente HTTP real de la etapa 4: aqui solo se
fija el valor y se prueba la politica de reintentos.
"""

from datetime import date

import pytest
from ayudas import armar_contexto, enviar, guion_vpn

from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.infraestructura.festivos_con_reintentos import (
    ESPERAS_NAGER,
    TIMEOUT_NAGER_S,
    FestivosConReintentos,
)
from ariadna.infraestructura.festivos_simulados import FestivosSimulados

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"


class Intermitente:
    """Falla las primeras `fallos` consultas y luego responde."""

    def __init__(self, fechas, fallos):
        self._fechas, self._fallos, self.consultas = fechas, fallos, 0

    def consultar(self, anio):
        self.consultas += 1
        if self.consultas <= self._fallos:
            raise TimeoutError("Nager.Date no respondio (simulado)")
        return [f for f in self._fechas if f.year == anio]


def con_espera_anotada(proveedor):
    dormidas = []
    return FestivosConReintentos(proveedor, dormir=dormidas.append), dormidas


def test_los_valores_de_m6():
    assert TIMEOUT_NAGER_S == 5
    assert ESPERAS_NAGER == (1, 3)


def test_servicio_caido_hace_3_consultas_con_esperas_de_1_y_3_y_relanza():
    caido = FestivosSimulados([], fallar=True)
    festivos, dormidas = con_espera_anotada(caido)
    with pytest.raises(RuntimeError, match="falla simulada"):
        festivos.consultar(2026)
    assert caido.consultas == 3  # 1 intento + 2 reintentos
    assert dormidas == [1, 3]


def test_si_responde_en_el_segundo_intento_devuelve_los_festivos_y_solo_espera_una_vez():
    proveedor = Intermitente([date(2026, 12, 25)], fallos=1)
    festivos, dormidas = con_espera_anotada(proveedor)
    assert festivos.consultar(2026) == [date(2026, 12, 25)]
    assert proveedor.consultas == 2 and dormidas == [1]


def test_si_responde_en_el_tercero_espera_1_y_3():
    proveedor = Intermitente([date(2026, 12, 25)], fallos=2)
    festivos, dormidas = con_espera_anotada(proveedor)
    assert festivos.consultar(2026) == [date(2026, 12, 25)]
    assert proveedor.consultas == 3 and dormidas == [1, 3]


def test_si_responde_a_la_primera_no_espera():
    proveedor = FestivosSimulados([date(2026, 12, 25)])
    festivos, dormidas = con_espera_anotada(proveedor)
    assert festivos.consultar(2026) == [date(2026, 12, 25)]
    assert proveedor.consultas == 1 and dormidas == []


def test_una_interrupcion_del_usuario_no_se_reintenta():
    class Interrumpido:
        consultas = 0

        def consultar(self, anio):
            self.consultas += 1
            raise KeyboardInterrupt

    proveedor = Interrumpido()
    festivos, dormidas = con_espera_anotada(proveedor)
    with pytest.raises(KeyboardInterrupt):
        festivos.consultar(2026)
    assert proveedor.consultas == 1 and dormidas == []


# --- En el grafo real (T-18): el flujo continua y el ticket lleva la marca

@pytest.fixture
def abrir(tmp_path):
    bancos = []

    def _abrir(**kwargs):
        banco = armar_contexto(tmp_path, **kwargs)
        bancos.append(banco)
        return banco

    yield _abrir
    for banco in bancos:
        banco.cerrar()


def test_con_nager_caido_tras_los_reintentos_el_ticket_sale_con_la_marca_y_el_flujo_sigue(abrir):
    caido = FestivosSimulados([], fallar=True)
    festivos, dormidas = con_espera_anotada(caido)
    banco = abrir(guiones=guion_vpn(), festivos=festivos)
    assert enviar(banco, TEXTO_VPN).resultado == "en_aprobacion"
    # La primera consulta agota sus 3 intentos; la del anio siguiente ya no se intenta.
    assert caido.consultas == 3 and dormidas == [1, 3]
    resultado = decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    assert resultado.respuesta.resultado == "registrado"
    assert banco.consulta("SELECT nota_sla, estado FROM tickets") == [
        ("SLA calculado sin festivos", "registrado")
    ]


def test_si_nager_se_recupera_a_tiempo_no_hay_marca_y_los_festivos_cuentan(abrir):
    proveedor = Intermitente([date(2026, 12, 4)], fallos=1)  # el viernes 4-dic es festivo
    festivos, dormidas = con_espera_anotada(proveedor)
    banco = abrir(guiones=guion_vpn(), festivos=festivos)
    enviar(banco, TEXTO_VPN)
    valores = banco.ctx.grafo.get_state({"configurable": {"thread_id": "h1"}}).values
    # Mismo resultado que `test_un_festivo_si_mueve_la_fecha_limite` (test_grafo_modo.py): lunes 7 -> martes 8.
    assert valores["fecha_limite"] == "2026-12-08T10:00:00-06:00" and valores["nota_sla"] is None
    assert dormidas == [1]
