"""mesa.db para la web (spec 006 §5 y §7): migracion, referencia provisional, conversacion y varios hilos a la vez."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from ariadna.infraestructura.mesa_db import MesaDB
from ariadna.infraestructura.reloj import RelojFijo

from ayudas import armar_contexto, enviar, guion_vpn

AHORA = datetime(2026, 12, 2, 10, 0, tzinfo=ZoneInfo("America/Mexico_City"))
VENCE = "2026-12-03T10:00:00-06:00"

# Las dos tablas tal como estaban antes de este cambio.
ESQUEMA_ANTERIOR = """
CREATE TABLE mensajes_recibidos (
    empresa_id TEXT NOT NULL, id_mensaje TEXT NOT NULL,
    id_hilo TEXT NOT NULL, recibido_en TEXT, respuesta TEXT,
    PRIMARY KEY (empresa_id, id_mensaje)
);
CREATE TABLE aprobaciones (
    empresa_id TEXT NOT NULL, id_hilo TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'pendiente',
    solicitada_en TEXT, vence_en TEXT, decidida_en TEXT, aprobador_rol TEXT,
    PRIMARY KEY (empresa_id, id_hilo)
);
INSERT INTO aprobaciones (empresa_id, id_hilo, solicitada_en, vence_en) VALUES ('ALFA', 'viejo', 'a', 'b');
INSERT INTO mensajes_recibidos VALUES ('ALFA', 'm0', 'viejo', 'a', 'hola');
"""


@pytest.fixture
def abrir_db(tmp_path):
    abiertas = []

    def abrir(nombre="mesa.db"):
        db = MesaDB(tmp_path / nombre, reloj=RelojFijo(AHORA))
        abiertas.append(db)
        return db

    yield abrir
    for db in abiertas:
        db.cerrar()


def _aprobacion(db, id_hilo, empresa="ALFA", vence=VENCE):
    db.abrir_aprobacion(empresa, id_hilo, AHORA.isoformat(), vence)
    db.describir_aprobacion(
        empresa, id_hilo, resumen=f"resumen de {id_hilo}", categoria="Red y VPN", prioridad="Media"
    )
    return db.ficha_de_aprobacion(empresa, id_hilo)


def test_una_base_anterior_se_migra_sin_perder_filas_y_abrir_otra_vez_no_falla(tmp_path, abrir_db):
    conexion = sqlite3.connect(tmp_path / "mesa.db")
    conexion.executescript(ESQUEMA_ANTERIOR)
    conexion.close()

    db = abrir_db()
    assert db.leer_aprobacion("ALFA", "viejo")["estado"] == "pendiente"
    assert db.buscar_mensaje("ALFA", "m0")["respuesta"] == "hola"
    assert db.ficha_de_aprobacion("ALFA", "viejo")["id_solicitud"] is None
    assert db.solicitudes_pendientes("ALFA") == []  # sin id no aparece en la web
    db.cerrar()

    otra = abrir_db()
    assert otra.leer_aprobacion("ALFA", "viejo")["estado"] == "pendiente"
    assert _aprobacion(otra, "nuevo")["referencia"] == "PROV-0001"


def test_la_referencia_es_consecutiva_por_empresa_y_repetir_no_la_consume(abrir_db):
    db = abrir_db()
    primera = _aprobacion(db, "h1")
    assert _aprobacion(db, "h1") == primera  # repetir el nodo no cambia nada
    assert primera["referencia"] == "PROV-0001"
    assert _aprobacion(db, "h2")["referencia"] == "PROV-0002"
    assert _aprobacion(db, "h1", empresa="BETA")["referencia"] == "PROV-0001"
    assert (primera["resumen"], primera["categoria"], primera["prioridad"]) == ("resumen de h1", "Red y VPN", "Media")
    assert len(primera["id_solicitud"]) == 36 and primera["id_solicitud"] != "h1"
    assert db.buscar_solicitud("ALFA", primera["id_solicitud"])["id_hilo"] == "h1"
    assert db.buscar_solicitud("BETA", primera["id_solicitud"]) is None  # BR-16


def test_las_pendientes_salen_con_la_que_vence_antes_primero_y_sin_las_cerradas(abrir_db):
    db = abrir_db()
    for hilo, vence in (("tarde", "2026-12-04T10:00:00-06:00"), ("pronto", VENCE), ("cerrada", VENCE)):
        _aprobacion(db, hilo, vence=vence)
    db.abrir_aprobacion("ALFA", "sin_describir", AHORA.isoformat(), VENCE)  # a medio escribir: no se lista
    db.cerrar_aprobacion("ALFA", "cerrada", "rechazada", AHORA.isoformat(), "agente_mesa_ti")
    assert [f["id_hilo"] for f in db.solicitudes_pendientes("ALFA")] == ["pronto", "tarde"]


def test_la_conversacion_guarda_texto_enmascarado_y_resultado_en_orden(abrir_db):
    db = abrir_db()
    db.guardar_mensaje("ALFA", "b", "h1", "t1", "r1", texto_enmascarado="uno [NOMBRE]", resultado="pregunta")
    db.guardar_mensaje("ALFA", "a", "h1", "t2", "r2", texto_enmascarado="dos", resultado="cerrado")
    db.guardar_mensaje("ALFA", "c", "otro", "t3", "r3", texto_enmascarado="tres", resultado="pregunta")
    assert [(f["id_mensaje"], f["texto_enmascarado"], f["resultado"]) for f in db.conversacion("ALFA", "h1")] == [
        ("b", "uno [NOMBRE]", "pregunta"), ("a", "dos", "cerrado"),
    ]


def test_mesa_db_usa_wal(abrir_db):
    db = abrir_db()
    assert db.conexion.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert db.conexion.execute("PRAGMA busy_timeout").fetchone()[0] >= 5000


def test_muchos_hilos_registran_y_abren_aprobaciones_a_la_vez_sin_repetir(abrir_db):
    db = abrir_db()

    def trabajo(n):
        ticket = {
            "empresa_id": "ALFA", "mesa": "TI", "id_hilo": f"h{n}", "id_mensaje": f"m{n}", "resumen": "r",
        }
        folio = db.registrar_ticket(ticket).folio
        return folio, _aprobacion(db, f"h{n}")["referencia"]

    with ThreadPoolExecutor(max_workers=20) as grupo:
        resultados = list(grupo.map(trabajo, range(200)))

    assert len({folio for folio, _ in resultados}) == 200  # NFR-31
    assert sorted(ref for _, ref in resultados) == [f"PROV-{n:04d}" for n in range(1, 201)]


def test_el_nodo_guarda_resumen_categoria_y_prioridad_al_abrir_la_aprobacion(tmp_path):
    banco = armar_contexto(tmp_path, guiones=guion_vpn())
    try:
        enviar(banco, "No conecta la VPN desde casa")
        ficha = banco.db.ficha_de_aprobacion("ALFA", "h1")
        assert ficha["resumen"] == "[Red y VPN] No conecta a la VPN — desde casa"
        assert (ficha["categoria"], ficha["prioridad"], ficha["referencia"]) == ("Red y VPN", "Media", "PROV-0001")
    finally:
        banco.cerrar()
