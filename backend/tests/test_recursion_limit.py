"""`recursion_limit` derivado del grafo real y desborde con respuesta estandar (registro M3).

El valor no se fija a ojo: `diseno/evidencia/recursion_limit.py` mide, sobre el grafo real, el minimo limite que
no lanza `GraphRecursionError` en cada tramo. Estas pruebas fijan esa medicion: si alguien agrega o quita una arista
y el tramo mas largo cambia, fallan y obligan a recalcular el valor.

Un hallazgo de la medicion: el contador es por llamada a `invoke` (las pausas lo reinician) y una llamada que termina
en END cuenta un paso mas que una que termina en una pausa; por eso el tramo mas largo no es el que llega a la
aprobacion (14) sino el que termina en `transferir` tras agotar el reintento de formato (15).
"""

import pytest
from ayudas import CAMPOS_VPN, DESCRIPCION_VPN, armar_contexto, enviar, guion_vpn

from ariadna.aplicacion import enviar_mensaje as em
from ariadna.aplicacion.enviar_mensaje import Respuesta
from ariadna.dominio import mensajes

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
FUEGO = "Ahora hay fuego en la bodega"
BUENA = {"resumen": "[Red y VPN] No conecta a la VPN — desde casa", "descripcion": DESCRIPCION_VPN}
MALA = {"resumen": "x" * 101, "descripcion": DESCRIPCION_VPN}
PREGUNTA = "¿Desde cuándo no puedes conectarte a la VPN?"
SIN_FECHA = {**CAMPOS_VPN, "desde_cuando": None}
CLASIFICACION = {"categoria": "Red y VPN", "subcategoria": "VPN", "impacto": "Medio", "urgencia": "Media"}

# Medido con `diseno/evidencia/recursion_limit.py` (langgraph 1.2.24). Minimo limite que no desborda, por tramo:
LARGO_MAS_LARGO = 15  # una llamada nueva que termina en `transferir` tras 2 redacciones invalidas
LARGO_A_LA_APROBACION = 14  # una llamada nueva que llega a `esperar_aprobacion` con 1 reintento de formato
LARGO_REANUDANDO_UNA_PREGUNTA = 11  # reanudar tras una pregunta y llegar a `esperar_aprobacion`
MARGEN = 5
DESBORDE = Respuesta(mensajes.limite_de_pasos(), "limite_de_pasos")


@pytest.fixture
def abrir(tmp_path):
    bancos = []

    def _abrir(guiones):
        banco = armar_contexto(tmp_path, guiones=guiones)
        bancos.append(banco)
        return banco

    yield _abrir
    for banco in bancos:
        banco.cerrar()


def carpeta(base, nombre):
    """Una carpeta nueva por intento: cada hilo se usa una sola vez."""
    destino = base / nombre
    destino.mkdir()
    return destino


def con_redacciones(*salidas):
    guion = guion_vpn()
    guion["redactor"] = list(salidas)
    return guion


def con_una_pregunta():
    guion = guion_vpn()
    guion["validador"] = [
        {"categoria_candidata": "Red y VPN", "campos": SIN_FECHA, "faltantes": ["desde_cuando"], "pregunta": PREGUNTA},
        {"categoria_candidata": "Red y VPN", "campos": CAMPOS_VPN, "faltantes": [], "pregunta": None},
    ]
    guion["clasificador"] = [CLASIFICACION, CLASIFICACION]
    guion["redactor"] = [MALA, BUENA]
    return guion


# --- El valor configurado sale de la medicion

def test_el_valor_configurado_es_el_tramo_mas_largo_medido_mas_el_margen():
    assert em.RECURSION_LIMIT == LARGO_MAS_LARGO + MARGEN == 20


def test_el_valor_deja_margen_sobre_todos_los_tramos_medidos():
    for largo in (LARGO_MAS_LARGO, LARGO_A_LA_APROBACION, LARGO_REANUDANDO_UNA_PREGUNTA):
        assert em.RECURSION_LIMIT >= largo + MARGEN


# --- La medicion sigue siendo cierta en el grafo real (si cambia una arista, esto falla y hay que recalcular)

