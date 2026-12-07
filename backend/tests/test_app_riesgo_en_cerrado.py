"""BR-13, BR-18 y SRS 4.2: el riesgo se evalua en CADA mensaje, tambien en un hilo cerrado o a medias (spec 006 §6)."""

import pytest

from ariadna.agentes.contratos import ServicioNoDisponible
from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.aplicacion.enviar_mensaje import HiloInterrumpido
from ariadna.aplicacion.vista_hilo import ver_hilo
from ariadna.dominio import mensajes

from ayudas import armar_contexto, enviar, guion_vpn

TEXTO_VPN = "No conecta la VPN desde casa"
FUEGO = "Hay fuego en el cuarto de máquinas y un compañero se quemó"
DEMANDA = "Un cliente amenazó con demandarnos si no resolvemos hoy"


@pytest.fixture
def abrir(tmp_path):
    abiertos = []

    def crear(**opciones):
        banco = armar_contexto(tmp_path, **opciones)
        abiertos.append(banco)
        return banco

    yield crear
    for banco in abiertos:
        banco.cerrar()


def _aprobado(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, TEXTO_VPN)
    decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    return banco


@pytest.mark.parametrize(("texto", "aviso"), [(FUEGO, "emergencia"), (DEMANDA, "escalamiento")])
def test_un_riesgo_en_un_hilo_ya_registrado_se_atiende_sin_reabrirlo(abrir, texto, aviso):
    banco = _aprobado(abrir)
    antes = len(banco.correos())
    respuesta = enviar(banco, texto, id_mensaje="m2")
    assert respuesta.resultado == "transferido"
    assert respuesta.respuesta != mensajes.hilo_cerrado()
    assert len(banco.correos()) == antes + 1
    assert len(banco.tickets()) == 1  # ni ticket nuevo ni folio nuevo
    hilo = ver_hilo(banco.ctx, id_hilo="h1")
    assert hilo["avisoFijo"] == aviso and hilo["estado"] == "aprobada"
    assert hilo["datos"]["folio"] == "ALFA-TI-2026-000001"


def test_el_aviso_fijo_no_se_quita_con_los_mensajes_siguientes(abrir):
    banco = _aprobado(abrir)
    enviar(banco, FUEGO, id_mensaje="m2")
    assert enviar(banco, "gracias", id_mensaje="m3").respuesta == mensajes.hilo_cerrado()
    hilo = ver_hilo(banco.ctx, id_hilo="h1")
    assert hilo["avisoFijo"] == "emergencia" and hilo["estado"] == "hilo_cerrado"


def test_una_emergencia_durante_la_espera_deja_el_aviso_fijo_y_la_aprobacion_pendiente(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, TEXTO_VPN)
    enviar(banco, FUEGO, id_mensaje="m2")
    hilo = ver_hilo(banco.ctx, id_hilo="h1")
    assert hilo["estado"] == "en_revision" and hilo["avisoFijo"] == "emergencia"
    decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=False)
    assert ver_hilo(banco.ctx, id_hilo="h1")["avisoFijo"] == "emergencia"


def test_un_riesgo_en_un_hilo_a_medias_tambien_se_atiende(abrir):
    banco = abrir(guiones={"enrutador": [ServicioNoDisponible(None)]})
    enviar(banco, TEXTO_VPN)
    with pytest.raises(HiloInterrumpido):
        enviar(banco, "¿sigues ahí?", id_mensaje="m2")  # sin riesgo, igual que antes
    respuesta = enviar(banco, FUEGO, id_mensaje="m3")
    assert respuesta.resultado == "transferido" and "911" in respuesta.respuesta
    assert ver_hilo(banco.ctx, id_hilo="h1")["avisoFijo"] == "emergencia"
