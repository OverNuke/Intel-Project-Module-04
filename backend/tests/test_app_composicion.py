"""Composicion: abrir las dos bases y armar el grafo (spec 004 C15; M1; plan, seccion 4).

`aplicacion/ensamblar.py` es la raiz de composicion: aqui, y no en `grafo/`, se conoce `infraestructura/` (P-20).
El banco de pruebas `tests/ayudas.armar_contexto` no se toca: esta prueba comprueba que da el mismo comportamiento.
"""

import inspect
import shutil
import sqlite3
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from ayudas import AGENTES, armar_contexto, enviar, guion_vpn
from test_arquitectura_capas import imports_fuera_de_la_lista

from ariadna.agentes.simulados import AgenteSimulado
from ariadna.aplicacion import ensamblar
from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.aplicacion.ensamblar import abrir_aplicacion
from ariadna.aplicacion.enviar_mensaje import enviar_mensaje
from ariadna.grafo.puertos import Agentes, ConjuntoAgentes
from ariadna.infraestructura.festivos_simulados import FestivosSimulados
from ariadna.infraestructura.notificador_simulado import NotificadorSimulado
from ariadna.infraestructura.reloj import RelojFijo
from ariadna.infraestructura.semillas import cargar_configuracion

SRC = Path(__file__).resolve().parent.parent / "src" / "ariadna"
TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
CONTACTO = "persona@alfa.example"


def dependencias(guiones):
    principal = {n: AgenteSimulado(f"{n}-principal", guiones.get(n, [])) for n in AGENTES}
    respaldo = {n: AgenteSimulado(f"{n}-respaldo", []) for n in AGENTES}
    return {
        "agentes": ConjuntoAgentes(Agentes(**principal), Agentes(**respaldo)),
        "crear_notificador": lambda db, reloj: NotificadorSimulado(db, reloj),
        "festivos": FestivosSimulados([]),
        "config": cargar_configuracion("ALFA"),
        "reloj": RelojFijo(datetime(2026, 12, 2, 10, 0, tzinfo=ZoneInfo("America/Mexico_City"))),
        "esperas": (0, 0, 0),
        "dormir": lambda segundos: None,
    }


def correr_hasta_el_ticket(ctx):
    respuesta = enviar_mensaje(ctx, empresa_id="ALFA", id_hilo="h1", id_mensaje="m1", canal="chat",
                               texto=TEXTO_VPN, contacto=CONTACTO)
    decision = decidir_aprobacion(ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    tickets = ctx.registro.conexion.execute(
        "SELECT folio, aprobador, contacto_solicitante, categoria, prioridad FROM tickets").fetchall()
    correos = [(c["tipo"], c["destinatario"]) for c in ctx.registro.correos_simulados()]
    return respuesta, decision.respuesta, tickets, correos


def test_una_vpn_completa_hasta_el_ticket_se_comporta_como_el_banco_de_pruebas(tmp_path):
    (tmp_path / "banco").mkdir()
    banco = armar_contexto(tmp_path / "banco", guiones=guion_vpn())
    try:
        esperado = correr_hasta_el_ticket(banco.ctx)
    finally:
        banco.cerrar()
    app = abrir_aplicacion(tmp_path / "app", **dependencias(guion_vpn()))
    try:
        obtenido = correr_hasta_el_ticket(app.ctx)
    finally:
        app.cerrar()
    assert obtenido == esperado
    assert obtenido[2] == [("ALFA-TI-2026-000001", "agente_mesa_ti", CONTACTO, "Red y VPN", "Media")]


def test_crea_la_carpeta_si_falta_y_deja_las_dos_bases_con_nombres_fijos(tmp_path):
    carpeta = tmp_path / "datos" / "ariadna"
    assert not carpeta.exists()
    app = abrir_aplicacion(carpeta, **dependencias(guion_vpn()))
    try:
        enviar_mensaje(app.ctx, empresa_id="ALFA", id_hilo="h1", id_mensaje="m1", canal="chat",
                       texto=TEXTO_VPN, contacto=None)
    finally:
        app.cerrar()
    assert (carpeta / "mesa.db").is_file() and (carpeta / "estado.db").is_file()


def test_la_pausa_sobrevive_a_cerrar_y_volver_a_abrir_la_aplicacion(tmp_path):
    primera = abrir_aplicacion(tmp_path, **dependencias(guion_vpn()))
    try:
        enviar_mensaje(primera.ctx, empresa_id="ALFA", id_hilo="h1", id_mensaje="m1", canal="chat",
                       texto=TEXTO_VPN, contacto=CONTACTO)
    finally:
        primera.cerrar()
    segunda = abrir_aplicacion(tmp_path, **dependencias({}))  # agentes sin guion: si los llamara, fallaria
    try:
        resultado = decidir_aprobacion(segunda.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
        assert resultado.aplicada and resultado.respuesta.resultado == "registrado"
    finally:
        segunda.cerrar()


def test_cerrar_cierra_las_dos_conexiones(tmp_path):
    app = abrir_aplicacion(tmp_path, **dependencias(guion_vpn()))
    app.cerrar()
    with pytest.raises(sqlite3.ProgrammingError):
        app.ctx.registro.conexion.execute("SELECT 1")


def test_el_notificador_se_crea_con_la_base_y_el_reloj(tmp_path):
    recibidos = []

    def crear(db, reloj):
        recibidos.append((db, reloj))
        return NotificadorSimulado(db, reloj)

    deps = dependencias(guion_vpn()) | {"crear_notificador": crear}
    app = abrir_aplicacion(tmp_path, **deps)
    try:
        assert recibidos == [(app.ctx.registro, deps["reloj"])]
    finally:
        app.cerrar()


# --- Arquitectura y entorno


def test_grafo_no_importa_infraestructura_ni_aplicacion():
    for archivo in (SRC / "grafo").glob("*.py"):
        fuera = imports_fuera_de_la_lista(archivo.read_text(encoding="utf-8"), "grafo")
        assert not [m for m in fuera if "infraestructura" in m or "aplicacion" in m], archivo.name


def test_ensamblar_no_lee_ni_crea_variables_de_entorno():
    fuente = inspect.getsource(ensamblar)
    assert "environ" not in fuente and "getenv" not in fuente


# --- `.gitignore`: las dos bases y sus archivos auxiliares de SQLite (C15)

RAIZ_DEL_REPOSITORIO = Path(__file__).resolve().parents[2]
ARCHIVOS_DE_LAS_BASES = (
    "backend/estado.db", "backend/estado.db-wal", "backend/estado.db-shm",  # el WAL lo crea SqliteSaver.setup()
    "backend/mesa.db", "backend/mesa.db-journal",
)


@pytest.mark.parametrize("archivo", ARCHIVOS_DE_LAS_BASES)
def test_c15_git_ignora_las_bases_y_sus_archivos_auxiliares(archivo):
    git = shutil.which("git")
    if git is None or not (RAIZ_DEL_REPOSITORIO / ".git").exists():
        pytest.skip("hace falta git y el repositorio para consultar `git check-ignore`")
    resultado = subprocess.run([git, "check-ignore", "-q", archivo], cwd=RAIZ_DEL_REPOSITORIO, check=False)
    assert resultado.returncode == 0, f"{archivo} no esta ignorado por git"
