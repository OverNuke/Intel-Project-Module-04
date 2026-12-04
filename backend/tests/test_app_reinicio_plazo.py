"""El plazo de la aprobacion sobrevive a un proceso nuevo (spec 004 C7; N-5; ADR-0001, D-02).

Dos procesos reales (`subprocess` con `sys.executable`) sobre las mismas bases. El hijo recibe la hora de
su reloj como tercer argumento de `tests/_proceso.py`. Limite: el hijo arma con `armar_contexto`, no con
`abrir_aplicacion`; esta ultima se prueba en `test_app_composicion.py`.
"""

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from ariadna.dominio import mensajes

PROCESO = Path(__file__).resolve().parent / "_proceso.py"
VENCE_EN = "2026-12-03T10:00:00-06:00"  # T0 (2026-12-02T10:00) + 24 h
EN_PLAZO = "2026-12-02T12:00:00-06:00"
FUERA_DE_PLAZO = "2026-12-03T11:00:00-06:00"  # T0 + 25 h


def correr(accion: str, carpeta: Path, hora: str | None = None) -> dict:
    argumentos = [sys.executable, str(PROCESO), accion, str(carpeta)] + ([hora] if hora else [])
    resultado = subprocess.run(
        argumentos, capture_output=True, text=True, check=False, encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    assert resultado.returncode == 0, f"{accion} fallo:\n{resultado.stdout}\n{resultado.stderr}"
    return json.loads(resultado.stdout.strip().splitlines()[-1])


def consultar(ruta: Path, sql: str):
    conexion = sqlite3.connect(ruta)
    try:
        return conexion.execute(sql).fetchall()
    finally:
        conexion.close()


@pytest.fixture
def pausa_iniciada(tmp_path):
    inicio = correr("iniciar", tmp_path)  # primer proceso: el reloj de siempre, en T0
    assert inicio == {"respuesta": mensajes.espera_aprobacion(), "resultado": "en_aprobacion"}
    escrito = consultar(tmp_path / "mesa.db", "SELECT vence_en FROM aprobaciones")
    assert escrito == [(VENCE_EN,)]
    return tmp_path


def test_c7_en_plazo_el_proceso_nuevo_registra_un_ticket(pausa_iniciada):
    hijo = correr("aprobar", pausa_iniciada, EN_PLAZO)
    assert hijo["resultado"] == "registrado"
    assert hijo["llamadas"] == 0  # el segundo proceso no llamo a ningun modelo
    assert hijo["vence_en"] == VENCE_EN  # lo que leyo del checkpoint es lo que escribio el primero
    assert consultar(pausa_iniciada / "mesa.db", "SELECT COUNT(*) FROM tickets") == [(1,)]


def test_c7_fuera_de_plazo_el_proceso_nuevo_no_registra_nada(pausa_iniciada):
    hijo = correr("aprobar", pausa_iniciada, FUERA_DE_PLAZO)
    assert hijo["resultado"] == "expirado"
    assert hijo["llamadas"] == 0
    assert hijo["vence_en"] == VENCE_EN
    assert consultar(pausa_iniciada / "mesa.db", "SELECT COUNT(*) FROM tickets") == [(0,)]
    assert consultar(pausa_iniciada / "mesa.db", "SELECT estado FROM aprobaciones") == [("expirada",)]
    assert consultar(pausa_iniciada / "mesa.db", "SELECT COUNT(*) FROM folios WHERE ultimo_consecutivo > 0") == [(0,)]


def test_c7_la_salida_del_hijo_no_trae_contactos_ni_llaves(pausa_iniciada):
    hijo = correr("aprobar", pausa_iniciada, EN_PLAZO)
    assert set(hijo) == {"aplicada", "resultado", "llamadas", "vence_en"}
    assert "@" not in json.dumps(hijo)
