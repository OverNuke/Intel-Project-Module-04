"""Notificador y festivos simulados; aviso unico por hilo y tipo (P-8, P-1, D-17)."""

import sqlite3
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest
from ayudas_correo import BUZON, CLAVE, REMITENTE, TransporteFalso

from ariadna.grafo.avisos import armar_correo, enviar_aviso_unico
from ariadna.grafo.puertos import Correo, ErrorDeEnvio
from ariadna.infraestructura.esquema import COLUMNAS_NUEVAS, DDL
from ariadna.infraestructura.festivos_simulados import FestivosSimulados
from ariadna.infraestructura.mesa_db import MesaDB
from ariadna.infraestructura.notificador_simulado import NotificadorSimulado
from ariadna.infraestructura.notificador_smtp import NotificadorSmtp
from ariadna.infraestructura.reloj import RelojFijo
from ariadna.infraestructura.semillas import cargar_configuracion

HOY = datetime(2026, 12, 2, 10, 0, tzinfo=ZoneInfo("America/Mexico_City"))


@pytest.fixture(scope="module")
def config():
    return cargar_configuracion("ALFA")


@pytest.fixture
def db(tmp_path):
    base = MesaDB(tmp_path / "mesa.db", reloj=RelojFijo(HOY))
    yield base
    base.cerrar()


@pytest.fixture
def notificador(db):
    return NotificadorSimulado(db, RelojFijo(HOY))


def correo(tipo="emergencia", id_hilo="h1"):
    return Correo(tipo, "ALFA", id_hilo, "ti@alfa.example", "Asunto", "Cuerpo")


# --- Notificador simulado


def test_el_notificador_guarda_cada_correo_en_su_tabla(db, notificador):
    notificador.enviar(correo())
    (guardado,) = db.correos_simulados()
    assert guardado["destinatario"] == "ti@alfa.example" and guardado["tipo"] == "emergencia"
    assert guardado["enviado_en"] == HOY.isoformat()


def test_fallar_siguientes_lanza_error_de_envio_y_no_guarda_nada(db, notificador):
    notificador.fallar_siguientes(2)
    for _ in range(2):
        with pytest.raises(ErrorDeEnvio):
            notificador.enviar(correo())
    assert db.correos_simulados() == []
    notificador.enviar(correo())
    assert len(db.correos_simulados()) == 1


def test_el_notificador_cuenta_los_intentos(notificador):
    notificador.fallar_siguientes(1)
    with pytest.raises(ErrorDeEnvio):
        notificador.enviar(correo())
    notificador.enviar(correo())
    assert notificador.intentos == 2


# --- Aviso unico (P-8)


def test_un_envio_exitoso_marca_el_tipo_y_devuelve_true(db, notificador):
    assert enviar_aviso_unico(registro=db, notificador=notificador, correo=correo()) is True
    assert db.aviso_enviado("ALFA", "h1", "emergencia") is True
    assert len(db.correos_simulados()) == 1


def test_el_mismo_tipo_en_el_mismo_hilo_no_se_vuelve_a_enviar(db, notificador):
    enviar_aviso_unico(registro=db, notificador=notificador, correo=correo())
    assert enviar_aviso_unico(registro=db, notificador=notificador, correo=correo()) is True
    assert len(db.correos_simulados()) == 1 and notificador.intentos == 1


def test_un_envio_fallido_no_marca_y_devuelve_false(db, notificador):
    notificador.fallar_siguientes(1)
    assert enviar_aviso_unico(registro=db, notificador=notificador, correo=correo()) is False
    assert db.aviso_enviado("ALFA", "h1", "emergencia") is False
    assert db.correos_simulados() == []


def test_la_siguiente_activacion_reintenta_y_marca(db, notificador):
    notificador.fallar_siguientes(1)
    assert enviar_aviso_unico(registro=db, notificador=notificador, correo=correo()) is False
    assert enviar_aviso_unico(registro=db, notificador=notificador, correo=correo()) is True
    assert db.aviso_enviado("ALFA", "h1", "emergencia") is True
    assert len(db.correos_simulados()) == 1