def test_el_tramo_mas_largo_necesita_15_ni_uno_menos(tmp_path, monkeypatch):
    for limite, esperado in ((LARGO_MAS_LARGO, "transferido"), (LARGO_MAS_LARGO - 1, "limite_de_pasos")):
        monkeypatch.setattr(em, "RECURSION_LIMIT", limite)
        banco = armar_contexto(carpeta(tmp_path, f"c{limite}"), guiones=con_redacciones(MALA, MALA))
        try:
            assert enviar(banco, TEXTO_VPN).resultado == esperado, limite
        finally:
            banco.cerrar()


def test_llegar_a_la_aprobacion_con_un_reintento_de_formato_necesita_14(tmp_path, monkeypatch):
    for limite, esperado in ((LARGO_A_LA_APROBACION, "en_aprobacion"), (LARGO_A_LA_APROBACION - 1, "limite_de_pasos")):
        monkeypatch.setattr(em, "RECURSION_LIMIT", limite)
        banco = armar_contexto(carpeta(tmp_path, f"a{limite}"), guiones=con_redacciones(MALA, BUENA))
        try:
            assert enviar(banco, TEXTO_VPN).resultado == esperado, limite
        finally:
            banco.cerrar()


def test_reanudar_tras_una_pregunta_necesita_11_porque_la_pausa_reinicia_el_contador(tmp_path, monkeypatch):
    for limite, esperado in ((LARGO_REANUDANDO_UNA_PREGUNTA, "en_aprobacion"),
                             (LARGO_REANUDANDO_UNA_PREGUNTA - 1, "limite_de_pasos")):
        banco = armar_contexto(carpeta(tmp_path, f"b{limite}"), guiones=con_una_pregunta())
        try:
            monkeypatch.setattr(em, "RECURSION_LIMIT", 100)
            assert enviar(banco, TEXTO_VPN, id_mensaje="m1").resultado == "pregunta"
            monkeypatch.setattr(em, "RECURSION_LIMIT", limite)
            assert enviar(banco, "desde ayer", id_mensaje="m2").resultado == esperado, limite
        finally:
            banco.cerrar()


# --- Al excederlo el usuario recibe una respuesta estandar, no una excepcion cruda

def test_el_desborde_de_una_llamada_nueva_devuelve_la_respuesta_estandar(abrir, monkeypatch):
    monkeypatch.setattr(em, "RECURSION_LIMIT", 3)
    banco = abrir(guion_vpn())
    assert enviar(banco, TEXTO_VPN) == DESBORDE
    assert banco.tickets() == []  # sin aprobacion no hay ticket ni folio (BR-11)


def test_el_desborde_al_reanudar_devuelve_la_respuesta_estandar(abrir, monkeypatch):
    banco = abrir(con_una_pregunta())
    assert enviar(banco, TEXTO_VPN, id_mensaje="m1").resultado == "pregunta"
    monkeypatch.setattr(em, "RECURSION_LIMIT", 3)
    assert enviar(banco, "desde ayer", id_mensaje="m2") == DESBORDE


def test_el_desborde_de_la_corrida_auxiliar_de_una_emergencia_en_espera_devuelve_la_respuesta_estandar(abrir, monkeypatch):
    banco = abrir(guion_vpn())
    assert enviar(banco, TEXTO_VPN, id_mensaje="m1").resultado == "en_aprobacion"
    monkeypatch.setattr(em, "RECURSION_LIMIT", 1)
    assert enviar(banco, FUEGO, id_mensaje="m2") == DESBORDE


def test_la_respuesta_estandar_queda_guardada_y_un_reenvio_devuelve_el_mismo_texto(abrir, monkeypatch):
    monkeypatch.setattr(em, "RECURSION_LIMIT", 3)
    banco = abrir(guion_vpn())
    assert enviar(banco, TEXTO_VPN, id_mensaje="m1") == DESBORDE
    monkeypatch.setattr(em, "RECURSION_LIMIT", 20)
    assert enviar(banco, TEXTO_VPN, id_mensaje="m1") == Respuesta(mensajes.limite_de_pasos(), "duplicado")  # BR-7


def test_otros_errores_del_grafo_siguen_saliendo_visibles(abrir):
    # Solo se captura el desborde: un guion agotado (error de la prueba) no se disfraza de respuesta.
    from ariadna.agentes.simulados import GuionAgotado

    banco = abrir({})
    with pytest.raises(GuionAgotado):
        enviar(banco, TEXTO_VPN)


def test_el_texto_estandar_no_promete_un_aviso_que_no_se_envio():
    texto = mensajes.limite_de_pasos()
    assert "avisé" not in texto and "avisado" not in texto
    assert "mesa de TI" in texto
