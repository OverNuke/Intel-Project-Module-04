"""Reintentos, respaldo y falla del modelo (FR-27, FR-13, P-19). Ninguna prueba espera de verdad."""

import ast
from pathlib import Path
from typing import TypedDict

import pytest
from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from ariadna.agentes.contratos import ErrorDeModelo, FallaDeModelo
from ariadna.agentes.simulados import AgenteSimulado
from ariadna.grafo import reintentos
from ariadna.grafo.reintentos import llamar_con_respaldo

ESPERAS = (10, 30, 60)
BIEN = {"ruta": "incidente"}


def mal(n):
    return [ErrorDeModelo(f"503 simulado {i}") for i in range(n)]


class Dormir:
    def __init__(self):
        self.esperas = []

    def __call__(self, segundos):
        self.esperas.append(segundos)


def test_el_principal_falla_4_veces_y_el_respaldo_responde():
    principal = AgenteSimulado("principal", mal(4))
    respaldo = AgenteSimulado("respaldo", [BIEN])
    dormir = Dormir()
    salida = llamar_con_respaldo(principal, respaldo, "x", esperas=ESPERAS, dormir=dormir)
    assert salida == BIEN
    assert (principal.llamadas, respaldo.llamadas) == (4, 1)
    assert dormir.esperas == [10, 30, 60]


def test_el_principal_funciona_a_la_tercera_sin_usar_el_respaldo():
    principal = AgenteSimulado("principal", [*mal(2), BIEN])
    respaldo = AgenteSimulado("respaldo", [])
    dormir = Dormir()
    assert llamar_con_respaldo(principal, respaldo, "x", esperas=ESPERAS, dormir=dormir) == BIEN
    assert (principal.llamadas, respaldo.llamadas) == (3, 0)
    assert dormir.esperas == [10, 30]


def test_si_funciona_a_la_primera_no_espera():
    principal = AgenteSimulado("principal", [BIEN])
    dormir = Dormir()
    llamar_con_respaldo(principal, AgenteSimulado("r", []), "x", esperas=ESPERAS, dormir=dormir)
    assert principal.llamadas == 1 and dormir.esperas == []


def test_si_todo_falla_lanza_falla_de_modelo_con_la_causa():
    principal = AgenteSimulado("principal", mal(4))
    respaldo = AgenteSimulado("respaldo", [ErrorDeModelo("respaldo caido")])
    dormir = Dormir()
    with pytest.raises(FallaDeModelo) as info:
        llamar_con_respaldo(principal, respaldo, "x", esperas=ESPERAS, dormir=dormir)
    assert (principal.llamadas, respaldo.llamadas) == (4, 1)
    assert dormir.esperas == [10, 30, 60]
    assert "respaldo caido" in str(info.value.__cause__)


def test_el_respaldo_no_espera_antes_de_su_unico_intento():
    dormir = Dormir()
    llamar_con_respaldo(
        AgenteSimulado("p", mal(4)), AgenteSimulado("r", [BIEN]), "x", esperas=ESPERAS, dormir=dormir
    )
    assert len(dormir.esperas) == 3  # las del principal; ninguna antes del respaldo


def test_el_numero_de_reintentos_sale_de_las_esperas():
    principal = AgenteSimulado("principal", mal(2))
    with pytest.raises(FallaDeModelo):
        llamar_con_respaldo(
            principal, AgenteSimulado("r", mal(1)), "x", esperas=(5,), dormir=Dormir()
        )
    assert principal.llamadas == 2


# --- validar: una salida fuera del catalogo es un intento fallido (FR-13, DP-16)


def validar_ruta(salida):
    if salida.get("ruta") != "incidente":
        raise ErrorDeModelo(f"ruta fuera del catalogo: {salida.get('ruta')!r}")
    return salida["ruta"]


def test_una_salida_invalida_cuenta_como_intento_fallido_y_validar_devuelve_el_valor():
    principal = AgenteSimulado("principal", [{"ruta": "inventada"}, {"ruta": "otra"}, BIEN])
    dormir = Dormir()
    resultado = llamar_con_respaldo(
        principal, AgenteSimulado("r", []), "x", esperas=ESPERAS, dormir=dormir, validar=validar_ruta
    )
    assert resultado == "incidente"
    assert principal.llamadas == 3 and dormir.esperas == [10, 30]


def test_validar_tambien_se_aplica_a_la_salida_del_respaldo():
    principal = AgenteSimulado("principal", mal(4))
    respaldo = AgenteSimulado("respaldo", [{"ruta": "inventada"}])
    with pytest.raises(FallaDeModelo):
        llamar_con_respaldo(
            principal, respaldo, "x", esperas=ESPERAS, dormir=Dormir(), validar=validar_ruta
        )


# --- Lo que NO se reintenta


def test_una_excepcion_que_no_es_de_modelo_sale_sin_reintentar():
    principal = AgenteSimulado("principal", [TypeError("error de programacion"), BIEN])
    respaldo = AgenteSimulado("respaldo", [BIEN])
    dormir = Dormir()
    with pytest.raises(TypeError, match="programacion"):
        llamar_con_respaldo(principal, respaldo, "x", esperas=ESPERAS, dormir=dormir)
    assert (principal.llamadas, respaldo.llamadas) == (1, 0) and dormir.esperas == []


def test_no_depende_de_httpx():
    fuente = Path(reintentos.__file__).read_text(encoding="utf-8")
    importados = set()
    for nodo in ast.walk(ast.parse(fuente)):
        if isinstance(nodo, ast.Import):
            importados |= {a.name.split(".")[0] for a in nodo.names}
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            importados.add(nodo.module.split(".")[0])
    assert "httpx" not in importados


def test_con_esperas_en_cero_el_dormir_real_no_tarda():
    principal = AgenteSimulado("principal", [*mal(1), BIEN])
    assert llamar_con_respaldo(principal, AgenteSimulado("r", []), "x", esperas=(0, 0, 0)) == BIEN


# --- RetryPolicy: lo que la seccion 7 del plan dejaba "por comprobar"


class _Estado(TypedDict):
    valor: int


def _grafo_con_retry(nodo, politica):
    grafo = StateGraph(_Estado)
    grafo.add_node("n", nodo, retry_policy=politica)
    grafo.add_edge(START, "n")
    grafo.add_edge("n", END)
    return grafo.compile()


def test_retry_policy_con_retry_on_exception_agota_los_intentos_y_la_excepcion_sale_de_invoke():
    intentos = []

    def nodo(estado):
        intentos.append(1)
        raise RuntimeError("503 simulado")

    politica = RetryPolicy(
        max_attempts=3, initial_interval=0.0, backoff_factor=1.0, jitter=False, retry_on=Exception
    )
    grafo = _grafo_con_retry(nodo, politica)
    with pytest.raises(RuntimeError, match="503"):
        grafo.invoke({"valor": 1})
    assert len(intentos) == 3  # reintenta, pero al agotarse la excepcion sale: no hay camino a "transferir"


def test_retry_policy_por_defecto_no_reintenta_un_runtime_error():
    intentos = []

    def nodo(estado):
        intentos.append(1)
        raise RuntimeError("503 simulado")

    grafo = _grafo_con_retry(nodo, RetryPolicy(initial_interval=0.0, jitter=False))
    with pytest.raises(RuntimeError):
        grafo.invoke({"valor": 1})
    assert len(intentos) == 1