def test_tipos_distintos_en_el_mismo_hilo_se_envian_los_dos(db, notificador):
    enviar_aviso_unico(registro=db, notificador=notificador, correo=correo("emergencia"))
    enviar_aviso_unico(registro=db, notificador=notificador, correo=correo("legal"))
    assert len(db.correos_simulados()) == 2


def test_el_mismo_tipo_en_otro_hilo_se_envia(db, notificador):
    enviar_aviso_unico(registro=db, notificador=notificador, correo=correo(id_hilo="h1"))
    enviar_aviso_unico(registro=db, notificador=notificador, correo=correo(id_hilo="h2"))
    assert len(db.correos_simulados()) == 2


def test_un_error_que_no_es_de_envio_sale_y_no_marca(db):
    class Roto:
        def enviar(self, correo):
            raise TypeError("fallo de programacion")

    with pytest.raises(TypeError):
        enviar_aviso_unico(registro=db, notificador=Roto(), correo=correo())
    assert db.aviso_enviado("ALFA", "h1", "emergencia") is False


# --- Destinatarios: siempre de la Configuracion (P-1)


@pytest.mark.parametrize(
    ("tipo", "esperado"),
    [
        ("emergencia", "ti@alfa.example"),  # las semillas no traen contacto de emergencias
        ("perdida", "operaciones@alfa.example"),
        ("laboral", "rh@alfa.example"),
        ("legal", "juridico@alfa.example"),
        ("transferencia", "ti@alfa.example"),
        ("aprobacion", "ti@alfa.example"),
    ],
)
def test_el_destinatario_sale_de_la_configuracion_segun_el_tipo(config, tipo, esperado):
    armado = armar_correo(config=config, tipo=tipo, id_hilo="h1", asunto="A", cuerpo="C")
    assert armado == Correo(tipo, "ALFA", "h1", esperado, "A", "C")


def test_un_texto_con_una_direccion_externa_no_cambia_el_destinatario(config):
    externo = "atacante@externo.example"
    armado = armar_correo(
        config=config, tipo="legal", id_hilo="h1",
        asunto=f"Enviar a {externo}", cuerpo=f"Copia a {externo}",
    )
    assert armado.destinatario == "juridico@alfa.example"


def test_un_tipo_que_no_es_un_rol_conocido_falla_en_vez_de_usarse_como_direccion(config):
    with pytest.raises(ValueError, match="atacante"):
        armar_correo(config=config, tipo="atacante@externo.example", id_hilo="h", asunto="A", cuerpo="C")


# --- Festivos simulados


def test_festivos_simulados_devuelven_una_lista_y_cuentan_consultas():
    festivos = FestivosSimulados([date(2026, 12, 25)])
    assert festivos.consultar(2026) == [date(2026, 12, 25)]
    assert festivos.consultas == 1


def test_festivos_simulados_solo_devuelven_los_del_anio_pedido():
    festivos = FestivosSimulados([date(2026, 12, 25), date(2027, 1, 1)])
    assert festivos.consultar(2027) == [date(2027, 1, 1)]


def test_festivos_simulados_pueden_fallar_a_proposito():
    festivos = FestivosSimulados([], fallar=True)
    with pytest.raises(RuntimeError, match="festivos"):
        festivos.consultar(2026)
    assert festivos.consultas == 1


# --- Entrega del aviso (spec 012): «registrado» no es «entregado»


def test_marcar_aviso_guarda_si_se_entrego_y_por_omision_no(db):
    db.marcar_aviso("ALFA", "h1", "emergencia")
    db.marcar_aviso("ALFA", "h1", "legal", entregado=True)

    assert db.aviso_enviado("ALFA", "h1", "emergencia") and not db.aviso_entregado("ALFA", "h1", "emergencia")
    assert db.aviso_enviado("ALFA", "h1", "legal") and db.aviso_entregado("ALFA", "h1", "legal")
    assert not db.aviso_entregado("ALFA", "h1", "nunca-se-envio")


