"""Forma del grafo (criterio 23): sus nodos y aristas son los del diagrama de el diseno del agente (fuera del repo).

Las cuatro aristas marcadas como "falla del modelo" no estan en el diagrama: son la consecuencia
de FR-27 y BR-14(c) (principal, respaldo, y si ambos fallan, transferir). Si el diseno cambia,
cambia esta lista, no el codigo en silencio.
"""

import pytest
from ayudas import armar_contexto

NODOS = {
    "evaluar_riesgo", "transferir", "responder_bloqueo", "pedir_problema", "enrutar", "validar",
    "verificar_senal", "responder_limite", "clasificar", "completitud", "preguntar", "prioridad_sla",
    "regla_modo", "redactar", "verificar_formato", "avisar_aprobador", "esperar_aprobacion",
    "registrar", "responder_sin_registro", "responder_folio", "medir",
    "armar_borrador_manual",  # formulario manual de respaldo (SDD 015)
}

ARISTAS_DEL_DIAGRAMA = {
    ("__start__", "evaluar_riesgo"),
    ("evaluar_riesgo", "transferir"), ("evaluar_riesgo", "responder_bloqueo"),
    ("evaluar_riesgo", "pedir_problema"), ("evaluar_riesgo", "enrutar"), ("evaluar_riesgo", "validar"),
    ("enrutar", "verificar_senal"),
    ("verificar_senal", "transferir"), ("verificar_senal", "responder_limite"), ("verificar_senal", "validar"),
    ("validar", "clasificar"), ("clasificar", "completitud"),
    ("completitud", "transferir"), ("completitud", "preguntar"), ("completitud", "prioridad_sla"),
    ("preguntar", "evaluar_riesgo"),
    ("prioridad_sla", "regla_modo"),
    ("regla_modo", "transferir"), ("regla_modo", "redactar"),
    ("redactar", "verificar_formato"),
    ("verificar_formato", "redactar"), ("verificar_formato", "transferir"),
    ("verificar_formato", "avisar_aprobador"),
    ("avisar_aprobador", "esperar_aprobacion"),
    ("esperar_aprobacion", "registrar"), ("esperar_aprobacion", "responder_sin_registro"),
    ("registrar", "responder_folio"),
    ("responder_bloqueo", "medir"), ("pedir_problema", "medir"), ("transferir", "medir"),
    ("responder_limite", "medir"), ("responder_sin_registro", "medir"), ("responder_folio", "medir"),
    ("medir", "__end__"),
}

# SDD 015, plan aprobado por Keff: el formulario manual es otra entrada al mismo grafo, sin modelo.
ARISTAS_DEL_FORMULARIO = {
    ("evaluar_riesgo", "armar_borrador_manual"), ("armar_borrador_manual", "verificar_formato"),
    ("esperar_aprobacion", "transferir"),  # critica: sin folio (D-05)
}

ARISTAS_POR_FALLA_DEL_MODELO = {
    ("enrutar", "transferir"), ("validar", "transferir"), ("clasificar", "transferir"),
    ("redactar", "transferir"),
}


@pytest.fixture
def forma(tmp_path):
    banco = armar_contexto(tmp_path)
    grafo = banco.ctx.grafo.get_graph()
    yield {n for n in grafo.nodes}, {(e.source, e.target) for e in grafo.edges}
    banco.cerrar()


def test_los_nodos_son_los_del_diagrama(forma):
    nodos, _ = forma
    assert nodos - {"__start__", "__end__"} == NODOS


def test_las_aristas_son_las_del_diagrama_mas_las_de_falla_del_modelo(forma):
    _, aristas = forma
    assert aristas == ARISTAS_DEL_DIAGRAMA | ARISTAS_POR_FALLA_DEL_MODELO | ARISTAS_DEL_FORMULARIO


def test_todo_nodo_terminal_pasa_por_medir(forma):
    _, aristas = forma
    terminales = {"responder_bloqueo", "pedir_problema", "transferir", "responder_limite",
                  "responder_sin_registro", "responder_folio"}
    assert {(t, "medir") for t in terminales} <= aristas
    assert {o for o, d in aristas if d == "__end__"} == {"medir"}  # nada termina sin medir


def test_ningun_modelo_llega_a_registrar_ni_a_avisar(forma):
    # BR-3, BR-5, BR-11: solo `esperar_aprobacion` lleva a `registrar`, y solo `verificar_formato` a avisar.
    _, aristas = forma
    assert {o for o, d in aristas if d == "registrar"} == {"esperar_aprobacion"}
    assert {o for o, d in aristas if d == "avisar_aprobador"} == {"verificar_formato"}
    assert {o for o, d in aristas if d == "esperar_aprobacion"} == {"avisar_aprobador"}
