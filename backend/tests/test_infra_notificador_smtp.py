"""Adaptador de correo real (spec 010: CA-4 a CA-7). Transporte falso; direcciones sinteticas."""

import smtplib
import ssl
import traceback

import pytest
from ayudas_correo import BUZON, CLAVE, REMITENTE, TransporteFalso

from ariadna.grafo.puertos import Correo, ErrorDeEnvio
from ariadna.infraestructura.notificador_smtp import NotificadorSmtp

CONTACTO_TI = "ti@alfa.example"


class SimuladoFalso:
    def __init__(self):
        self.recibidos = []

    def enviar(self, correo):
        self.recibidos.append(correo)


def correo(destinatario=CONTACTO_TI, asunto="[Ariadna · TRANSFERENCIA] ALFA h1", cuerpo="Motivo: prueba\nñ"):
    return Correo("transferencia", "ALFA", "h1", destinatario, asunto, cuerpo)


def armar(transporte, anotado=None):
    simulado = SimuladoFalso()
    notificador = NotificadorSmtp(
        simulado, contacto_ti=CONTACTO_TI, usuario=REMITENTE, clave=CLAVE, buzon=BUZON, abrir=transporte,
        anotar=(anotado if anotado is not None else []).append,
    )
    return notificador, simulado


def test_lo_dirigido_a_ti_se_envia_al_buzon_y_no_se_guarda_como_simulado():
    transporte = TransporteFalso()
    notificador, simulado = armar(transporte)

    notificador.enviar(correo())

    (mensaje,) = transporte.enviados
    assert mensaje["From"] == REMITENTE and mensaje["To"] == BUZON
    assert mensaje["Subject"] == "[Ariadna · TRANSFERENCIA] ALFA h1"
    assert mensaje.get_content() == "Motivo: prueba\nñ\n"
    assert mensaje["Cc"] is None and mensaje["Bcc"] is None
    assert transporte.logins == [(REMITENTE, CLAVE)]
    assert simulado.recibidos == []


def test_ca4_otro_destinatario_sigue_simulado_y_no_abre_la_red():
    transporte = TransporteFalso()
    notificador, simulado = armar(transporte)
    otro = correo(destinatario="legal@alfa.example")

    notificador.enviar(otro)

    assert transporte.aperturas == []
    assert simulado.recibidos == [otro]


def test_la_conexion_lleva_tiempo_limite_y_verifica_el_certificado():
    transporte = TransporteFalso()
    notificador, _ = armar(transporte)

    notificador.enviar(correo())

    ((servidor, puerto, espera, contexto),) = transporte.aperturas
    assert (servidor, puerto, espera) == ("smtp.gmail.com", 465, 10)
    assert contexto.verify_mode == ssl.CERT_REQUIRED and contexto.check_hostname


def test_sin_inyectar_transporte_se_usa_smtp_con_tls():
    notificador = NotificadorSmtp(
        SimuladoFalso(), contacto_ti=CONTACTO_TI, usuario=REMITENTE, clave=CLAVE, buzon=BUZON
    )
    assert notificador._abrir is smtplib.SMTP_SSL


def test_un_salto_de_linea_en_el_asunto_no_impide_el_envio():
    transporte = TransporteFalso()
    notificador, _ = armar(transporte)

    notificador.enviar(correo(asunto="Aviso\r\nBcc: otro@ejemplo-externo.example"))

    (mensaje,) = transporte.enviados
    assert mensaje["Subject"] == "Aviso Bcc: otro@ejemplo-externo.example"
    assert mensaje["Bcc"] is None and mensaje["To"] == BUZON


FALLAS = [
    ("falla_al_abrir", TimeoutError(f"timed out {BUZON}")),  # CA-7
    ("falla_al_abrir", OSError(f"red caida para {BUZON} con {CLAVE}")),
    ("falla_al_entrar", smtplib.SMTPAuthenticationError(535, f"{REMITENTE} {CLAVE}".encode())),
    ("falla_al_enviar", smtplib.SMTPRecipientsRefused({BUZON: (550, b"no existe")})),
    ("falla_al_enviar", TimeoutError(BUZON)),
    ("falla_al_enviar", RuntimeError(f"{BUZON} {CLAVE}")),
]


@pytest.mark.parametrize(("paso", "falla"), FALLAS)
def test_ca5_ca6_ca7_cualquier_falla_es_error_de_envio_sin_datos(paso, falla):
    anotado = []
    notificador, simulado = armar(TransporteFalso(**{paso: falla}), anotado)

    with pytest.raises(ErrorDeEnvio) as capturada:
        notificador.enviar(correo())

    error = capturada.value
    assert str(error) == type(falla).__name__
    assert error.__cause__ is None and error.__context__ is None  # sin excepcion encadenada
    todo = "".join(traceback.format_exception(error) + anotado)
    for secreto in (BUZON, CLAVE, REMITENTE):
        assert secreto not in todo
    assert anotado == [f"correo: envío fallido ({type(falla).__name__})"]  # queda una pista para diagnosticar
    assert simulado.recibidos == []


def test_si_el_servidor_ya_acepto_el_correo_un_fallo_al_despedirse_no_cuenta_como_no_enviado():
    transporte = TransporteFalso(falla_al_salir=smtplib.SMTPResponseException(421, b"adios"))
    notificador, _ = armar(transporte)

    notificador.enviar(correo())  # no lanza: reintentar mandaria el correo dos veces

    assert len(transporte.enviados) == 1
