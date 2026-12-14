"""El aviso solo dice «ya avisé» si se entregó (spec 012, criterios 1 a 7 y P-8).

«Entregado» es: el notificador lo mando a una persona fuera del sistema (SMTP aceptado). Registrarlo en
`correos_simulados` no es entregarlo. Estas pruebas usan el armado de produccion (`crear_aplicacion`), no el montaje
de `ayudas.py`, para ver lo que de verdad ocurre con el notificador por omision. Transporte falso; datos sinteticos.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from ayudas import armar_contexto, guion_vpn
from ayudas import enviar as enviar_en_banco
from ayudas_correo import BUZON, CLAVE, REMITENTE, TransporteFalso

from ariadna.agentes.simulados import AgenteSimulado
from ariadna.aplicacion.enviar_mensaje import enviar_mensaje
from ariadna.aplicacion.vista_hilo import ver_hilo
from ariadna.composicion import crear_aplicacion
from ariadna.dominio import mensajes
from ariadna.grafo.puertos import Agentes, ConjuntoAgentes
from ariadna.infraestructura.festivos_simulados import FestivosSimulados
from ariadna.infraestructura.reloj import RelojFijo

HORA = datetime(2026, 12, 2, 10, 0, tzinfo=ZoneInfo("America/Mexico_City"))
SIMULADO: dict[str, str] = {}
REAL = {
    "ARIADNA_CORREO": "real", "ARIADNA_SMTP_USUARIO": REMITENTE, "ARIADNA_SMTP_CLAVE": CLAVE,
    "ARIADNA_CORREO_DEMO": BUZON,
}
FUEGO = "Hay fuego en la sala de servidores"
DEMANDA = "Un cliente amenazó con demandarnos"
VPN = "No puedo conectarme a la VPN desde casa"
NO_PUDE_AVISAR = "No pude avisar a una persona del área; comunícate directamente con la mesa de TI."
YA_AVISE = "ya avisé"


@pytest.fixture
def abrir(tmp_path):
    apps = []

    def _abrir(entorno=SIMULADO, *, guiones=None, transporte=None):
        guiones = guiones or {}
        grupo = Agentes(**{n: AgenteSimulado(n, guiones.get(n, [])) for n in ("enrutador", "validador", "clasificador", "redactor")})
        app = crear_aplicacion(
            entorno, tmp_path / str(len(apps)), agentes=ConjuntoAgentes(principal=grupo, respaldo=grupo),
            festivos=FestivosSimulados([]), reloj=RelojFijo(HORA), abrir_smtp=transporte or TransporteFalso(),
        )
        apps.append(app)
        return app

    yield _abrir
    for app in apps:
        app.cerrar()


def enviar(app, texto, *, id_mensaje="m1", id_hilo="h1"):
    return enviar_mensaje(
        app.ctx, empresa_id="ALFA", id_hilo=id_hilo, id_mensaje=id_mensaje, canal="chat",
        texto=texto, contacto="persona@alfa.example",
    )


def _emergencia(app, *, avisado):
    c = app.ctx.config
    return mensajes.emergencia(numero_emergencias=c.numero_emergencias, numero_interno=c.numero_interno, avisado=avisado)


# --- Criterio 1: emergencia con el correo simulado


def test_c1_una_emergencia_con_el_correo_simulado_no_afirma_haber_avisado(abrir):
    app = abrir()

    respuesta = enviar(app, FUEGO).respuesta

    assert "911" in respuesta and "ext. 100" in respuesta  # la emergencia sale siempre (BR-15)
    assert YA_AVISE not in respuesta
    assert NO_PUDE_AVISAR in respuesta
    assert respuesta == _emergencia(app, avisado=False)
    assert len(app.ctx.registro.correos_simulados()) == 1  # el correo se sigue registrando
    assert app.ctx.registro.aviso_enviado("ALFA", "h1", "emergencia")  # registrado (Q-3)...
    assert not app.ctx.registro.aviso_entregado("ALFA", "h1", "emergencia")  # ...pero no entregado


# --- Criterio 2: los demas motivos


def test_c2_un_escalamiento_simulado_no_dice_que_se_paso_a_nadie(abrir):
    respuesta = enviar(abrir(), DEMANDA).respuesta

    assert respuesta == mensajes.escalamiento(tipo="legal", avisado=False)
    assert "lo pasé" not in respuesta and "te contactará" not in respuesta


def test_c2_una_prioridad_critica_simulada_no_dice_que_se_paso_a_nadie(abrir):
    respuesta = enviar(abrir(guiones=guion_vpn(impacto="Alto", urgencia="Alta")), VPN).respuesta

    assert respuesta == mensajes.critica(avisado=False)
    assert NO_PUDE_AVISAR in respuesta and YA_AVISE not in respuesta.lower()


@pytest.mark.parametrize("motivo", ["preguntas_agotadas", "prioridad_critica", "falla_modelo", "formato_invalido", "categoria_sensible"])
def test_c2_todo_motivo_de_transferencia_sin_entrega_termina_en_la_frase_aprobada(motivo):
    texto = mensajes.texto_de_motivo(motivo, avisado=False)

    assert NO_PUDE_AVISAR in texto
    assert "ya avisé" not in texto.lower() and "te contactarán" not in texto and "pasé tu solicitud" not in texto.lower()


# --- Criterios 3 a 5: SMTP real


def test_c3_con_entrega_real_a_ti_la_emergencia_dice_ya_avise(abrir):
    transporte = TransporteFalso()
    app = abrir(REAL, transporte=transporte)

    respuesta = enviar(app, FUEGO).respuesta

    assert respuesta == _emergencia(app, avisado=True) and YA_AVISE in respuesta
    assert len(transporte.enviados) == 1
    assert app.ctx.registro.aviso_entregado("ALFA", "h1", "emergencia")


def test_c3_con_entrega_real_a_ti_una_transferencia_dice_que_se_paso(abrir):
    app = abrir(REAL, guiones=guion_vpn(impacto="Alto", urgencia="Alta"), transporte=TransporteFalso())

    assert enviar(app, VPN).respuesta == mensajes.critica(avisado=True)
    assert app.ctx.registro.aviso_entregado("ALFA", "h1", "transferencia")


def test_c4_en_modo_real_un_aviso_a_un_area_no_se_entrega_y_lo_dice(abrir):
    transporte = TransporteFalso()
    app = abrir(REAL, transporte=transporte)

    respuesta = enviar(app, DEMANDA).respuesta

    assert respuesta == mensajes.escalamiento(tipo="legal", avisado=False)
    assert transporte.aperturas == []
    assert len(app.ctx.registro.correos_simulados()) == 1
    assert app.ctx.registro.aviso_enviado("ALFA", "h1", "legal")
    assert not app.ctx.registro.aviso_entregado("ALFA", "h1", "legal")


def test_c5_si_el_smtp_rechaza_se_dice_y_el_aviso_no_queda_marcado(abrir):
    app = abrir(REAL, transporte=TransporteFalso(falla_al_enviar=TimeoutError()))

    respuesta = enviar(app, FUEGO).respuesta

    assert respuesta == _emergencia(app, avisado=False)
    assert not app.ctx.registro.aviso_enviado("ALFA", "h1", "emergencia")
    assert not app.ctx.registro.aviso_entregado("ALFA", "h1", "emergencia")


# --- P-8: la segunda activacion conserva lo que paso con la primera


def test_p8_la_segunda_activacion_simulada_sigue_diciendo_que_no_se_pudo_avisar(abrir):
    app = abrir()

    primera = enviar(app, FUEGO).respuesta
    segunda = enviar(app, FUEGO, id_mensaje="m2").respuesta

    assert primera == segunda == _emergencia(app, avisado=False)
    assert len(app.ctx.registro.correos_simulados()) == 1  # un correo por hilo y tipo


def test_p8_la_segunda_activacion_con_entrega_real_sigue_diciendo_ya_avise(abrir):
    transporte = TransporteFalso()
    app = abrir(REAL, transporte=transporte)

    enviar(app, FUEGO)
    segunda = enviar(app, FUEGO, id_mensaje="m2").respuesta

    assert segunda == _emergencia(app, avisado=True)
    assert len(transporte.enviados) == 1


# --- Sondas del verificador independiente (spec 012, D2)


def test_si_el_smtp_acepto_el_correo_un_fallo_al_cerrar_la_conexion_cuenta_como_entregado(abrir):
    app = abrir(REAL, transporte=TransporteFalso(falla_al_salir=TimeoutError()))

    respuesta = enviar(app, FUEGO).respuesta

    assert respuesta == _emergencia(app, avisado=True)
    assert app.ctx.registro.aviso_entregado("ALFA", "h1", "emergencia")


def test_dos_hilos_con_el_mismo_tipo_guardan_cada_uno_su_propio_resultado(abrir):
    transporte = TransporteFalso()
    app = abrir(REAL, transporte=transporte)

    enviar(app, FUEGO, id_hilo="h1")  # llega a TI
    enviar(app, DEMANDA, id_hilo="h2", id_mensaje="m2")  # a Juridico: simulado

    assert ver_hilo(app.ctx, id_hilo="h1")["datos"]["avisado"] is True
    assert ver_hilo(app.ctx, id_hilo="h2")["datos"]["avisado"] is False
    assert not app.ctx.registro.aviso_entregado("ALFA", "h1", "legal")  # otro tipo del mismo hilo


# --- Criterio 7: NFR-16


def test_c7_la_emergencia_sin_entrega_cabe_en_80_palabras_y_no_hace_preguntas(abrir):
    respuesta = enviar(abrir(), FUEGO).respuesta

    assert len(respuesta.split()) <= 80 and "?" not in respuesta


# --- Criterio 6: el registro no cambia, solo el texto


def _conteos(banco):
    tablas = [f[0] for f in banco.consulta("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
    return {t: banco.consulta(f"SELECT COUNT(*) FROM {t}")[0][0] for t in tablas}


@pytest.mark.parametrize("texto", [FUEGO, DEMANDA])
def test_c6_las_filas_guardadas_son_las_mismas_con_o_sin_entrega(tmp_path, texto):
    conteos = {}
    for entrega in (False, True):
        carpeta = tmp_path / str(entrega)
        carpeta.mkdir()
        banco = armar_contexto(carpeta, finge_entrega=entrega)
        enviar_en_banco(banco, texto)
        conteos[entrega] = _conteos(banco)
        banco.cerrar()

    assert conteos[False] == conteos[True]
