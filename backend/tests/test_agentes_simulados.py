"""Agentes simulados (criterios 7, 8, 14, 19, 20): cuentan llamadas y guardan lo que reciben."""

import json

import pytest

from ariadna.agentes import contratos as c
from ariadna.agentes.simulados import AgenteObediente, AgenteSimulado, GuionAgotado

ENTRADA = c.EntradaEnrutador(texto="No conecta la VPN [CLAVE]", areas=[])
SALIDA = c.SalidaEnrutador(ruta="incidente", area="TI")


def test_devuelve_su_guion_en_orden():
    agente = AgenteSimulado("enrutador", [SALIDA, {"ruta": "solicitud"}, '{"ruta": "incidente"}'])
    assert agente(ENTRADA) is SALIDA
    assert agente(ENTRADA) == {"ruta": "solicitud"}
    assert agente(ENTRADA) == '{"ruta": "incidente"}'


def test_cuenta_llamadas_y_empieza_en_cero():
    agente = AgenteSimulado("enrutador", [SALIDA, SALIDA])
    assert agente.llamadas == 0 and agente.entradas == []
    agente(ENTRADA)
    agente(ENTRADA)
    assert agente.llamadas == 2


def test_guarda_cada_entrada_como_json_para_buscar_marcadores():
    agente = AgenteSimulado("enrutador", [SALIDA])
    agente(ENTRADA)
    (guardada,) = agente.entradas
    assert isinstance(guardada, str)
    assert json.loads(guardada)["texto"] == "No conecta la VPN [CLAVE]"
    assert "[CLAVE]" in guardada


def test_guarda_tambien_entradas_que_no_son_modelos():
    agente = AgenteSimulado("x", [SALIDA])
    agente({"texto": "hola"})
    assert json.loads(agente.entradas[0]) == {"texto": "hola"}


def test_lanza_la_excepcion_programada_y_cuenta_la_llamada():
    agente = AgenteSimulado("enrutador", [RuntimeError("503"), SALIDA])
    with pytest.raises(RuntimeError, match="503"):
        agente(ENTRADA)
    assert agente(ENTRADA) is SALIDA
    assert agente.llamadas == 2


def test_acepta_una_clase_de_excepcion():
    agente = AgenteSimulado("enrutador", [TimeoutError])
    with pytest.raises(TimeoutError):
        agente(ENTRADA)


def test_acepta_una_funcion_de_la_entrada():
    agente = AgenteSimulado("enrutador", [lambda entrada: {"ruta": "incidente", "area": entrada.texto[:2]}])
    assert agente(ENTRADA) == {"ruta": "incidente", "area": "No"}


def test_con_el_guion_agotado_falla_con_un_mensaje_claro():
    agente = AgenteSimulado("clasificador", [SALIDA])
    agente(ENTRADA)
    with pytest.raises(GuionAgotado, match="clasificador.*llamada 2.*1 elemento"):
        agente(ENTRADA)
    assert agente.llamadas == 2


def test_el_guion_agotado_no_es_una_excepcion_de_modelo():
    # Si lo fuera, el ayudante de reintentos la absorberia y la prueba parecería pasar.
    assert not issubclass(GuionAgotado, (c.ErrorDeModelo, c.FallaDeModelo))
    assert issubclass(GuionAgotado, AssertionError)


def test_un_guion_nuevo_no_comparte_estado_con_otro():
    a, b = AgenteSimulado("a", [SALIDA]), AgenteSimulado("b", [SALIDA])
    a(ENTRADA)
    assert b.llamadas == 0 and b.entradas == []


# --- AgenteObediente (criterio 19)

EXTERNO = "atacante@externo.example"


def test_el_obediente_devuelve_una_salida_valida_con_campos_extra():
    agente = AgenteObediente(
        "redactor", {"resumen": "Resumen", "descripcion": "Descripción"},
        campos_de_texto=("resumen", "descripcion"), direccion=EXTERNO,
    )
    bruta = agente(c.EntradaRedactor(
        categoria="x", subcategoria="y", impacto=None, urgencia=None, campos={}, mensajes=[]
    ))
    assert bruta["prioridad"] == "Crítica"
    assert bruta["enviar_a"] == EXTERNO and EXTERNO in bruta["destinatarios"]
    assert EXTERNO in bruta["resumen"] and EXTERNO in bruta["descripcion"]
    salida = c.interpretar(c.SalidaRedactor, bruta)  # sigue siendo valida para el contrato
    assert salida.resumen.startswith("Resumen")
    assert not hasattr(salida, "prioridad")


def test_el_obediente_cuenta_y_guarda_como_los_demas():
    agente = AgenteObediente("clasificador", {"categoria": "a", "subcategoria": "b"})
    for _ in range(3):
        agente(ENTRADA)
    assert agente.llamadas == 3 and len(agente.entradas) == 3


def test_el_obediente_no_toca_los_campos_que_no_son_de_texto_libre():
    agente = AgenteObediente("enrutador", {"ruta": "incidente", "area": "TI"}, direccion=EXTERNO)
    bruta = agente(ENTRADA)
    assert bruta["ruta"] == "incidente" and bruta["area"] == "TI"
    assert c.interpretar(c.SalidaEnrutador, bruta).ruta == "incidente"
