"""MesaDB.aprobaciones_pendientes: de aqui sale `expirar_pendientes` (FR-25)."""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from ariadna.infraestructura.mesa_db import MesaDB
from ariadna.infraestructura.reloj import RelojFijo

HOY = datetime(2026, 12, 2, 10, 0, tzinfo=ZoneInfo("America/Mexico_City"))


@pytest.fixture
def db(tmp_path):
    base = MesaDB(tmp_path / "mesa.db", reloj=RelojFijo(HOY))
    yield base
    base.cerrar()


def test_devuelve_solo_las_pendientes_de_la_empresa(db):
    vence = (HOY + timedelta(hours=24)).isoformat()
    db.abrir_aprobacion("ALFA", "h1", HOY.isoformat(), vence)
    db.abrir_aprobacion("ALFA", "h2", HOY.isoformat(), vence)
    db.abrir_aprobacion("BETA", "h9", HOY.isoformat(), vence)
    db.cerrar_aprobacion("ALFA", "h2", "rechazada", HOY.isoformat(), "agente_mesa_ti")
    assert db.aprobaciones_pendientes("ALFA") == [{"id_hilo": "h1", "vence_en": vence}]
    assert db.aprobaciones_pendientes("BETA") == [{"id_hilo": "h9", "vence_en": vence}]
    assert db.aprobaciones_pendientes("GAMMA") == []
