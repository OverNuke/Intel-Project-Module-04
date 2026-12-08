"""Las claves iniciales llegan por entorno (spec 007 §1, plan P-3 y P-4): `leer_claves` y `crear_app`."""

import pytest
from fastapi.testclient import TestClient

from ariadna.api import crear_app
from ariadna.api.acceso import leer_claves
from ariadna.aplicacion.acceso import ParametrosScrypt
from ariadna.composicion import ConfiguracionDeEntorno

from ayudas_acceso import CLAVES, COOKIE, CORREOS, COSTO_DE_PRUEBA, credenciales
from ayudas_api import mensaje, nuevo_id

VARIABLES = {
    "usuario": "ARIADNA_CLAVE_USUARIO", "ti": "ARIADNA_CLAVE_TI", "supervisor": "ARIADNA_CLAVE_SUPERVISOR",
}
ENTORNO = {VARIABLES[rol]: clave for rol, clave in CLAVES.items()} | {"ARIADNA_AGENTES": "simulados"}


def test_leer_claves_devuelve_una_por_rol():
    assert leer_claves(ENTORNO) == CLAVES


@pytest.mark.parametrize("rol", list(VARIABLES))
@pytest.mark.parametrize("valor", [None, "", "   ", "corta-12345"])
def test_una_clave_ausente_o_corta_se_rechaza_nombrando_la_variable_y_no_el_valor(rol, valor):
    entorno = {k: v for k, v in ENTORNO.items() if k != VARIABLES[rol]}
    if valor is not None:
        entorno[VARIABLES[rol]] = valor
    with pytest.raises(ConfiguracionDeEntorno) as problema:
        leer_claves(entorno)
    mensaje_de_error = str(problema.value)
    assert VARIABLES[rol] in mensaje_de_error
    assert all(v not in mensaje_de_error for v in (*CLAVES.values(), "corta-12345"))


def test_las_variables_de_basic_ya_no_se_leen():
    assert leer_claves({**ENTORNO, "MESA_APROBADOR_USUARIO": "x", "MESA_APROBADOR_CLAVE": "y" * 20}) == CLAVES


# --- crear_app


def _arrancar(tmp_path, entorno, **opciones):
    lineas: list[str] = []
    app = crear_app(entorno, carpeta=tmp_path / "datos", escribir=lineas.append, dist=tmp_path / "no-hay",
                    costo_de_clave=COSTO_DE_PRUEBA, **opciones)
    return app, "\n".join(lineas)


def test_sin_claves_no_arranca_ni_abre_nada(tmp_path):
    with pytest.raises(ConfiguracionDeEntorno, match="ARIADNA_CLAVE_USUARIO"):
        _arrancar(tmp_path, {"ARIADNA_AGENTES": "simulados"})
    assert not (tmp_path / "datos").exists()


def test_arranca_siembra_las_cuentas_y_el_recorrido_completo_funciona(tmp_path):
    app, informe = _arrancar(tmp_path, {**ENTORNO, "ARIADNA_CONTACTO_SOLICITANTE": "otro@alfa.example"})
    assert all(clave not in informe for clave in CLAVES.values())
    with TestClient(app) as ana, TestClient(app) as ti:
        assert ana.post("/api/sesion", json=credenciales("usuario")).status_code == 200
        assert ti.post("/api/sesion", json=credenciales("ti")).status_code == 200
        assert mensaje(ana, nuevo_id()).json()["estado"] == "en_revision"
        pendiente = ti.get("/api/mesa/solicitudes").json()[0]
        assert ti.post(f"/api/mesa/solicitudes/{pendiente['id']}/aprobar").json()["tipo"] == "aprobada"
    assert (tmp_path / "datos" / "mesa.db").exists() and (tmp_path / "datos" / "acceso.db").exists()


def test_al_reiniciar_con_otra_clave_la_vieja_ya_no_entra_y_las_sesiones_se_cierran(tmp_path):
    app, _ = _arrancar(tmp_path, ENTORNO)
    with TestClient(app) as cliente:
        assert cliente.post("/api/sesion", json=credenciales("ti")).status_code == 200
        vieja = cliente.cookies[COOKIE]
    nueva = "clave-ti-rotada-sintetica-1"
    app2, _ = _arrancar(tmp_path, {**ENTORNO, VARIABLES["ti"]: nueva})
    with TestClient(app2) as cliente:
        cliente.cookies.set(COOKIE, vieja)
        assert cliente.get("/api/sesion").json() == {"error": "sin_sesion"}
        assert cliente.post("/api/sesion", json=credenciales("ti")).status_code == 401
        assert cliente.post("/api/sesion", json={"correo": CORREOS["ti"], "clave": nueva}).status_code == 200


def test_el_costo_por_omision_es_el_de_la_spec():
    from ariadna.aplicacion.acceso import ParametrosScrypt as P

    assert (P().n, P().r, P().p) == (2**15, 8, 1) and ParametrosScrypt is P
