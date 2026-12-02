"""Estado del grafo: solo primitivos, conversores de ida y vuelta y checkpointer SQLite (DP-7)."""

import sqlite3
import warnings
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from langgraph.graph import END, START, StateGraph

from ariadna.dominio.completitud import Estado as EstadoCompletitud
from ariadna.dominio.completitud import ResultadoCompletitud
from ariadna.dominio.riesgo import Activacion, Fuente, SenalEnrutador, TipoRiesgo
from ariadna.grafo.estado import (
    Estado,
    activaciones_a_dicts,
    activaciones_desde_dicts,
    completitud_a_dict,
    completitud_desde_dict,
    senal_a_dict,
    senal_desde_dict,
)
from ariadna.infraestructura.checkpointer import abrir_checkpointer, cerrar_checkpointer
from ayudas import tipos_no_primitivos

ACTIVACIONES = (
    Activacion("ESC-L1", TipoRiesgo.LEGAL, "nos van a demandar", Fuente.LISTA, "juridico@alfa.example"),
    Activacion(None, TipoRiesgo.EMERGENCIA, "[evidencia omitida por privacidad]", Fuente.ENRUTADOR, None),
)
MEXICO = ZoneInfo("America/Mexico_City")


# --- Conversores


def test_las_activaciones_van_a_diccionarios_de_tipos_primitivos():
    dicts = activaciones_a_dicts(ACTIVACIONES)
    assert isinstance(dicts, list)
    assert tipos_no_primitivos(dicts) == []
    assert dicts[0] == {
        "criterio_id": "ESC-L1", "tipo": "legal", "evidencia": "nos van a demandar",
        "fuente": "lista", "contacto_destino": "juridico@alfa.example",
    }


def test_las_activaciones_hacen_ida_y_vuelta_y_vuelven_como_tupla():
    recuperadas = activaciones_desde_dicts(activaciones_a_dicts(ACTIVACIONES))
    assert recuperadas == ACTIVACIONES
    assert isinstance(recuperadas, tuple)
    assert type(recuperadas[0].tipo) is TipoRiesgo and type(recuperadas[0].fuente) is Fuente


def test_sin_activaciones_hay_una_lista_vacia():
    assert activaciones_a_dicts(()) == [] and activaciones_desde_dicts([]) == ()


def test_la_senal_hace_ida_y_vuelta_y_acepta_none():
    senal = SenalEnrutador(tipo="legal", criterio="ESC-L1", evidencia="nos van a demandar hoy")
    assert tipos_no_primitivos(senal_a_dict(senal)) == []
    assert senal_desde_dict(senal_a_dict(senal)) == senal
    assert senal_a_dict(None) is None and senal_desde_dict(None) is None


def test_el_resultado_de_completitud_hace_ida_y_vuelta_con_listas():
    resultado = ResultadoCompletitud(
        EstadoCompletitud.FALTAN_DATOS, None, ("desde_cuando", "impacto"), "desde_cuando",
        "¿Desde cuándo?", 1, {"dispositivo": "laptop", "desde_cuando": None}, None, "Alta",
    )
    como_dict = completitud_a_dict(resultado)
    assert tipos_no_primitivos(como_dict) == []
    assert completitud_desde_dict(como_dict) == resultado
    assert type(completitud_desde_dict(como_dict).estado) is EstadoCompletitud
    assert isinstance(completitud_desde_dict(como_dict).faltantes, tuple)


# --- Fechas: texto ISO con zona


def test_una_fecha_iso_conserva_el_desfase_al_volver():
    original = datetime(2026, 7, 15, 10, 0, tzinfo=MEXICO)
    texto = original.isoformat()
    vuelta = datetime.fromisoformat(texto)
    assert texto.endswith("-06:00") and vuelta == original and vuelta.utcoffset() == original.utcoffset()


# --- Checkpointer real, archivo real, msgpack estricto


def _grafo_minimo(saver):
    def nodo(estado):
        return {
            "evaluacion": activaciones_a_dicts(ACTIVACIONES),
            "senal": senal_a_dict(SenalEnrutador("legal", None, "nos van a demandar hoy")),
            "campos": {"dispositivo": "laptop", "desde_cuando": None},
            "faltantes": ["impacto"],
            "recibido_en": datetime(2026, 12, 2, 10, 0, tzinfo=MEXICO).isoformat(),
            "es_respuesta": False,
            "sla_horas": 4.0,
            "mensajes": ["hola"],
        }

    grafo = StateGraph(Estado)
    grafo.add_node("n", nodo)
    grafo.add_edge(START, "n")
    grafo.add_edge("n", END)
    return grafo.compile(checkpointer=saver)


def test_el_estado_se_guarda_y_se_lee_sin_avisos_en_un_proceso_nuevo(tmp_path):
    ruta = tmp_path / "estado.db"
    cfg = {"configurable": {"thread_id": "h1"}}
    saver = abrir_checkpointer(ruta)
    _grafo_minimo(saver).invoke({"mensajes": ["antes"], "empresa_id": "ALFA"}, cfg)
    cerrar_checkpointer(saver)

    with warnings.catch_warnings():
        warnings.simplefilter("error")  # el aviso de "tipo no registrado" se vuelve fallo
        nuevo = abrir_checkpointer(ruta)
        try:
            valores = _grafo_minimo(nuevo).get_state(cfg).values
        finally:
            cerrar_checkpointer(nuevo)
    assert tipos_no_primitivos(valores) == []
    assert valores["mensajes"] == ["antes", "hola"]
    assert activaciones_desde_dicts(valores["evaluacion"]) == ACTIVACIONES
    assert valores["recibido_en"].endswith("-06:00")


def test_el_checkpointer_usa_un_archivo_real(tmp_path):
    saver = abrir_checkpointer(tmp_path / "estado.db")
    cerrar_checkpointer(saver)
    assert (tmp_path / "estado.db").exists()
    with sqlite3.connect(tmp_path / "estado.db") as conexion:
        tablas = {f[0] for f in conexion.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert "checkpoints" in tablas


def test_un_tipo_no_primitivo_en_el_estado_es_detectado_por_la_ayuda():
    from enum import StrEnum

    class Color(StrEnum):
        ROJO = "rojo"

    assert isinstance(Color.ROJO, str)  # pasaria una comprobacion con isinstance
    assert tipos_no_primitivos({"color": Color.ROJO, "t": ("a",)}) != []
    assert len(tipos_no_primitivos({"color": Color.ROJO, "t": ("a",)})) == 2
