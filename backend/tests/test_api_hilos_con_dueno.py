"""Hilos con dueno (spec 007 §4): nadie lee ni escribe un hilo ajeno, y la carrera por un UUID nuevo (A6, A7)."""

import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from ariadna.aplicacion.enviar_mensaje import enviar_mensaje

from ayudas_acceso import Montaje, montaje_con_dobles
from ayudas_api import TEXTO_VPN, mensaje, nuevo_id

NO_EXISTE = {"error": "no_existe"}


@pytest.fixture
def montar(tmp_path):
    montajes = []

    def crear(con_dobles=False, **opciones):
        carpeta = tmp_path / str(len(montajes))
        carpeta.mkdir()
        montajes.append((montaje_con_dobles if con_dobles else Montaje)(carpeta, **opciones))
        return montajes[-1]

    yield crear
    for montaje in montajes:
        montaje.cerrar()


def _duenos(m, id_hilo):
    return m.acceso.db.conexion.execute("SELECT cuenta_id FROM hilos WHERE id_hilo = ?", (id_hilo,)).fetchall()


# --- A6


@pytest.mark.parametrize("otro", ["ti", "supervisor"])
def test_otra_cuenta_no_lee_ni_escribe_un_hilo_ajeno_y_no_se_revela_que_existe(montar, otro):
    m = montar()
    ana = m.cliente("usuario")
    hilo = nuevo_id()
    propio = mensaje(ana, hilo).json()
    llamadas = m.banco.total_llamadas()
    otra = m.cliente(otro)
    leer = otra.get(f"/api/hilos/{hilo}")
    escribir = mensaje(otra, hilo, "Hola, intento escribir en un hilo ajeno")
    for respuesta in (leer, escribir):
        assert (respuesta.status_code, respuesta.json()) == (404, NO_EXISTE)
    assert m.banco.total_llamadas() == llamadas  # el grafo no corrio
    assert ana.get(f"/api/hilos/{hilo}").json() == propio  # el hilo de Ana no cambio
    assert m.banco.consulta("SELECT COUNT(*) FROM mensajes_recibidos")[0][0] == 1


def test_el_404_de_un_hilo_ajeno_es_igual_al_de_uno_que_nunca_existio(montar):
    """No se puede distinguir 'es de otra persona' de 'no existe': las dos respuestas son identicas (BR-9)."""
    m = montar()
    hilo = nuevo_id()
    mensaje(m.cliente("usuario"), hilo)
    luis = m.cliente("ti")
    ajeno = luis.post(f"/api/hilos/{hilo}/mensajes", json={"id_mensaje": nuevo_id(), "texto": "hola"})
    assert ajeno.status_code == 404 and ajeno.json() == NO_EXISTE
    # un hilo sin uso se LEE vacio (006 §2.2): lo que no debe pasar es que un hilo ajeno se lea como vacio
    assert luis.get(f"/api/hilos/{hilo}").status_code == 404


def test_el_primer_mensaje_da_el_dueno_y_leer_un_uuid_nuevo_no_lo_crea(montar):
    m = montar()
    luis, ana = m.cliente("ti"), m.cliente("usuario")
    hilo = nuevo_id()
    vacio = luis.get(f"/api/hilos/{hilo}").json()
    assert (vacio["estado"], vacio["mensajes"]) == ("seguimiento", [])
    assert _duenos(m, hilo) == []  # leer no reclama
    assert mensaje(ana, hilo).status_code == 200  # por eso Ana todavia puede usarlo
    assert [fila[0] for fila in _duenos(m, hilo)] == [m.cuenta_id("usuario")]


def test_un_conflicto_de_id_mensaje_no_deja_un_hilo_fantasma_con_dueno(montar):
    m = montar()
    ana = m.cliente("usuario")
    id_mensaje = nuevo_id()
    mensaje(ana, nuevo_id(), id_mensaje=id_mensaje)
    segundo = nuevo_id()
    respuesta = mensaje(ana, segundo, id_mensaje=id_mensaje)
    assert (respuesta.status_code, respuesta.json()) == (409, {"error": "id_mensaje_en_otro_hilo"})
    assert _duenos(m, segundo) == []


def test_un_hilo_anterior_a_este_cambio_sin_dueno_no_se_lee_ni_se_escribe_por_la_web(montar):
    m = montar()
    hilo = nuevo_id()
    enviar_mensaje(  # como lo dejaba la spec 006: sin pasar por la tabla de duenos
        m.banco.ctx, empresa_id="ALFA", id_hilo=hilo, id_mensaje=nuevo_id(), canal="web", texto=TEXTO_VPN,
        contacto="solicitante@alfa.example",
    )
    llamadas = m.banco.total_llamadas()
    for rol in ("usuario", "ti"):
        cliente = m.cliente(rol)
        assert (cliente.get(f"/api/hilos/{hilo}").status_code, cliente.get(f"/api/hilos/{hilo}").json()) == (404, NO_EXISTE)
        assert mensaje(cliente, hilo).status_code == 404
    assert m.banco.total_llamadas() == llamadas and _duenos(m, hilo) == []  # y nadie lo secuestro


def test_la_misma_cuenta_desde_otra_sesion_sigue_viendo_sus_hilos(montar):
    m = montar()
    hilo = nuevo_id()
    primero = mensaje(m.cliente("usuario"), hilo).json()
    assert m.cliente("usuario").get(f"/api/hilos/{hilo}").json() == primero


# --- A7


def test_dos_cuentas_a_la_vez_sobre_el_mismo_uuid_nuevo_dejan_un_dueno_y_un_procesamiento(montar):
    for _ in range(5):
        m = montar(con_dobles=True)
        m.dobles["enrutador"].antes = lambda *_: time.sleep(0.15)  # ensancha la carrera
        ana, luis = m.cliente("usuario"), m.cliente("ti")
        hilo = nuevo_id()
        salida = threading.Barrier(2)

        def enviar(cliente, salida=salida, hilo=hilo):  # atados a esta vuelta del ciclo
            salida.wait(timeout=20)
            return mensaje(cliente, hilo)

        with ThreadPoolExecutor(max_workers=2) as grupo:
            respuestas = list(grupo.map(enviar, (ana, luis)))
        assert sorted(r.status_code for r in respuestas) == [200, 404]
        perdedora = next(r for r in respuestas if r.status_code == 404)
        assert perdedora.json() == NO_EXISTE
        assert len(_duenos(m, hilo)) == 1
        assert m.dobles["enrutador"].llamadas == 1  # el mensaje de la perdedora no se proceso
        assert m.banco.consulta("SELECT COUNT(*) FROM mensajes_recibidos")[0][0] == 1
