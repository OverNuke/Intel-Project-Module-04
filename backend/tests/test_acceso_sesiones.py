"""Sesiones en el servidor (spec 007 §2): inactividad, tope, renovar y cerrar (A2, A8, A9). Sin HTTP."""

from datetime import timedelta

import pytest

from ariadna.aplicacion import acceso as modulo
from ariadna.aplicacion.acceso import AVISO, INACTIVIDAD, TOPE
from ariadna.infraestructura.reloj import RelojFijo

from ayudas_acceso import CLAVES, CORREOS, INICIO, acceso_de


@pytest.fixture
def reloj():
    return RelojFijo(INICIO)


@pytest.fixture
def acceso(reloj):
    return acceso_de(reloj)


def _entrar(acceso, rol="usuario"):
    resultado = acceso.iniciar_sesion(CORREOS[rol], CLAVES[rol])
    assert resultado is not None
    return resultado


def test_los_plazos_son_los_de_la_spec():
    assert (INACTIVIDAD, TOPE, AVISO) == (timedelta(minutes=30), timedelta(hours=8), timedelta(minutes=2))


def test_entrar_da_la_cuenta_y_un_vencimiento_de_30_minutos(acceso):
    token, sesion = _entrar(acceso, "ti")
    assert (sesion.cuenta.correo, sesion.cuenta.rol, sesion.cuenta.empresa_id) == (CORREOS["ti"], "ti", "ALFA")
    assert sesion.expira_en == INICIO + INACTIVIDAD
    assert acceso.sesion(token).cuenta.id == sesion.cuenta.id


def test_el_correo_no_distingue_mayusculas_ni_espacios_alrededor(acceso):
    assert acceso.iniciar_sesion(f"  {CORREOS['usuario'].upper()} ", CLAVES["usuario"]) is not None


def test_la_cookie_no_es_el_id_guardado_y_el_id_es_de_256_bits(acceso):
    token, _ = _entrar(acceso)
    filas = acceso.db.conexion.execute("SELECT * FROM sesiones").fetchall()
    assert len(filas) == 1 and all(token not in str(valor) for valor in filas[0])
    assert len(token) >= 43  # 32 bytes en base64 url-safe
    assert len(_entrar(acceso)[0]) >= 43 and _entrar(acceso)[0] != token


def test_clave_mala_y_correo_inexistente_dan_lo_mismo_y_no_abren_sesion(acceso):
    assert acceso.iniciar_sesion(CORREOS["usuario"], "una-clave-equivocada") is None
    assert acceso.iniciar_sesion("nadie@alfa.example", "una-clave-equivocada") is None
    assert acceso.db.conexion.execute("SELECT COUNT(*) FROM sesiones").fetchone()[0] == 0


def test_con_un_correo_inexistente_tambien_se_hace_una_verificacion_de_hash(acceso, monkeypatch):
    """Si no, la respuesta tardaria menos y delataria que la cuenta no existe (spec 007 §2)."""
    llamadas = []
    real = modulo.clave_correcta
    monkeypatch.setattr(modulo, "clave_correcta", lambda clave, guardado: llamadas.append(1) or real(clave, guardado))
    acceso.iniciar_sesion("nadie@alfa.example", "una-clave-equivocada")
    assert len(llamadas) == 1


def test_sin_actividad_vence_a_los_30_minutos_y_la_fila_se_borra(acceso, reloj):
    token, _ = _entrar(acceso)
    reloj.avanzar(INACTIVIDAD - timedelta(seconds=1))
    assert acceso.sesion(token) is not None
    reloj.avanzar(timedelta(seconds=2))
    assert acceso.sesion(token) is None
    assert acceso.db.conexion.execute("SELECT COUNT(*) FROM sesiones").fetchone()[0] == 0


def test_la_actividad_extiende_la_sesion(acceso, reloj):
    token, _ = _entrar(acceso)
    reloj.avanzar(timedelta(minutes=29))
    acceso.tocar(token)
    reloj.avanzar(timedelta(minutes=29))
    assert acceso.sesion(token) is not None  # 58 minutos desde que entro
    reloj.avanzar(timedelta(minutes=31))
    assert acceso.sesion(token) is None


def test_pasado_el_tope_de_8_horas_vence_aunque_haya_actividad(acceso, reloj):
    token, _ = _entrar(acceso)
    transcurrido = timedelta()
    while transcurrido < TOPE - timedelta(minutes=20):
        reloj.avanzar(timedelta(minutes=20))
        transcurrido += timedelta(minutes=20)
        assert acceso.sesion(token) is not None
        acceso.tocar(token)
    reloj.avanzar(timedelta(minutes=20))
    reloj.avanzar(timedelta(minutes=1))
    assert acceso.sesion(token) is None


def test_renovar_extiende_30_minutos_pero_nunca_mas_alla_del_tope(acceso, reloj):
    token, _ = _entrar(acceso)
    reloj.avanzar(timedelta(minutes=29))
    assert acceso.renovar(token).expira_en == INICIO + timedelta(minutes=59)
    transcurrido = timedelta(minutes=29)
    while transcurrido + timedelta(minutes=20) <= TOPE - timedelta(minutes=10):  # actividad cada 20 minutos
        reloj.avanzar(timedelta(minutes=20))
        transcurrido += timedelta(minutes=20)
        acceso.tocar(token)
    assert TOPE - transcurrido < INACTIVIDAD  # a menos de 30 minutos del tope
    assert acceso.renovar(token).expira_en == INICIO + TOPE  # renovar no pasa del tope


def test_renovar_una_sesion_vencida_o_desconocida_no_la_revive(acceso, reloj):
    token, _ = _entrar(acceso)
    reloj.avanzar(INACTIVIDAD + timedelta(seconds=1))
    assert acceso.renovar(token) is None and acceso.sesion(token) is None
    assert acceso.renovar("no-existe") is None


def test_cerrar_borra_la_fila_y_la_cookie_vieja_ya_no_sirve(acceso):
    token, _ = _entrar(acceso)
    acceso.cerrar(token)
    assert acceso.sesion(token) is None
    assert acceso.db.conexion.execute("SELECT COUNT(*) FROM sesiones").fetchone()[0] == 0
    acceso.cerrar(token)  # repetirlo es inocuo
    acceso.cerrar("no-existe")


@pytest.mark.parametrize("basura", [None, "", " ", "x" * 10000, "a\x00b", "no-existe"])
def test_una_cookie_inventada_no_abre_nada_ni_lanza(acceso, basura):
    assert acceso.sesion(basura) is None
