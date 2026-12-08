"""Cuentas (spec 007 §1): hash con scrypt, sembrado idempotente, rotacion de claves y migracion (A15, A16)."""

import re
import sqlite3
import uuid

import pytest

from ariadna.aplicacion.acceso import Acceso, clave_correcta, hash_de_clave, sembrar_cuentas
from ariadna.infraestructura.acceso_db import AccesoDB
from ariadna.infraestructura.esquema import COLUMNAS_NUEVAS, DDL
from ariadna.infraestructura.mesa_db import MesaDB
from ariadna.infraestructura.reloj import RelojFijo

from ayudas_acceso import CLAVES, CORREOS, COSTO_DE_PRUEBA, INICIO, NOMBRES, acceso_de


def _cuentas(acceso):
    filas = acceso.db.conexion.execute(
        "SELECT id, empresa_id, correo, nombre, rol, clave_hash FROM cuentas ORDER BY correo"
    ).fetchall()
    return [tuple(f) for f in filas]


# --- El hash


def test_la_clave_se_guarda_con_scrypt_sal_propia_y_sin_el_texto():
    uno = hash_de_clave("clave-larga-de-prueba", COSTO_DE_PRUEBA)
    otro = hash_de_clave("clave-larga-de-prueba", COSTO_DE_PRUEBA)
    assert uno != otro  # cada hash lleva su sal
    assert re.fullmatch(r"scrypt\$16\$1\$1\$[0-9a-f]+\$[0-9a-f]+", uno)
    assert "clave-larga-de-prueba" not in uno


def test_se_verifica_con_los_parametros_guardados_no_con_los_actuales():
    guardado = hash_de_clave("clave-larga-de-prueba", COSTO_DE_PRUEBA)  # n=16: el costo por omision es otro
    assert clave_correcta("clave-larga-de-prueba", guardado)
    assert not clave_correcta("otra-clave-cualquiera", guardado)


@pytest.mark.parametrize("roto", ["", "texto", "scrypt$16$1$1$zz$zz", "bcrypt$16$1$1$aa$bb", "scrypt$x$1$1$aa$bb"])
def test_un_hash_roto_nunca_valida_y_no_lanza(roto):
    assert clave_correcta("clave-larga-de-prueba", roto) is False


# --- El sembrado (A15)


def test_se_siembran_las_tres_cuentas_sinteticas():
    acceso = acceso_de()
    cuentas = _cuentas(acceso)
    assert [(c[1], c[2], c[3], c[4]) for c in cuentas] == [
        ("ALFA", CORREOS[rol], NOMBRES[rol], rol) for rol in ("usuario", "ti", "supervisor")
    ]
    for cuenta in cuentas:
        assert str(uuid.UUID(cuenta[0])) == cuenta[0]
        assert cuenta[2].endswith("@alfa.example")
        assert cuenta[5].startswith("scrypt$") and all(c not in cuenta[5] for c in CLAVES.values())


def test_sembrar_dos_veces_no_duplica_ni_cambia_las_claves():
    acceso = acceso_de()
    antes = _cuentas(acceso)
    sembrar_cuentas(acceso, CLAVES, empresa_id="ALFA")
    assert _cuentas(acceso) == antes  # ni filas nuevas ni otro hash ni otro id


def test_sembrar_no_imprime_ninguna_clave(capsys):
    acceso_de()
    salida = capsys.readouterr()
    assert salida.out + salida.err == ""


def test_cambiar_la_clave_actualiza_el_hash_y_cierra_solo_las_sesiones_de_esa_cuenta():
    acceso = acceso_de()
    token_ti, _ = acceso.iniciar_sesion(CORREOS["ti"], CLAVES["ti"])
    token_usuario, _ = acceso.iniciar_sesion(CORREOS["usuario"], CLAVES["usuario"])
    nueva = "otra-clave-sintetica-ti-9"
    sembrar_cuentas(acceso, {**CLAVES, "ti": nueva}, empresa_id="ALFA")
    assert acceso.iniciar_sesion(CORREOS["ti"], CLAVES["ti"]) is None
    assert acceso.iniciar_sesion(CORREOS["ti"], nueva) is not None
    assert acceso.sesion(token_ti) is None  # la rotacion invalida lo que estaba abierto
    assert acceso.sesion(token_usuario) is not None
    assert len(_cuentas(acceso)) == 3


def test_si_cambia_la_empresa_del_servidor_las_cuentas_la_siguen():
    acceso = acceso_de()
    ids = [c[0] for c in _cuentas(acceso)]
    sembrar_cuentas(acceso, CLAVES, empresa_id="BETA")
    assert {(c[0], c[1]) for c in _cuentas(acceso)} == {(i, "BETA") for i in ids}


@pytest.mark.parametrize("claves", [{**CLAVES, "ti": "x1y2z3"}, {k: v for k, v in CLAVES.items() if k != "ti"}])
def test_una_clave_corta_o_ausente_no_se_siembra_y_no_se_cita_el_valor(claves):
    acceso = Acceso(AccesoDB(":memory:"), reloj=RelojFijo(INICIO), costo=COSTO_DE_PRUEBA)
    with pytest.raises(ValueError) as problema:
        sembrar_cuentas(acceso, claves, empresa_id="ALFA")
    assert "ti" in str(problema.value) and "x1y2z3" not in str(problema.value)
    assert _cuentas(acceso) == []  # todo o nada: no queda una cuenta a medias


def test_el_correo_es_unico_sin_importar_mayusculas():
    acceso = acceso_de()
    with pytest.raises(sqlite3.IntegrityError):
        acceso.crear_cuenta("ALFA", CORREOS["usuario"].upper(), "Otra Persona", "usuario", "clave-larga-de-prueba")


# --- Abrir de nuevo y migrar (A16)


def test_acceso_db_se_puede_abrir_dos_veces_sin_duplicar_nada(tmp_path):
    ruta = tmp_path / "acceso.db"
    primero = acceso_de(ruta=ruta)
    antes = _cuentas(primero)
    primero.db.cerrar()
    segundo = Acceso(AccesoDB(ruta), reloj=RelojFijo(INICIO), costo=COSTO_DE_PRUEBA)
    assert _cuentas(segundo) == antes
    sembrar_cuentas(segundo, CLAVES, empresa_id="ALFA")
    assert _cuentas(segundo) == antes
    segundo.db.cerrar()


def test_una_mesa_db_de_la_spec_006_se_migra_sin_perder_filas_y_se_puede_reabrir(tmp_path):
    ruta = tmp_path / "mesa.db"
    vieja = sqlite3.connect(ruta)
    vieja.executescript(DDL)
    for tabla, columnas in COLUMNAS_NUEVAS.items():  # lo que dejo la spec 006: todo menos la columna nueva
        for columna in columnas:
            if columna != "aprobador_cuenta_id":
                vieja.execute(f"ALTER TABLE {tabla} ADD COLUMN {columna} TEXT")
    vieja.execute(
        "INSERT INTO aprobaciones (empresa_id, id_hilo, estado, id_solicitud, referencia) "
        "VALUES ('ALFA', 'h1', 'pendiente', 's1', 'PROV-0001')"
    )
    vieja.commit()
    vieja.close()
    for _ in range(2):
        db = MesaDB(ruta, reloj=RelojFijo(INICIO))
        columnas = {fila[1] for fila in db.conexion.execute("PRAGMA table_info(aprobaciones)")}
        assert "aprobador_cuenta_id" in columnas
        assert db.buscar_solicitud("ALFA", "s1")["referencia"] == "PROV-0001"
        db.cerrar()
