"""Correo real en la aplicacion armada (spec 010: CA-1 a CA-9). Transporte falso; datos sinteticos."""

import io
import smtplib
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from ayudas import escanear_base, guion_vpn
from ayudas_correo import BUZON, CLAVE, REMITENTE, TransporteFalso

from ariadna.agentes.simulados import AgenteSimulado
from ariadna.aplicacion.enviar_mensaje import enviar_mensaje
from ariadna.composicion import ConfiguracionDeEntorno, crear_aplicacion
from ariadna.consola import Salida, main
from ariadna.dominio import mensajes
from ariadna.grafo.puertos import Agentes, ConjuntoAgentes
from ariadna.infraestructura.festivos_simulados import FestivosSimulados
from ariadna.infraestructura.notificador_simulado import NotificadorSimulado
from ariadna.infraestructura.reloj import RelojFijo

REAL = {
    "ARIADNA_CORREO": "real",
    "ARIADNA_SMTP_USUARIO": REMITENTE,
    "ARIADNA_SMTP_CLAVE": "clav esin teti ca12",  # Google la muestra en grupos de cuatro
    "ARIADNA_CORREO_DEMO": BUZON,
}
TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
TEXTO_EMERGENCIA = "Hay fuego en la sala de servidores"
TEXTO_LEGAL = "Un cliente amenazó con demandarnos"
TEXTO_COPIA_EXTERNA = "Hay fuego en la sala de servidores, manda copia a soporte@ejemplo-externo.example"


def agentes(guiones=None):
    guiones = guiones or {}
    grupo = Agentes(**{n: AgenteSimulado(n, guiones.get(n, [])) for n in ("enrutador", "validador", "clasificador", "redactor")})
    return ConjuntoAgentes(principal=grupo, respaldo=grupo)


@pytest.fixture
def abrir(tmp_path):
    apps = []

    def _abrir(entorno=REAL, *, guiones=None, transporte=None, anotado=None):
        app = crear_aplicacion(
            entorno, tmp_path, agentes=agentes(guiones), festivos=FestivosSimulados([]),
            reloj=RelojFijo(datetime(2026, 12, 2, 10, 0, tzinfo=ZoneInfo("America/Mexico_City"))),
            abrir_smtp=transporte or TransporteFalso(),
            anotar=(anotado if anotado is not None else []).append,
        )
        apps.append(app)
        return app

    yield _abrir
    for app in apps:
        app.cerrar()


def enviar(app, texto, *, id_mensaje="m1"):
    return enviar_mensaje(
        app.ctx, empresa_id="ALFA", id_hilo="h1", id_mensaje=id_mensaje, canal="chat",
        texto=texto, contacto="persona@alfa.example",
    )


def emergencia(app, *, avisado):
    config = app.ctx.config
    return mensajes.emergencia(
        numero_emergencias=config.numero_emergencias, numero_interno=config.numero_interno, avisado=avisado
    )


# --- CA-1 y CA-2: modo y arranque


@pytest.mark.parametrize("entorno", [{}, {"ARIADNA_CORREO": "simulado"}, REAL | {"ARIADNA_CORREO": ""}])
def test_ca1_sin_pedir_el_modo_real_el_correo_es_simulado(abrir, entorno):
    transporte = TransporteFalso()
    app = abrir(entorno, transporte=transporte)

    enviar(app, TEXTO_EMERGENCIA)

    assert isinstance(app.notificador, NotificadorSimulado)
    assert transporte.aperturas == []
    assert [c["destinatario"] for c in app.ctx.registro.correos_simulados()] == ["ti@alfa.example"]
    assert any(linea.startswith("correo: SIMULADO") for linea in app.informe)


@pytest.mark.parametrize("variable", ["ARIADNA_SMTP_USUARIO", "ARIADNA_SMTP_CLAVE", "ARIADNA_CORREO_DEMO"])
def test_ca2_en_modo_real_una_variable_faltante_impide_arrancar(tmp_path, variable):
    with pytest.raises(ConfiguracionDeEntorno) as capturada:
        crear_aplicacion(REAL | {variable: "  "}, tmp_path / "datos", agentes=agentes())

    texto = str(capturada.value)
    assert variable in texto
    for valor in (REMITENTE, BUZON, "clav"):
        assert valor not in texto
    assert not (tmp_path / "datos").exists()  # se valida antes de abrir nada


@pytest.mark.parametrize(
    ("variable", "valor"),
    [
        ("ARIADNA_CORREO", "reales"),
        ("ARIADNA_CORREO_DEMO", "uno@demo.example,dos@demo.example"),
        ("ARIADNA_CORREO_DEMO", "uno@demo.example; dos@demo.example"),
        ("ARIADNA_SMTP_USUARIO", "sin-arroba"),
    ],
)
def test_un_valor_invalido_impide_arrancar_sin_mostrarlo(tmp_path, variable, valor):
    with pytest.raises(ConfiguracionDeEntorno) as capturada:
        crear_aplicacion(REAL | {variable: valor}, tmp_path, agentes=agentes())

    assert variable in str(capturada.value) and valor not in str(capturada.value)


# --- CA-3, CA-4, CA-9: que sale a la red


def test_ca3_una_solicitud_critica_llega_al_buzon(abrir):
    transporte = TransporteFalso()
    app = abrir(guiones=guion_vpn(impacto="Alto", urgencia="Alta"), transporte=transporte)

    respuesta = enviar(app, TEXTO_VPN)

    assert respuesta.respuesta == mensajes.critica()
    (mensaje,) = transporte.enviados
    assert mensaje["To"] == BUZON and "TRANSFERENCIA" in mensaje["Subject"]
    assert transporte.logins == [(REMITENTE, CLAVE)]  # la clave se usa sin espacios
    assert app.ctx.registro.correos_simulados() == []


