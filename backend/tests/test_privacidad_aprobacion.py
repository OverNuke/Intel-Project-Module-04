"""BR-9: el campo nuevo `vence_en` no mete datos personales al estado (spec 004 C10).

Es regresion sobre el campo nuevo, no un rojo: hoy debe pasar. El control positivo y la mutacion de
`tareas.md` A4 demuestran que la prueba puede fallar. Limite: BR-9 solo se afirma para los patrones del
Guardian (SRS H-6); un dato personal que el Guardian no reconoce no lo detecta ningun escaner.
"""

from datetime import datetime, timedelta

import pytest
from ayudas import armar_contexto, buscar_marcador, enviar, guion_vpn

from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion

M = "ZXQ7731marcador"
CONTACTO = "persona@alfa.example"
TEXTO = f"No puedo conectarme a la VPN desde casa. Mi contraseña es {M}"
HILO = {"configurable": {"thread_id": "h1"}}


@pytest.fixture
def armado(tmp_path):
    banco = armar_contexto(tmp_path, guiones=guion_vpn())
    yield banco
    banco.cerrar()


def decidir(banco):
    return decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)


def comprobar_privacidad(banco):
    assert buscar_marcador(banco, M) == []  # el marcador solo estaba en el texto original
    sitios = buscar_marcador(banco, CONTACTO)
    fuera_de_lugar = [s for s in sitios if s.startswith(("estado:", "historial:", "entradas:", "bytes:estado.db"))]
    assert fuera_de_lugar == []  # ni en el estado, ni en su historial, ni en `estado.db*`, ni en los modelos
    return {s for s in sitios if s.startswith("celda:")}


def test_recorrido_aprobado_el_contacto_solo_esta_en_contactos_y_en_el_ticket(armado):
    enviar(armado, TEXTO, contacto=CONTACTO)
    decidir(armado)
    assert len(armado.tickets()) == 1  # el recorrido llego hasta el ticket
    assert comprobar_privacidad(armado) == {"celda:mesa.db:contactos", "celda:mesa.db:tickets"}
    vence_en = armado.ctx.grafo.get_state(HILO).values["vence_en"]
    assert datetime.fromisoformat(vence_en) - datetime.fromisoformat("2026-12-02T10:00:00-06:00") == timedelta(hours=24)


def test_recorrido_tardio_el_contacto_solo_esta_en_contactos(armado):
    enviar(armado, TEXTO, contacto=CONTACTO)
    armado.reloj.avanzar(timedelta(hours=25))
    decidir(armado)
    assert armado.tickets() == []  # el recorrido termino sin ticket
    assert comprobar_privacidad(armado) == {"celda:mesa.db:contactos"}
    vence_en = armado.ctx.grafo.get_state(HILO).values["vence_en"]
    assert datetime.fromisoformat(vence_en).isoformat() == vence_en  # solo una fecha, nada mas


def test_control_positivo_un_marcador_en_vence_en_si_se_encuentra(armado):
    # Si `vence_en` guardara texto del usuario, el escaner lo veria: la prueba puede fallar.
    enviar(armado, TEXTO, contacto=CONTACTO)
    armado.ctx.grafo.update_state(HILO, {"vence_en": M}, as_node="avisar_aprobador")
    sitios = buscar_marcador(armado, M)
    assert any(s.startswith("estado:") for s in sitios) and any(s.startswith("historial:") for s in sitios)
