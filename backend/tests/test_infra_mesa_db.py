"""mesa.db: folios sin huecos, ticket unico por mensaje y tablas de apoyo (P-3, BR-6, BR-7, H-1)."""

import sqlite3
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from ariadna.dominio.riesgo import Activacion, Fuente, TipoRiesgo
from ariadna.grafo.puertos import Correo, ResultadoRegistro
from ariadna.infraestructura.mesa_db import MesaDB
from ariadna.infraestructura.reloj import RelojFijo

MEXICO = ZoneInfo("America/Mexico_City")
HOY = datetime(2026, 12, 2, 10, 0, tzinfo=MEXICO)


@pytest.fixture
def reloj():
    return RelojFijo(HOY)


@pytest.fixture
def db(tmp_path, reloj):
    base = MesaDB(tmp_path / "mesa.db", reloj=reloj)
    yield base
    base.cerrar()


def ticket(id_mensaje="m1", id_hilo="h1", empresa_id="ALFA", mesa="TI", **extra):
    return {
        "empresa_id": empresa_id, "mesa": mesa, "id_hilo": id_hilo, "id_mensaje": id_mensaje,
        "tipo": "incidente", "resumen": "r", "descripcion": "d", "prioridad": "Alta",
        "estado": "registrado", "canal": "chat", "modo_registro": "aprobado",
        "politica_aplicada": "politica_autonomia_v1", "aprobador": "agente_mesa_ti",
        **extra,
    }


def consulta(db, sql, *parametros):
    return db.conexion.execute(sql, parametros).fetchall()


# --- Folios


def test_los_folios_son_consecutivos_y_tienen_el_formato(db):
    assert db.registrar_ticket(ticket("m1")) == ResultadoRegistro("ALFA-TI-2026-000001", True)
    assert db.registrar_ticket(ticket("m2", "h2")).folio == "ALFA-TI-2026-000002"


def test_el_consecutivo_es_propio_por_empresa_mesa_y_anio(db, reloj):
    db.registrar_ticket(ticket("m1"))
    assert db.registrar_ticket(ticket("m2", "h2", empresa_id="BETA")).folio == "BETA-TI-2026-000001"
    assert db.registrar_ticket(ticket("m3", "h3", mesa="ACC")).folio == "ALFA-ACC-2026-000001"
    reloj.avanzar(timedelta(days=31))  # 2027
    assert db.registrar_ticket(ticket("m4", "h4")).folio == "ALFA-TI-2027-000001"
    assert db.ultimo_consecutivo("ALFA", "TI", 2026) == 1


def test_el_anio_es_el_de_la_zona_de_la_empresa(tmp_path):
    # 31-dic 23:30 en Mexico ya es 1-ene en UTC: el folio lleva el anio de Mexico.
    reloj = RelojFijo(datetime(2026, 12, 31, 23, 30, tzinfo=MEXICO))
    base = MesaDB(tmp_path / "m.db", reloj=reloj)
    assert base.registrar_ticket(ticket()).folio == "ALFA-TI-2026-000001"
    base.cerrar()


# --- BR-7: el mismo mensaje no crea otro ticket


def test_el_mismo_id_mensaje_devuelve_el_mismo_folio_sin_avanzar(db):
    primero = db.registrar_ticket(ticket("m1"))
    repetido = db.registrar_ticket(ticket("m1", id_hilo="otro-hilo"))
    assert repetido == ResultadoRegistro(primero.folio, False)
    assert db.ultimo_consecutivo("ALFA", "TI", 2026) == 1
    assert consulta(db, "SELECT COUNT(*) FROM tickets")[0][0] == 1
    assert db.registrar_ticket(ticket("m2", "h2")).folio == "ALFA-TI-2026-000002"


def test_el_mismo_id_mensaje_en_otra_empresa_si_es_otro_ticket(db):
    db.registrar_ticket(ticket("m1"))
    assert db.registrar_ticket(ticket("m1", empresa_id="BETA")).creado is True


# --- H-1: el folio no se consume si el INSERT falla


def test_si_el_insert_falla_el_folio_no_se_consume(db, tmp_path):
    ajena = sqlite3.connect(tmp_path / "mesa.db")
    ajena.execute(
        "INSERT INTO tickets (folio, empresa_id, mesa, id_hilo, id_mensaje) "
        "VALUES ('ALFA-TI-2026-000001', 'ALFA', 'TI', 'x', 'otro-mensaje')"
    )
    ajena.commit()
    ajena.close()
    with pytest.raises(sqlite3.IntegrityError):
        db.registrar_ticket(ticket("m1"))
    assert db.ultimo_consecutivo("ALFA", "TI", 2026) == 0
    assert db.conexion.in_transaction is False  # hubo ROLLBACK, no quedo nada abierto


