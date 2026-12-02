"""Categoria sensible o fuera del catalogo: transfiere (criterio 13; BR-14d, FR-13)."""

import dataclasses

import pytest
from ayudas import armar_contexto, enviar, guion_vpn

from ariadna.aplicacion.enviar_mensaje import Respuesta
from ariadna.dominio import mensajes
from ariadna.infraestructura.semillas import cargar_configuracion

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"


def config_con_vpn_sensible():
    """Las semillas de TI no traen ninguna categoria sensible: se marca una para la prueba."""
    base = cargar_configuracion("ALFA")
    catalogo = tuple(
        {**f, "sensible": "si"} if f["subcategoria"] == "VPN" else f for f in base.catalogo_ti
    )
    return dataclasses.replace(base, catalogo_ti=catalogo)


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


def test_una_categoria_sensible_transfiere_sin_redactar_ni_registrar(abrir):
    banco = abrir(guiones=guion_vpn(), config=config_con_vpn_sensible())
    respuesta = enviar(banco, TEXTO_VPN)
    assert respuesta == Respuesta(mensajes.pidio_persona(), "transferido")
    assert banco.llamadas("redactor") == (0, 0) and banco.tickets() == []
    (correo,) = banco.correos()
    assert correo["tipo"] == "transferencia" and correo["destinatario"] == "ti@alfa.example"
    assert "La categoría es sensible y requiere la atención de una persona" in correo["cuerpo"]
    assert "Categoría probable: Red y VPN" in correo["cuerpo"]
    assert banco.consulta("SELECT motivo_rechazo_o_transferencia FROM medicion") == [("categoria_sensible",)]


def test_la_categoria_sensible_no_pregunta_nada_antes_de_transferir(abrir):
    guion = guion_vpn(campos={"sistema_operativo": None})  # faltan datos, pero la categoria manda
    banco = abrir(guiones=guion, config=config_con_vpn_sensible())
    assert enviar(banco, TEXTO_VPN).resultado == "transferido"


def test_una_categoria_fuera_del_catalogo_transfiere_con_falla_de_modelo(abrir):
    guion = guion_vpn()
    inventada = {"categoria": "Inventada", "subcategoria": "X", "impacto": "Medio", "urgencia": "Media"}
    guion["clasificador"] = [inventada] * 4
    banco = abrir(guiones=guion, respaldos={"clasificador": [inventada]})
    respuesta = enviar(banco, TEXTO_VPN)
    assert respuesta == Respuesta(mensajes.falla_modelo(), "transferido")
    assert banco.tickets() == [] and banco.llamadas("redactor") == (0, 0)


def test_con_la_categoria_normal_sigue_a_la_aprobacion(abrir):
    banco = abrir(guiones=guion_vpn())
    assert enviar(banco, TEXTO_VPN).resultado == "en_aprobacion"
