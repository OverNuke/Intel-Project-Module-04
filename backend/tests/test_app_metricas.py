"""SDD 016: que filas entran en las cifras de una empresa (criterios 9 y 11)."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from ariadna.aplicacion import metricas
from ariadna.aplicacion.contexto import Contexto
from ariadna.dominio.riesgo import Activacion, Fuente, TipoRiesgo
from ariadna.infraestructura.mesa_db import MesaDB
from ariadna.infraestructura.reloj import RelojFijo
from ariadna.infraestructura.semillas import cargar_configuracion

HOY = datetime(2026, 12, 2, 10, 0, tzinfo=ZoneInfo("America/Mexico_City"))


@pytest.fixture
def db(tmp_path):
    base = MesaDB(tmp_path / "mesa.db", reloj=RelojFijo(HOY))
    yield base
    base.cerrar()


def medir(db, hilo, *, empresa="ALFA", motivo=None, canal="chat"):
    db.medir({
        "empresa_id": empresa, "id_hilo": hilo, "canal": canal, "motivo_rechazo_o_transferencia": motivo,
        "recibido_en": HOY.isoformat(),
    })


def envio_de_formulario(db, hilo, origen, *, empresa="ALFA"):
    db.guardar_mensaje(empresa, f"m-{hilo}", hilo, HOY.isoformat(), None, hilo_origen=origen)


def resumen(db, empresa="ALFA"):
    ctx = Contexto(grafo=None, registro=db, config=cargar_configuracion(empresa), reloj=RelojFijo(HOY))
    return metricas.resumen(ctx)


def motivos(datos):
    return {m["motivo"]: m["casos"] for m in datos["motivos"]}


def test_solo_cuentan_las_filas_de_la_empresa(db):
    medir(db, "h1", motivo="emergencia")
    medir(db, "h2", empresa="BETA", motivo="escalamiento")
    db.guardar_activaciones("BETA", "h2", [Activacion(None, TipoRiesgo.LEGAL, "demanda", Fuente.LISTA, None)])
    datos = resumen(db)
    assert datos["terminadas"] == 1 and motivos(datos) == {"emergencia": 1}
    assert [f["casos"] for f in datos["escalamientos"]] == [0, 0]


def test_una_falla_con_formulario_ya_medido_cuenta_una_sola_vez(db):
    medir(db, "fallida", motivo="falla_modelo")
    medir(db, "formulario", motivo="emergencia", canal="formulario")
    envio_de_formulario(db, "formulario", "fallida")
    assert motivos(resumen(db)) == {"emergencia": 1}


@pytest.mark.parametrize("motivo_del_formulario", [None, "bloqueado"])
def test_la_falla_sigue_contando_si_el_formulario_aun_no_es_una_solicitud(db, motivo_del_formulario):
    medir(db, "fallida", motivo="falla_modelo")
    envio_de_formulario(db, "formulario", "fallida")
    if motivo_del_formulario:  # sin motivo: el formulario sigue esperando aprobacion y no tiene fila
        medir(db, "formulario", motivo=motivo_del_formulario, canal="formulario")
    assert motivos(resumen(db)) == {"falla_modelo": 1}


def test_el_formulario_de_otra_empresa_no_descarta_la_falla_propia(db):
    medir(db, "fallida", motivo="falla_modelo")
    medir(db, "formulario", empresa="BETA", motivo="emergencia", canal="formulario")
    envio_de_formulario(db, "formulario", "fallida", empresa="BETA")
    assert motivos(resumen(db)) == {"falla_modelo": 1}


def test_los_escalamientos_cuentan_conversaciones_por_fuente(db):
    por_lista = Activacion("ESC-L1", TipoRiesgo.LEGAL, "demanda", Fuente.LISTA, None)
    por_modelo = Activacion(None, TipoRiesgo.LEGAL, "demanda", Fuente.ENRUTADOR, None)
    por_otra_regla = Activacion("ESC-L2", TipoRiesgo.LEGAL, "abogado", Fuente.LISTA, None)
    db.guardar_activaciones("ALFA", "h1", [por_lista, por_otra_regla, por_modelo])
    db.guardar_activaciones("ALFA", "h2", [por_lista])
    assert resumen(db)["escalamientos"] == [
        {"fuente": "lista", "casos": 2}, {"fuente": "enrutador", "casos": 1},
    ]
