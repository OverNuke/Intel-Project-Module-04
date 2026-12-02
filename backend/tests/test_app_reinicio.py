"""Reinicio (criterio 16): una pausa iniciada en un proceso se reanuda en otro (ADR-0001, D-02)."""

import json
import os
import sqlite3
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest
from ayudas import armar_contexto, enviar, guion_vpn

from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.aplicacion.enviar_mensaje import configuracion_de_hilo
from ariadna.aplicacion.expirar_pendientes import expirar_pendientes
from ariadna.dominio import mensajes
from ariadna.grafo.nodos import crear_nodos

PROCESO = Path(__file__).resolve().parent / "_proceso.py"
TEXTO_VPN = "No puedo conectarme a la VPN desde casa"


def correr(accion: str, carpeta: Path) -> dict:
    resultado = subprocess.run(
        [sys.executable, str(PROCESO), accion, str(carpeta)],
        capture_output=True, text=True, check=False, env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        encoding="utf-8",
    )
    assert resultado.returncode == 0, f"{accion} fallo:\n{resultado.stdout}\n{resultado.stderr}"
    return json.loads(resultado.stdout.strip().splitlines()[-1])


def contar(ruta: Path, sql: str):
    conexion = sqlite3.connect(ruta)
    try:
        return conexion.execute(sql).fetchall()
    finally:
        conexion.close()


@pytest.fixture
def abrir(tmp_path):
    bancos = []

    def _abrir(**kwargs):
        banco = armar_contexto(tmp_path, **kwargs)
        bancos.append(banco)
        return banco

    yield _abrir
    for banco in bancos:
        banco.cerrar()


# --- Dos procesos de verdad


def test_una_pausa_iniciada_en_un_proceso_se_aprueba_en_otro(tmp_path):
    inicio = correr("iniciar", tmp_path)
    assert inicio == {"respuesta": mensajes.espera_aprobacion(), "resultado": "en_aprobacion"}
    # Este (el padre) no ha abierto nada todavia: el hijo ya termino y soltó las bases.
    fin = correr("aprobar", tmp_path)
    assert fin == {"aplicada": True, "resultado": "registrado", "llamadas": 0}  # 0 llamadas a modelos
    assert contar(tmp_path / "mesa.db", "SELECT folio, aprobador, contacto_solicitante FROM tickets") == [
        ("ALFA-TI-2026-000001", "agente_mesa_ti", "persona@alfa.example")
    ]
    assert contar(tmp_path / "mesa.db", "SELECT tipo FROM correos_simulados") == [("aprobacion",)]
    assert contar(tmp_path / "mesa.db", "SELECT tipo FROM avisos_enviados") == [("aprobacion",)]


def test_aprobar_en_un_tercer_proceso_ya_no_cambia_nada(tmp_path):
    correr("iniciar", tmp_path)
    correr("aprobar", tmp_path)
    otra = correr("aprobar", tmp_path)
    assert otra["aplicada"] is False
    assert contar(tmp_path / "mesa.db", "SELECT COUNT(*) FROM tickets") == [(1,)]


# --- Los nodos con efecto se pueden repetir sobre el mismo estado (ADR-0001)


def _estado_en_la_pausa(banco):
    return dict(banco.ctx.grafo.get_state(configuracion_de_hilo("h1")).values)


def test_avisar_aprobador_dos_veces_no_duplica_el_aviso_ni_la_aprobacion(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, TEXTO_VPN)
    estado = _estado_en_la_pausa(banco)
    nodos = crear_nodos(**banco.deps)
    nodos["avisar_aprobador"](estado)
    nodos["avisar_aprobador"](estado)
    assert len(banco.correos()) == 1
    assert banco.consulta("SELECT COUNT(*) FROM aprobaciones") == [(1,)]
    assert banco.consulta("SELECT COUNT(*) FROM avisos_enviados") == [(1,)]


def test_registrar_dos_veces_sobre_el_mismo_estado_da_el_mismo_ticket(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, TEXTO_VPN)
    estado = _estado_en_la_pausa(banco) | {
        "decision": "aprobado", "aprobador_rol": "agente_mesa_ti", "decidido_en": "2026-12-02T11:00:00-06:00"
    }
    nodos = crear_nodos(**banco.deps)
    primero, segundo = nodos["registrar"](estado), nodos["registrar"](estado)
    assert primero == segundo == {"folio": "ALFA-TI-2026-000001"}
    assert banco.consulta("SELECT COUNT(*) FROM tickets") == [(1,)]
    assert banco.db.ultimo_consecutivo("ALFA", "TI", 2026) == 1  # el segundo no consumio un folio


def test_transferir_dos_veces_no_duplica_correos(abrir):
    banco = abrir()
    enviar(banco, "Hay fuego en la bodega")
    estado = dict(banco.ctx.grafo.get_state(configuracion_de_hilo("h1")).values)
    nodos = crear_nodos(**banco.deps)
    nodos["transferir"](estado)
    nodos["transferir"](estado)
    assert len(banco.correos()) == 1


# --- Un fallo despues de registrar no crea un segundo ticket


def test_un_fallo_en_responder_folio_y_su_reintento_no_crean_un_segundo_ticket(abrir, monkeypatch):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, TEXTO_VPN)
    real = mensajes.aprobado
    intentos = []

    def aprobado_que_falla_una_vez(**kwargs):
        intentos.append(1)
        if len(intentos) == 1:
            raise RuntimeError("fallo simulado al armar la respuesta")
        return real(**kwargs)

    monkeypatch.setattr(mensajes, "aprobado", aprobado_que_falla_una_vez)
    with pytest.raises(RuntimeError, match="fallo simulado"):
        decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    assert banco.consulta("SELECT folio FROM tickets") == [("ALFA-TI-2026-000001",)]  # ya se registro

    banco.ctx.grafo.invoke(None, configuracion_de_hilo("h1"))  # continua desde el nodo que fallo
    assert banco.consulta("SELECT folio FROM tickets") == [("ALFA-TI-2026-000001",)]
    assert banco.db.ultimo_consecutivo("ALFA", "TI", 2026) == 1
    valores = banco.ctx.grafo.get_state(configuracion_de_hilo("h1")).values
    assert valores["resultado"] == "registrado" and "ALFA-TI-2026-000001" in valores["respuesta"]


# --- Un hilo a medias no bloquea a los demas al expirar


def test_un_hilo_a_medias_no_impide_expirar_los_demas(abrir):
    guion = {n: [s[0], s[0]] for n, s in guion_vpn().items()}
    guion["validador"] = [guion["validador"][0], TypeError("error de programacion")]
    banco = abrir(guiones=guion)
    enviar(banco, TEXTO_VPN, id_hilo="h1", id_mensaje="m1")  # llega a la aprobacion
    with pytest.raises(TypeError):
        enviar(banco, TEXTO_VPN, id_hilo="h2", id_mensaje="m2")  # se queda a medias en `validar`
    banco.db.abrir_aprobacion("ALFA", "h2", "2026-12-02T10:00:00-06:00", "2026-12-03T10:00:00-06:00")
    banco.reloj.avanzar(timedelta(hours=25))
    avisos = expirar_pendientes(banco.ctx, banco.reloj.ahora())
    assert [a.id_hilo for a in avisos] == ["h1"]  # h2 (a medias) se omite, h1 expira
