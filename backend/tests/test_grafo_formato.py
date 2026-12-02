"""Formato del ticket: una redaccion mas y luego transfiere (criterio 22, propuesta de la spec)."""

import pytest
from ayudas import DESCRIPCION_VPN, armar_contexto, enviar, guion_vpn

from ariadna.aplicacion.enviar_mensaje import Respuesta
from ariadna.dominio import mensajes

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
BUENA = {"resumen": "[Red y VPN] No conecta a la VPN — desde casa", "descripcion": DESCRIPCION_VPN}
RESUMEN_LARGO = {"resumen": "x" * 101, "descripcion": DESCRIPCION_VPN}
SIN_LINEA = {"resumen": "resumen corto", "descripcion": DESCRIPCION_VPN.split("\n")[0]}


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


def con_redacciones(*salidas):
    guion = guion_vpn()
    guion["redactor"] = list(salidas)
    return guion


@pytest.mark.parametrize("invalida", [RESUMEN_LARGO, SIN_LINEA], ids=["resumen-largo", "falta-linea"])
def test_si_el_formato_falla_se_redacta_una_vez_mas_y_sigue(abrir, invalida):
    banco = abrir(guiones=con_redacciones(invalida, BUENA))
    assert enviar(banco, TEXTO_VPN).resultado == "en_aprobacion"
    assert banco.llamadas("redactor") == (2, 0)
    assert "Resumen: [Red y VPN]" in banco.correos()[0]["cuerpo"]  # el aviso lleva la redaccion buena


@pytest.mark.parametrize("invalida", [RESUMEN_LARGO, SIN_LINEA], ids=["resumen-largo", "falta-linea"])
def test_si_falla_otra_vez_transfiere_sin_aprobacion_ni_ticket(abrir, invalida):
    banco = abrir(guiones=con_redacciones(invalida, invalida))
    respuesta = enviar(banco, TEXTO_VPN)
    assert respuesta == Respuesta(mensajes.falla_modelo(), "transferido")  # DP-17
    assert banco.llamadas("redactor") == (2, 0)  # nunca una tercera redaccion
    assert banco.tickets() == [] and banco.consulta("SELECT * FROM aprobaciones") == []
    (correo,) = banco.correos()
    assert correo["tipo"] == "transferencia"
    assert "La descripción redactada no cumplió el formato tras reintentar" in correo["cuerpo"]
    assert banco.consulta("SELECT motivo_rechazo_o_transferencia FROM medicion") == [("formato_invalido",)]


def test_un_formato_bueno_a_la_primera_no_redacta_dos_veces(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, TEXTO_VPN)
    assert banco.llamadas("redactor") == (1, 0)
