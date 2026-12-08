"""Simultaneidad y esperas largas (spec 006 §7 y §8): un uvicorn real en loopback, agentes dobles, sin red externa.

No basta con "no hubo errores": se comprueba que las peticiones se SOLAPAN (barreras y eventos) y cuantas veces se
llamo a cada agente.
"""

import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import httpx
import pytest
import uvicorn

from ariadna.agentes.contratos import ErrorDeModelo
from ariadna.agentes.simulados import AgenteDeDiagnostico
from ariadna.aplicacion.contexto import Contexto
from ariadna.grafo.construir import construir_grafo

from ayudas import AGENTES, armar_contexto
from ayudas_api import SOLICITUDES, app_de, iniciar_sesion, mensaje, nuevo_id


class Doble:
    """Agente seguro entre hilos: cuenta llamadas y puede esperar o fallar antes de responder."""

    def __init__(self, nombre, antes=None):
        self._real = AgenteDeDiagnostico(nombre)
        self._candado = threading.Lock()
        self.antes = antes
        self.llamadas = 0
        self.entradas = []

    def __call__(self, entrada):
        with self._candado:
            self.llamadas += 1
            numero = self.llamadas
        if self.antes:
            self.antes(entrada, numero)
        return self._real(entrada)


@contextmanager
def servidor(app):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    uno = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=puerto, log_level="critical"))
    hilo = threading.Thread(target=uno.run, daemon=True)
    hilo.start()
    limite = time.monotonic() + 20
    while not uno.started:
        assert time.monotonic() < limite and hilo.is_alive(), "el servidor no arranco"
        time.sleep(0.02)
    limites = httpx.Limits(max_connections=100, max_keepalive_connections=100)
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{puerto}", timeout=30, limits=limites, trust_env=False) as c:
            iniciar_sesion(c)  # spec 007: todas las peticiones de estas pruebas van con la misma sesion (TI)
            yield c
    finally:
        uno.should_exit = True
        hilo.join(timeout=20)


@pytest.fixture
def banco(tmp_path):
    dobles = {nombre: Doble(nombre) for nombre in AGENTES}
    armado = armar_contexto(tmp_path, sustitutos=dobles)
    armado.dobles = dobles
    yield armado
    armado.cerrar()


def _a_la_vez(*tareas):
    salida = threading.Barrier(len(tareas))

    def correr(tarea):
        salida.wait(timeout=20)
        return tarea()

    with ThreadPoolExecutor(max_workers=len(tareas)) as grupo:
        return list(grupo.map(correr, tareas))


@pytest.mark.parametrize("cuantos", [20, 50])  # 50: mas que el grupo de 40 hilos que trae AnyIO
def test_muchos_hilos_a_la_vez_corren_de_verdad_en_paralelo(banco, cuantos):
    reunion = threading.Barrier(cuantos)
    banco.dobles["enrutador"].antes = lambda *_: reunion.wait(timeout=20)  # solo pasa si TODOS estan dentro
    with servidor(app_de(banco)) as cliente:
        hilos = [nuevo_id() for _ in range(cuantos)]
        respuestas = _a_la_vez(*[lambda h=h: mensaje(cliente, h) for h in hilos])
        assert [r.status_code for r in respuestas] == [200] * cuantos
        assert {r.json()["estado"] for r in respuestas} == {"en_revision"}
        referencias = sorted(r.json()["datos"]["referencia"] for r in respuestas)
        assert referencias == [f"PROV-{n:04d}" for n in range(1, cuantos + 1)]
        assert len(cliente.get(SOLICITUDES).json()) == cuantos


def test_cinco_veces_el_mismo_mensaje_a_la_vez_dan_una_sola_respuesta(banco):
    banco.dobles["enrutador"].antes = lambda *_: time.sleep(0.3)
    hilo, id_mensaje = nuevo_id(), nuevo_id()
    with servidor(app_de(banco)) as cliente:
        respuestas = _a_la_vez(*[lambda: mensaje(cliente, hilo, id_mensaje=id_mensaje)] * 5)
    assert [r.status_code for r in respuestas] == [200] * 5
    assert len({r.text for r in respuestas}) == 1
    assert len(respuestas[0].json()["mensajes"]) == 2
    assert {n: d.llamadas for n, d in banco.dobles.items()} == dict.fromkeys(AGENTES, 1)


def _pendiente_y_registro_lento(banco, cliente):
    mensaje(cliente, nuevo_id())
    real = banco.db.registrar_ticket

    def lento(ticket):
        time.sleep(0.3)
        return real(ticket)

    banco.db.registrar_ticket = lento
    return f"{SOLICITUDES}/{cliente.get(SOLICITUDES).json()[0]['id']}"