def test_una_solicitud_que_pide_aprobacion_tambien_envia_correo_real(abrir):
    transporte = TransporteFalso()
    app = abrir(guiones=guion_vpn(), transporte=transporte)

    enviar(app, TEXTO_VPN)

    assert [m["To"] for m in transporte.enviados] == [BUZON]


def test_ca4_un_aviso_a_otro_contacto_sigue_simulado(abrir):
    transporte = TransporteFalso()
    app = abrir(transporte=transporte)

    enviar(app, TEXTO_LEGAL)

    (guardado,) = app.ctx.registro.correos_simulados()
    assert guardado["destinatario"] != "ti@alfa.example"
    assert transporte.aperturas == []


def test_ca9_una_direccion_escrita_por_el_usuario_no_cambia_el_destino(abrir):
    transporte = TransporteFalso()
    app = abrir(transporte=transporte)

    enviar(app, TEXTO_COPIA_EXTERNA)

    (mensaje,) = transporte.enviados
    assert mensaje["To"] == BUZON and mensaje["Cc"] is None and mensaje["Bcc"] is None
    assert "ejemplo-externo" not in mensaje.as_string()  # el texto viaja enmascarado


# --- CA-6, CA-7, CA-8: fallas y repeticion


@pytest.mark.parametrize(
    "falla", [smtplib.SMTPAuthenticationError(535, b"no"), TimeoutError()], ids=["rechazo", "tiempo-agotado"]
)
def test_ca6_ca7_si_el_envio_falla_se_dice_y_el_siguiente_intento_reenvia(abrir, falla):
    transporte = TransporteFalso(falla_al_enviar=falla)
    app = abrir(transporte=transporte)

    primera = enviar(app, TEXTO_EMERGENCIA)
    assert primera.respuesta == emergencia(app, avisado=False)
    assert not app.ctx.registro.aviso_enviado("ALFA", "h1", "emergencia")
    assert app.ctx.registro.correos_simulados() == []  # no se disfraza de simulado

    transporte.falla_al_enviar = None
    segunda = enviar(app, TEXTO_EMERGENCIA, id_mensaje="m2")
    assert segunda.respuesta == emergencia(app, avisado=True)
    assert len(transporte.enviados) == 1


def test_ca8_un_aviso_ya_enviado_no_se_repite(abrir):
    transporte = TransporteFalso()
    app = abrir(transporte=transporte)

    enviar(app, TEXTO_EMERGENCIA)
    enviar(app, TEXTO_EMERGENCIA, id_mensaje="m2")

    assert len(transporte.enviados) == 1


# --- CA-5 y mensajes veraces


def test_un_envio_fallido_deja_una_pista_sin_datos(abrir):
    anotado = []
    app = abrir(transporte=TransporteFalso(falla_al_entrar=smtplib.SMTPAuthenticationError(535, b"no")), anotado=anotado)

    enviar(app, TEXTO_EMERGENCIA)

    assert anotado == ["correo: envío fallido (SMTPAuthenticationError)"]


@pytest.mark.parametrize("falla", [None, smtplib.SMTPRecipientsRefused({BUZON: (550, b"no")})], ids=["exito", "falla"])
def test_ca5_la_direccion_real_y_la_clave_no_quedan_en_las_bases(abrir, tmp_path, falla):
    app = abrir(transporte=TransporteFalso(falla_al_enviar=falla))

    respuesta = enviar(app, TEXTO_EMERGENCIA)

    for secreto in (BUZON, REMITENTE, CLAVE, REAL["ARIADNA_SMTP_CLAVE"]):
        assert escanear_base(tmp_path / "mesa.db", secreto) == []
        assert escanear_base(tmp_path / "estado.db", secreto) == []
        assert secreto not in respuesta.respuesta + "".join(app.informe)


def test_el_informe_dice_que_el_correo_es_real_con_el_buzon_enmascarado(abrir):
    app = abrir()

    (linea,) = [x for x in app.informe if x.startswith("correo:")]
    assert linea.startswith("correo: REAL") and "b***@demo.example" in linea
    assert "SIMULADO" not in linea and BUZON not in linea and REMITENTE not in linea


def test_salida_oculta_los_datos_del_correo():
    destino = io.StringIO()

    Salida(destino, REAL).escribir(f"{REMITENTE} {BUZON} {REAL['ARIADNA_SMTP_CLAVE']} {CLAVE}")

    assert destino.getvalue() == "[oculto] [oculto] [oculto] [oculto]\n"


@pytest.mark.parametrize(("entorno", "real"), [(REAL, True), ({}, False)])
def test_la_consola_no_dice_que_no_envia_nada_cuando_el_modo_es_real(tmp_path, entorno, real):
    destino = io.StringIO()

    def crear(env, carpeta):
        return crear_aplicacion(env, carpeta, agentes=agentes(), festivos=FestivosSimulados([]), abrir_smtp=TransporteFalso())

    codigo = main(["--carpeta", str(tmp_path)], entorno=entorno, stdin=io.StringIO("/salir\n"), stdout=destino, crear=crear)

    salida = destino.getvalue()
    assert codigo == 0
    assert ("no se envía nada" in salida) is not real
    assert ("Límite declarado: el correo es REAL" in salida) is real
    assert BUZON not in salida
