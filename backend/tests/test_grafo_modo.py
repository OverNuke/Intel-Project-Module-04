"""Prioridad critica (T-07) y festivos caidos (T-18; criterios 5 y 6; D-05, BR-15b, FR-16, FR-32)."""

import dataclasses
from datetime import date

import pytest
from ayudas import armar_contexto, enviar, guion_vpn

from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.aplicacion.enviar_mensaje import Respuesta
from ariadna.dominio import mensajes
from ariadna.infraestructura.festivos_simulados import FestivosSimulados
from ariadna.infraestructura.semillas import cargar_configuracion

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"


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


# --- Criterio 5: prioridad critica (Alto x Alta = Critica, 4 h)


def test_una_prioridad_critica_transfiere_sin_registrar(abrir):
    banco = abrir(guiones=guion_vpn(impacto="Alto", urgencia="Alta"))
    respuesta = enviar(banco, TEXTO_VPN)
    assert respuesta == Respuesta(mensajes.critica(), "transferido")
    assert banco.llamadas("redactor") == (0, 0)  # nunca se redacta lo que no se va a registrar
    assert banco.tickets() == [] and banco.db.ultimo_consecutivo("ALFA", "TI", 2026) == 0
    assert banco.consulta("SELECT estado FROM aprobaciones") == []  # no se abrio una aprobacion


def test_la_critica_avisa_a_ti_con_el_motivo_y_no_pide_aprobacion(abrir):
    banco = abrir(guiones=guion_vpn(impacto="Alto", urgencia="Alta"))
    enviar(banco, TEXTO_VPN)
    (correo,) = banco.correos()
    assert correo["tipo"] == "transferencia" and correo["destinatario"] == "ti@alfa.example"
    assert "La prioridad resultó crítica y no se automatiza" in correo["cuerpo"]
    assert banco.consulta("SELECT motivo_rechazo_o_transferencia, modo_registro FROM medicion") == [
        ("prioridad_critica", "transferir")
    ]


def test_la_critica_nunca_llega_a_avisar_al_aprobador_aunque_la_politica_dijera_otra_cosa(tmp_path):
    base = cargar_configuracion("ALFA")
    fila = {"empresa_id": "ALFA", "mesa": "TI", "categoria": "Red y VPN",
            "modo": "automatico", "prioridad_max_autonoma": ""}
    banco = armar_contexto(
        tmp_path, guiones=guion_vpn(impacto="Alto", urgencia="Alta"),
        config=dataclasses.replace(base, politica=(fila,)),
    )
    try:
        respuesta = enviar(banco, TEXTO_VPN)
        assert respuesta.respuesta == mensajes.critica()  # BR-15(b): no hay politica que lo cambie
        assert [c["tipo"] for c in banco.correos()] == ["transferencia"]
        assert banco.tickets() == []
    finally:
        banco.cerrar()


def test_una_prioridad_no_critica_si_llega_a_la_aprobacion(abrir):
    banco = abrir(guiones=guion_vpn(impacto="Alto", urgencia="Media"))  # Alto x Media = Alta
    assert enviar(banco, TEXTO_VPN).resultado == "en_aprobacion"


def test_el_modelo_no_puede_pedir_una_prioridad_critica(abrir):
    # El Clasificador no tiene un campo de prioridad: uno inventado se descarta (BR-3).
    guion = guion_vpn(impacto="Bajo", urgencia="Baja")
    guion["clasificador"] = [{**guion["clasificador"][0], "prioridad": "Crítica"}]
    banco = abrir(guiones=guion)
    assert enviar(banco, TEXTO_VPN).resultado == "en_aprobacion"
    valores = banco.ctx.grafo.get_state({"configurable": {"thread_id": "h1"}}).values
    assert valores["prioridad"] == "Baja"


# --- Criterio 6: el proveedor de festivos falla (T-18, FR-16)


def test_con_festivos_caidos_el_ticket_lleva_la_nota_y_la_aprobacion_sigue_normal(abrir):
    festivos = FestivosSimulados([], fallar=True)
    banco = abrir(guiones=guion_vpn(), festivos=festivos)
    assert enviar(banco, TEXTO_VPN).resultado == "en_aprobacion"
    resultado = decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    assert resultado.respuesta.resultado == "registrado"
    assert banco.consulta("SELECT nota_sla, estado FROM tickets") == [
        ("SLA calculado sin festivos", "registrado")
    ]
    assert festivos.consultas >= 1


def test_con_una_lista_vacia_no_hay_nota(abrir):
    banco = abrir(guiones=guion_vpn(), festivos=FestivosSimulados([]))
    enviar(banco, TEXTO_VPN)
    decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    assert banco.consulta("SELECT nota_sla FROM tickets") == [(None,)]


def test_un_festivo_si_mueve_la_fecha_limite(abrir):
    # Medio x Media = 24 h habiles desde el miercoles 2-dic 10:00; con el viernes 4-dic festivo
    # la fecha limite pasa del lunes 7 al martes 8 (BR-16).
    banco = abrir(guiones=guion_vpn(), festivos=FestivosSimulados([date(2026, 12, 4)]))
    enviar(banco, TEXTO_VPN)
    valores = banco.ctx.grafo.get_state({"configurable": {"thread_id": "h1"}}).values
    assert valores["fecha_limite"] == "2026-12-08T10:00:00-06:00" and valores["nota_sla"] is None


def test_los_festivos_de_fin_de_ano_se_piden_tambien_del_anio_siguiente(abrir):
    festivos = FestivosSimulados([])
    banco = abrir(guiones=guion_vpn(), festivos=festivos)
    enviar(banco, TEXTO_VPN)
    assert festivos.consultas == 2  # el SLA puede cruzar el fin de ano