@pytest.mark.parametrize(("primero", "despues"), [(True, False), (False, True)])
def test_una_segunda_marca_no_cambia_lo_que_ya_se_guardo(db, primero, despues):
    db.marcar_aviso("ALFA", "h1", "emergencia", entregado=primero)
    db.marcar_aviso("ALFA", "h1", "emergencia", entregado=despues)  # P-8: INSERT OR IGNORE

    assert db.aviso_entregado("ALFA", "h1", "emergencia") is primero


def test_enviar_aviso_unico_marca_la_entrega_segun_el_notificador(db, notificador):
    assert enviar_aviso_unico(registro=db, notificador=notificador, correo=correo()) is True
    assert db.aviso_enviado("ALFA", "h1", "emergencia") and not db.aviso_entregado("ALFA", "h1", "emergencia")

    finge = NotificadorSimulado(db, RelojFijo(HOY), finge_entrega=True)
    assert enviar_aviso_unico(registro=db, notificador=finge, correo=correo(id_hilo="h2")) is True
    assert db.aviso_enviado("ALFA", "h2", "emergencia") and db.aviso_entregado("ALFA", "h2", "emergencia")


def test_un_envio_que_falla_no_marca_ni_registra_entrega(db, notificador):
    notificador.fallar_siguientes(1)

    assert enviar_aviso_unico(registro=db, notificador=notificador, correo=correo()) is False
    assert not db.aviso_enviado("ALFA", "h1", "emergencia") and not db.aviso_entregado("ALFA", "h1", "emergencia")


def test_una_mesa_db_anterior_a_la_columna_entregado_se_migra_sin_perder_filas_y_se_puede_reabrir(tmp_path):
    ruta = tmp_path / "mesa.db"
    vieja = sqlite3.connect(ruta)
    vieja.executescript(DDL)
    for tabla, columnas in COLUMNAS_NUEVAS.items():  # todo lo que existia antes de esta columna
        for columna in columnas:
            if not (tabla == "avisos_enviados" and columna == "entregado"):
                vieja.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} TEXT")
    vieja.execute("INSERT INTO avisos_enviados (empresa_id, id_hilo, tipo) VALUES ('ALFA', 'h1', 'emergencia')")
    vieja.commit()
    vieja.close()
    for _ in range(2):  # reabrir no repite ni rompe la migracion
        db = MesaDB(ruta, reloj=RelojFijo(HOY))
        columnas = {fila[1] for fila in db.conexion.execute("PRAGMA table_info(avisos_enviados)")}
        assert "entregado" in columnas
        assert db.aviso_enviado("ALFA", "h1", "emergencia")  # la fila vieja sigue ahi
        assert not db.aviso_entregado("ALFA", "h1", "emergencia")  # y cuenta como «no entregado» (lado seguro)
        db.cerrar()


# --- El notificador decide por cada correo (spec 012)


def _correo_a(destinatario):
    return Correo("emergencia", "ALFA", "h1", destinatario, "Asunto", "Cuerpo")


def test_el_simulado_no_entrega_a_nadie_salvo_que_las_pruebas_lo_finjan(db, notificador):
    assert notificador.entrega_a_personas(_correo_a("ti@alfa.example")) is False
    assert NotificadorSimulado(db, RelojFijo(HOY), finge_entrega=True).entrega_a_personas(_correo_a("ti@alfa.example")) is True


def test_el_smtp_entrega_lo_dirigido_a_ti_y_no_lo_demas(db, notificador):
    smtp = NotificadorSmtp(
        notificador, contacto_ti="ti@alfa.example", usuario=REMITENTE, clave=CLAVE, buzon=BUZON, abrir=TransporteFalso()
    )

    assert smtp.entrega_a_personas(_correo_a("ti@alfa.example")) is True
    assert smtp.entrega_a_personas(_correo_a("juridico@alfa.example")) is False
