"""mesa.db: lista, detalle y cierre de tickets (spec 008: C2, C3, C5, C10)."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from ariadna.infraestructura.esquema import COLUMNAS_NUEVAS, DDL
from ariadna.infraestructura.mesa_db import MesaDB
from ariadna.infraestructura.reloj import RelojFijo

HOY = datetime(2026, 12, 2, 10, 0, tzinfo=ZoneInfo("America/Mexico_City"))
COLUMNAS_DE_CIERRE = {"cerrado_en", "cerrado_por_cuenta_id", "solucion"}
CIERRE = {"cerrado_en": "2026-12-02T12:00:00-06:00", "cuenta_id": "cuenta-ti", "solucion": "Se reinició el servicio"}


@pytest.fixture
def reloj():
    return RelojFijo(HOY)


@pytest.fixture
def db(tmp_path, reloj):
    base = MesaDB(tmp_path / "mesa.db", reloj=reloj)
    yield base
    base.cerrar()


def ticket(n=1, empresa_id="ALFA", **extra):
    return {
        "empresa_id": empresa_id, "mesa": "TI", "id_hilo": f"h{n}", "id_mensaje": f"m{n}", "tipo": "incidente",
        "resumen": f"resumen {n}", "descripcion": "d", "categoria": "Red y VPN", "prioridad": "Alta",
        "fecha_limite_sla": "2026-12-03T10:00:00-06:00", "estado": "registrado", "canal": "chat",
        "modo_registro": "aprobado", "politica_aplicada": "politica_autonomia_v1", "aprobador": "agente_mesa_ti",
        **extra,
    }


def fila_cruda(db, folio):
    return db.conexion.execute(
        "SELECT estado, cerrado_en, cerrado_por_cuenta_id, solucion FROM tickets WHERE folio = ?", (folio,)
    ).fetchone()


def test_un_ticket_recien_registrado_esta_abierto(db):
    folio = db.registrar_ticket(ticket()).folio
    assert fila_cruda(db, folio) == ("registrado", None, None, None)
    assert db.leer_ticket("ALFA", folio)["cerrado_en"] is None


def test_cerrar_guarda_estado_fecha_cuenta_y_solucion(db):
    folio = db.registrar_ticket(ticket()).folio
    assert db.cerrar_ticket("ALFA", folio, **CIERRE) is True
    assert fila_cruda(db, folio) == ("cerrado", CIERRE["cerrado_en"], "cuenta-ti", CIERRE["solucion"])


def test_el_segundo_cierre_no_cambia_nada(db):
    folio = db.registrar_ticket(ticket()).folio
    db.cerrar_ticket("ALFA", folio, **CIERRE)
    otro = {"cerrado_en": "2026-12-04T09:00:00-06:00", "cuenta_id": "otra", "solucion": "otra cosa"}
    assert db.cerrar_ticket("ALFA", folio, **otro) is False
    assert fila_cruda(db, folio) == ("cerrado", CIERRE["cerrado_en"], "cuenta-ti", CIERRE["solucion"])


def test_veinte_cierres_a_la_vez_dejan_uno_solo(db):
    folio = db.registrar_ticket(ticket()).folio

    def cerrar(n):
        return n, db.cerrar_ticket("ALFA", folio, cerrado_en=CIERRE["cerrado_en"], cuenta_id=f"c{n}", solucion=f"s{n}")

    with ThreadPoolExecutor(max_workers=20) as grupo:
        resultados = list(grupo.map(cerrar, range(20)))

    ganadores = [n for n, cerro in resultados if cerro]
    assert len(ganadores) == 1
    assert fila_cruda(db, folio)[2:] == (f"c{ganadores[0]}", f"s{ganadores[0]}")


def test_otra_empresa_no_ve_ni_cierra_el_ticket(db):
    folio = db.registrar_ticket(ticket()).folio
    assert db.leer_ticket("BETA", folio) is None
    assert db.listar_tickets("BETA", 50) == []
    assert db.cerrar_ticket("BETA", folio, **CIERRE) is False
    assert fila_cruda(db, folio) == ("registrado", None, None, None)


def test_cerrar_un_folio_que_no_existe_no_crea_nada(db):
    assert db.cerrar_ticket("ALFA", "ALFA-TI-2026-000099", **CIERRE) is False
    assert db.conexion.execute("SELECT COUNT(*) FROM tickets").fetchone() == (0,)


def test_la_lista_trae_el_mas_reciente_primero_y_respeta_el_limite(db, reloj):
    folios = []
    for n in range(1, 4):
        folios.append(db.registrar_ticket(ticket(n)).folio)
        reloj.avanzar(timedelta(minutes=1))
    assert [t["folio"] for t in db.listar_tickets("ALFA", 50)] == folios[::-1]
    assert [t["folio"] for t in db.listar_tickets("ALFA", 2)] == folios[:0:-1]


def test_ni_la_lista_ni_el_detalle_leen_el_contacto_ni_quien_cerro(db):
    db.guardar_contacto("ALFA", "h1", "persona@alfa.example")
    folio = db.registrar_ticket(ticket()).folio
    db.cerrar_ticket("ALFA", folio, **CIERRE)
    [en_lista] = db.listar_tickets("ALFA", 50)
    detalle = db.leer_ticket("ALFA", folio)
    for vista in (en_lista, detalle):
        assert not {"contacto_solicitante", "cerrado_por_cuenta_id", "aprobador"} & set(vista)
        assert "persona@alfa.example" not in str(vista) and "cuenta-ti" not in str(vista)


def test_una_base_anterior_se_migra_sin_perder_tickets_y_se_puede_reabrir(tmp_path, reloj):
    ruta = tmp_path / "mesa.db"
    vieja = sqlite3.connect(ruta)
    vieja.executescript(DDL)
    for tabla, columnas in COLUMNAS_NUEVAS.items():  # como quedo con la spec 007: sin las columnas del cierre
        for columna in columnas:
            if columna not in COLUMNAS_DE_CIERRE:
                vieja.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} TEXT")
    vieja.execute(
        "INSERT INTO tickets (folio, empresa_id, mesa, id_hilo, id_mensaje, estado, resumen, registrado_en) "
        "VALUES ('ALFA-TI-2026-000001', 'ALFA', 'TI', 'h1', 'm1', 'registrado', 'viejo', '2026-12-01T10:00:00-06:00')"
    )
    vieja.commit()
    vieja.close()

    for _ in range(2):  # abrir dos veces: la migracion se puede repetir
        db = MesaDB(ruta, reloj=reloj)
        columnas = {fila[1] for fila in db.conexion.execute("PRAGMA table_info(tickets)")}
        assert COLUMNAS_DE_CIERRE <= columnas
        assert db.leer_ticket("ALFA", "ALFA-TI-2026-000001")["resumen"] == "viejo"
        db.cerrar()

    db = MesaDB(ruta, reloj=reloj)
    assert db.cerrar_ticket("ALFA", "ALFA-TI-2026-000001", **CIERRE) is True  # un ticket viejo se puede cerrar
    db.cerrar()


def test_los_abiertos_salen_antes_que_los_cerrados_y_el_limite_no_esconde_un_abierto_antiguo(db, reloj):
    folios = []
    for n in range(1, 5):
        folios.append(db.registrar_ticket(ticket(n)).folio)
        reloj.avanzar(timedelta(minutes=1))
    antiguo, cerrado_1, abierto, cerrado_2 = folios
    for folio in (cerrado_1, cerrado_2):
        db.cerrar_ticket("ALFA", folio, **CIERRE)
    assert [t["folio"] for t in db.listar_tickets("ALFA", 50)] == [abierto, antiguo, cerrado_2, cerrado_1]
    assert [t["folio"] for t in db.listar_tickets("ALFA", 2)] == [abierto, antiguo]