def test_la_escritura_del_ticket_va_en_begin_immediate_commit(db):
    sentencias = []
    db.conexion.set_trace_callback(sentencias.append)
    db.registrar_ticket(ticket("m1"))
    db.conexion.set_trace_callback(None)
    primeras = [s.strip().upper() for s in sentencias]
    assert primeras[0] == "BEGIN IMMEDIATE"
    assert primeras[-1] == "COMMIT"
    assert any(s.startswith("UPDATE FOLIOS") for s in primeras)
    assert any(s.startswith("INSERT INTO TICKETS") for s in primeras)


# --- Contacto (FR-19, D-52)


def test_el_contacto_sale_de_su_tabla_no_de_los_parametros(db):
    db.guardar_contacto("ALFA", "h1", "persona@alfa.example")
    db.registrar_ticket(ticket("m1", contacto_solicitante="falso@otro.example"))
    (fila,) = consulta(db, "SELECT contacto_solicitante, aprobador FROM tickets")
    assert fila == ("persona@alfa.example", "agente_mesa_ti")


def test_leer_contacto_y_contacto_ausente(db):
    assert db.leer_contacto("ALFA", "h1") == ""
    db.guardar_contacto("ALFA", "h1", "persona@alfa.example")
    assert db.leer_contacto("ALFA", "h1") == "persona@alfa.example"
    assert db.leer_contacto("BETA", "h1") == ""


# --- Mensajes recibidos (DP-10)


def test_mensajes_recibidos_guarda_y_devuelve_la_respuesta_dada(db):
    assert db.buscar_mensaje("ALFA", "m1") is None
    db.guardar_mensaje("ALFA", "m1", "h1", HOY.isoformat(), respuesta="Listo, registré tu solicitud.")
    encontrado = db.buscar_mensaje("ALFA", "m1")
    assert encontrado == {
        "id_hilo": "h1", "recibido_en": HOY.isoformat(), "respuesta": "Listo, registré tu solicitud."
    }
    assert db.buscar_mensaje("BETA", "m1") is None


def test_guardar_mensaje_dos_veces_actualiza_la_respuesta(db):
    db.guardar_mensaje("ALFA", "m1", "h1", HOY.isoformat(), respuesta=None)
    db.guardar_mensaje("ALFA", "m1", "h1", HOY.isoformat(), respuesta="Respuesta final")
    assert db.buscar_mensaje("ALFA", "m1")["respuesta"] == "Respuesta final"
    assert consulta(db, "SELECT COUNT(*) FROM mensajes_recibidos")[0][0] == 1


# --- Aprobaciones (BR-11, FR-25)


def test_la_aprobacion_guarda_el_plazo_de_24_horas(db):
    vence = (HOY + timedelta(hours=24)).isoformat()
    db.abrir_aprobacion("ALFA", "h1", HOY.isoformat(), vence)
    db.abrir_aprobacion("ALFA", "h1", HOY.isoformat(), vence)  # repetir al reanudar es inocuo
    fila = db.leer_aprobacion("ALFA", "h1")
    assert fila["estado"] == "pendiente" and fila["vence_en"] == vence
    plazo = datetime.fromisoformat(fila["vence_en"]) - datetime.fromisoformat(fila["solicitada_en"])
    assert plazo == timedelta(hours=24)


def test_cerrar_la_aprobacion_guarda_fecha_y_rol_y_no_se_reescribe(db):
    db.abrir_aprobacion("ALFA", "h1", HOY.isoformat(), (HOY + timedelta(hours=24)).isoformat())
    db.cerrar_aprobacion("ALFA", "h1", "rechazada", HOY.isoformat(), "agente_mesa_ti")
    db.cerrar_aprobacion("ALFA", "h1", "aprobada", "2030-01-01T00:00:00-06:00", "otro_rol")
    fila = db.leer_aprobacion("ALFA", "h1")
    assert (fila["estado"], fila["decidida_en"], fila["aprobador_rol"]) == (
        "rechazada", HOY.isoformat(), "agente_mesa_ti",
    )


def test_una_aprobacion_inexistente_devuelve_none(db):
    assert db.leer_aprobacion("ALFA", "nada") is None


# --- Avisos (P-8)