def test_dos_aprobaciones_a_la_vez_dan_un_ticket_un_folio_y_un_ya_decidida(banco):
    with servidor(app_de(banco)) as cliente:
        base = _pendiente_y_registro_lento(banco, cliente)
        respuestas = _a_la_vez(*[lambda: cliente.post(f"{base}/aprobar")] * 2)
    assert [r.status_code for r in respuestas] == [200, 200]
    cuerpos = sorted((r.json() for r in respuestas), key=lambda c: c["tipo"])
    assert [c["tipo"] for c in cuerpos] == ["aprobada", "ya_decidida"]
    assert cuerpos[0]["folio"] == cuerpos[1]["folio"] == "ALFA-TI-2026-000001"
    assert len(banco.tickets()) == 1
    assert banco.db.ultimo_consecutivo("ALFA", "TI", 2026) == 1


def test_aprobar_y_rechazar_a_la_vez_dejan_una_sola_decision(banco):
    with servidor(app_de(banco)) as cliente:
        base = _pendiente_y_registro_lento(banco, cliente)
        respuestas = _a_la_vez(
            lambda: cliente.post(f"{base}/aprobar"),
            lambda: cliente.post(f"{base}/rechazar"),
        )
    cuerpos = [r.json() for r in respuestas]
    ganador = next(c for c in cuerpos if c["tipo"] != "ya_decidida")
    perdedor = next(c for c in cuerpos if c["tipo"] == "ya_decidida")
    assert perdedor["decision"] == ganador["tipo"]
    assert len(banco.tickets()) == (1 if ganador["tipo"] == "aprobada" else 0)


def test_un_hilo_lento_no_bloquea_a_los_demas(banco):
    dentro, soltar = threading.Event(), threading.Event()

    def antes(entrada, _numero):
        if "LENTO" in entrada.texto:
            dentro.set()
            assert soltar.wait(timeout=20)

    banco.dobles["enrutador"].antes = antes
    with servidor(app_de(banco)) as cliente, ThreadPoolExecutor(max_workers=1) as grupo:
        lento = grupo.submit(mensaje, cliente, nuevo_id(), "LENTO: no conecta la VPN")
        assert dentro.wait(timeout=20)
        rapido = mensaje(cliente, nuevo_id())  # termina mientras el otro sigue detenido
        assert rapido.status_code == 200 and not lento.done()
        assert cliente.get(SOLICITUDES).status_code == 200
        soltar.set()
        assert lento.result(timeout=20).json()["estado"] == "en_revision"


def _fallar_las_primeras(veces):
    def antes(_entrada, numero):
        if numero <= veces:
            raise ErrorDeModelo("429 simulado")

    return antes


def test_las_esperas_de_10_30_y_60_se_cumplen_y_la_respuesta_no_se_pierde(banco):
    """Reloj inyectado: `dormidas` anota lo que se habria esperado."""
    banco.dobles["enrutador"].antes = _fallar_las_primeras(3)
    deps = {**banco.deps, "esperas": (10, 30, 60)}
    banco.ctx = Contexto(
        grafo=construir_grafo(checkpointer=banco.saver, **deps), registro=banco.db, config=banco.ctx.config,
        reloj=banco.reloj,
    )
    with servidor(app_de(banco)) as cliente:
        respuesta = mensaje(cliente, nuevo_id())
    assert respuesta.status_code == 200 and respuesta.json()["estado"] == "en_revision"
    assert banco.dormidas == [10, 30, 60]


def test_con_esperas_reales_cortas_la_peticion_queda_abierta_y_otra_avanza(banco):
    def antes(entrada, _numero):
        if "LENTO" in entrada.texto and fallos.pop():
            raise ErrorDeModelo("429 simulado")

    fallos = [False, True, True, True]  # tres fallos y a la cuarta responde
    banco.dobles["enrutador"].antes = antes
    deps = {**banco.deps, "esperas": (0.5, 1.0, 1.5), "dormir": time.sleep}
    banco.ctx = Contexto(
        grafo=construir_grafo(checkpointer=banco.saver, **deps), registro=banco.db, config=banco.ctx.config,
        reloj=banco.reloj,
    )
    with servidor(app_de(banco)) as cliente, ThreadPoolExecutor(max_workers=1) as grupo:
        inicio = time.monotonic()
        lento = grupo.submit(mensaje, cliente, nuevo_id(), "LENTO: no conecta la VPN")
        rapido = mensaje(cliente, nuevo_id())
        assert rapido.status_code == 200 and not lento.done()
        assert lento.result(timeout=20).json()["estado"] == "en_revision"
        assert time.monotonic() - inicio >= 3.0
