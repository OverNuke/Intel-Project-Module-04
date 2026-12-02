"""P-16 y BR-9 (criterio 20): un valor que solo existe en el original no sobrevive en ningun lado."""

import sqlite3

import pytest
from ayudas import CAMPOS_VPN, armar_contexto, buscar_marcador, enviar, escanear_base, guion_vpn

from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion

M = "ZXQ7731marcador"
PREGUNTA = "¿Desde cuándo no puedes conectarte a la VPN?"
CITA = "el cliente podría irse con la competencia"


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


# --- El escaner tiene que poder fallar (si no, los negativos no demuestran nada)


def test_el_escaner_encuentra_el_marcador_en_una_base_de_control(tmp_path):
    ruta = tmp_path / "control.db"
    conexion = sqlite3.connect(ruta)
    conexion.execute("CREATE TABLE t (a TEXT, b TEXT)")
    conexion.execute("INSERT INTO t VALUES ('x', ?)", (f"hola {M} adios",))
    conexion.commit()
    conexion.close()
    sitios = escanear_base(ruta, M)
    assert "celda:control.db:t" in sitios and "bytes:control.db" in sitios


def test_el_escaner_no_inventa_hallazgos_en_una_base_limpia(tmp_path):
    ruta = tmp_path / "limpia.db"
    conexion = sqlite3.connect(ruta)
    conexion.execute("CREATE TABLE t (a TEXT)")
    conexion.execute("INSERT INTO t VALUES ('nada que ver')")
    conexion.commit()
    conexion.close()
    assert escanear_base(ruta, M) == []


def test_el_control_con_texto_normal_si_lo_ve_en_el_estado(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, f"el equipo {M} no enciende")  # no es un dato personal: el Guardian no lo oculta
    sitios = buscar_marcador(banco, M)
    assert any(s.startswith("estado:") for s in sitios), sitios
    assert any(s.startswith("historial:") for s in sitios)
    assert any(s.startswith("entradas:") for s in sitios)
    assert any(s.startswith("bytes:estado.db") for s in sitios)


# --- Lo que el Guardian oculta no llega a ningun lado


def test_emergencia_con_clave_en_el_mensaje(abrir):
    banco = abrir()
    respuesta = enviar(banco, f"mi contraseña es {M} y hay fuego en la bodega")
    assert respuesta.resultado == "transferido" and len(banco.correos()) == 1  # el recorrido ocurrio
    assert buscar_marcador(banco, M) == []


def test_vpn_completa_con_la_clave_dentro_de_la_respuesta_a_una_pregunta(abrir):
    sin_fecha = {**CAMPOS_VPN, "desde_cuando": None}
    guion = guion_vpn()
    guion["validador"] = [
        {"categoria_candidata": "Red y VPN", "campos": sin_fecha, "faltantes": ["desde_cuando"],
         "pregunta": PREGUNTA},
        {"categoria_candidata": "Red y VPN", "campos": CAMPOS_VPN, "faltantes": [], "pregunta": None},
    ]
    guion["clasificador"] = guion["clasificador"] * 2
    banco = abrir(guiones=guion)
    enviar(banco, "No puedo conectarme a la VPN desde casa", id_mensaje="m1")
    segunda = enviar(banco, f"desde ayer, mi contraseña es {M}", id_mensaje="m2")
    assert segunda.resultado == "en_aprobacion"
    decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    assert banco.consulta("SELECT folio FROM tickets") == [("ALFA-TI-2026-000001",)]  # llego al ticket
    assert banco.llamadas("validador") == (2, 0)  # el modelo si vio la respuesta, ya enmascarada
    assert "[CLAVE]" in banco.principal["validador"].entradas[1]
    assert buscar_marcador(banco, M) == []


def test_escalamiento_por_senal_con_la_clave_en_el_mensaje(abrir):
    banco = abrir(guiones={"enrutador": [{
        "ruta": "incidente", "area": "TI",
        "escalamiento": {"tipo": "perdida", "criterio": "ESC-P3", "evidencia": CITA},
    }]})
    respuesta = enviar(banco, f"{CITA}; mi contraseña es {M}")
    assert respuesta.resultado == "transferido" and banco.correos()[0]["tipo"] == "perdida"
    assert buscar_marcador(banco, M) == []


def test_el_contacto_vive_en_su_tabla_y_no_en_el_estado(abrir):
    banco = abrir(guiones=guion_vpn())
    enviar(banco, "No puedo conectarme a la VPN desde casa", contacto="persona@alfa.example")
    sitios = buscar_marcador(banco, "persona@alfa.example")
    assert not any(s.startswith(("estado:", "historial:", "entradas:")) for s in sitios), sitios
    assert "celda:mesa.db:contactos" in sitios