def test_los_avisos_se_marcan_una_vez_por_hilo_y_tipo(db):
    assert db.aviso_enviado("ALFA", "h1", "emergencia") is False
    db.marcar_aviso("ALFA", "h1", "emergencia")
    db.marcar_aviso("ALFA", "h1", "emergencia")
    assert db.aviso_enviado("ALFA", "h1", "emergencia") is True
    assert db.aviso_enviado("ALFA", "h1", "legal") is False
    assert db.aviso_enviado("ALFA", "h2", "emergencia") is False
    assert consulta(db, "SELECT COUNT(*) FROM avisos_enviados")[0][0] == 1


# --- Tablas de apoyo


def test_activaciones_se_guardan_sin_duplicar(db):
    a = Activacion("ESC-L1", TipoRiesgo.LEGAL, "nos van a demandar", Fuente.LISTA, "juridico@alfa.example")
    senal = Activacion(None, TipoRiesgo.LEGAL, "nos van a demandar", Fuente.ENRUTADOR, None)
    db.guardar_activaciones("ALFA", "h1", [a, senal])
    db.guardar_activaciones("ALFA", "h1", [a, senal])
    filas = consulta(db, "SELECT criterio_id, tipo, evidencia, fuente FROM activaciones ORDER BY fuente")
    assert filas == [
        ("", "legal", "nos van a demandar", "enrutador"),
        ("ESC-L1", "legal", "nos van a demandar", "lista"),
    ]


def test_medicion_reemplaza_la_fila_del_hilo(db):
    base = {"empresa_id": "ALFA", "id_hilo": "h1", "id_mensaje": "m1", "ruta": "incidente"}
    db.medir({**base, "preguntas_seguimiento": 1})
    db.medir({**base, "preguntas_seguimiento": 2, "decision_aprobacion": "aprobado"})
    filas = consulta(db, "SELECT preguntas_seguimiento, decision_aprobacion FROM medicion")
    assert filas == [(2, "aprobado")]


def test_medicion_rechaza_columnas_desconocidas(db):
    with pytest.raises(ValueError, match="inventada"):
        db.medir({"empresa_id": "ALFA", "id_hilo": "h1", "inventada": 1})


def test_auditoria_guarda_veredicto_y_motivo(db):
    db.auditar("ALFA", "h1", "denegar", "bandera_bloqueado", HOY.isoformat())
    assert consulta(db, "SELECT veredicto, motivo, id_hilo, hora FROM auditoria") == [
        ("denegar", "bandera_bloqueado", "h1", HOY.isoformat())
    ]


def test_correos_simulados_se_guardan_y_se_leen(db):
    correo = Correo("emergencia", "ALFA", "h1", "ti@alfa.example", "Asunto", "Cuerpo")
    db.guardar_correo_simulado(correo, HOY.isoformat())
    (leido,) = db.correos_simulados()
    assert leido == {
        "tipo": "emergencia", "empresa_id": "ALFA", "id_hilo": "h1",
        "destinatario": "ti@alfa.example", "asunto": "Asunto", "cuerpo": "Cuerpo",
        "enviado_en": HOY.isoformat(),
    }


# --- Persistencia y esquema


def test_los_datos_sobreviven_a_cerrar_y_reabrir(tmp_path, reloj):
    primera = MesaDB(tmp_path / "mesa.db", reloj=reloj)
    primera.registrar_ticket(ticket("m1"))
    primera.cerrar()
    segunda = MesaDB(tmp_path / "mesa.db", reloj=reloj)
    assert segunda.registrar_ticket(ticket("m1")).creado is False
    assert segunda.registrar_ticket(ticket("m2", "h2")).folio == "ALFA-TI-2026-000002"
    segunda.cerrar()


def test_existen_las_diez_tablas(db):
    tablas = {f[0] for f in consulta(db, "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {
        "mensajes_recibidos", "contactos", "folios", "tickets", "aprobaciones",
        "avisos_enviados", "correos_simulados", "activaciones", "medicion", "auditoria",
    } <= tablas


def test_la_llave_unica_de_tickets_es_la_red_de_seguridad(db):
    db.registrar_ticket(ticket("m1"))
    with pytest.raises(sqlite3.IntegrityError):
        db.conexion.execute(
            "INSERT INTO tickets (folio, empresa_id, mesa, id_hilo, id_mensaje) "
            "VALUES ('ALFA-TI-2026-999999', 'ALFA', 'TI', 'z', 'm1')"
        )
