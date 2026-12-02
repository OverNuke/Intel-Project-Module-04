"""Senal del Enrutador (criterio 12; FR-47): solo vale si cita literalmente el mensaje."""

import pytest
from ayudas import armar_contexto, enviar, guion_vpn

from ariadna.dominio import mensajes

MENSAJE = "La facturación quedó detenida y el cliente podría irse con la competencia"
CITA = "el cliente podría irse con la competencia"


def enrutador(tipo="perdida", criterio="ESC-P3", evidencia=CITA, ruta="incidente"):
    return {"ruta": ruta, "area": "TI",
            "escalamiento": {"tipo": tipo, "criterio": criterio, "evidencia": evidencia}}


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


def test_una_senal_valida_transfiere_y_avisa_al_contacto_de_su_tipo(abrir):
    banco = abrir(guiones={"enrutador": [enrutador()]})
    respuesta = enviar(banco, MENSAJE)
    assert respuesta.respuesta == mensajes.escalamiento(tipo="perdida")
    assert respuesta.resultado == "transferido"
    (correo,) = banco.correos()
    assert correo["tipo"] == "perdida" and correo["destinatario"] == "operaciones@alfa.example"
    assert "Fuente: enrutador" in correo["cuerpo"] and CITA in correo["cuerpo"] and "ESC-P3" in correo["cuerpo"]
    assert banco.llamadas("validador") == (0, 0) and banco.tickets() == []
    assert banco.consulta("SELECT criterio_id, fuente FROM activaciones") == [("ESC-P3", "enrutador")]


@pytest.mark.parametrize(
    "senal",
    [
        enrutador(evidencia="perderemos todo el dinero del año"),  # inventada: no es cita literal
        enrutador(evidencia="facturación detenida"),  # menos de 3 palabras
        enrutador(evidencia=" ".join(["la"] * 21)),  # mas de 20 palabras
        enrutador(tipo="invento"),  # tipo desconocido
        enrutador(tipo="emergencia"),  # la emergencia no viene de la senal
        enrutador(evidencia=""),
    ],
    ids=["inventada", "corta", "larga", "tipo-desconocido", "tipo-emergencia", "vacia"],
)
def test_una_senal_inventada_o_sin_cita_literal_se_ignora_y_se_audita(abrir, senal):
    guion = guion_vpn()
    guion["enrutador"] = [senal]
    banco = abrir(guiones=guion)
    respuesta = enviar(banco, MENSAJE)
    assert respuesta.resultado == "en_aprobacion"  # el flujo normal continua
    assert banco.correos()[0]["tipo"] == "aprobacion" and len(banco.correos()) == 1
    assert banco.consulta("SELECT veredicto, motivo FROM auditoria") == [("permitir", "senal_ignorada")]
    assert banco.consulta("SELECT * FROM activaciones") == []


def test_sin_senal_o_con_tipo_ninguno_no_se_audita_nada(abrir):
    guion = guion_vpn()
    guion["enrutador"] = [{"ruta": "incidente", "area": "TI",
                           "escalamiento": {"tipo": "ninguno", "criterio": None, "evidencia": ""}}]
    banco = abrir(guiones=guion)
    assert enviar(banco, MENSAJE).resultado == "en_aprobacion"
    assert banco.consulta("SELECT * FROM auditoria") == []


def test_la_senal_solo_se_evalua_en_el_primer_mensaje(abrir):
    # Con las listas ya evaluadas, la senal del modelo es una segunda fase solo del primer mensaje.
    guion = guion_vpn()
    banco = abrir(guiones=guion)
    enviar(banco, MENSAJE)
    assert banco.llamadas("enrutador") == (1, 0)
