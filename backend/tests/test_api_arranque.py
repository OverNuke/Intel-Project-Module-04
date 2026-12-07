"""Un solo servidor y arranque (spec 006 §9 y §10): frontend compilado, cabeceras, variables y modos de agentes."""

import pytest
from fastapi.testclient import TestClient

from ariadna.api import crear_app
from ariadna.composicion import ConfiguracionDeEntorno

from ayudas import armar_contexto, guion_vpn
from ayudas_api import CLAVE, SOLICITUDES, USUARIO, app_de, basic, mensaje, nuevo_id

ENTORNO = {"MESA_APROBADOR_USUARIO": USUARIO, "MESA_APROBADOR_CLAVE": CLAVE}
INDICE = "<!doctype html><title>indice de prueba</title>"


@pytest.fixture
def banco(tmp_path):
    armado = armar_contexto(tmp_path, guiones=guion_vpn())
    yield armado
    armado.cerrar()


@pytest.fixture
def dist(tmp_path):
    carpeta = tmp_path / "dist"
    (carpeta / "assets").mkdir(parents=True)
    (carpeta / "index.html").write_text(INDICE, encoding="utf-8")
    (carpeta / "assets" / "app-abc.js").write_text("console.log(1)", encoding="utf-8")
    (tmp_path / "secreto.txt").write_text("NO-DEBE-SALIR", encoding="utf-8")
    return carpeta


@pytest.fixture
def cliente(banco, dist):
    with TestClient(app_de(banco, dist=dist)) as abierto:
        yield abierto


@pytest.mark.parametrize("ruta", ["/", "/chat/lo-que-sea", "/chat"])
def test_las_paginas_abiertas_devuelven_el_indice(cliente, ruta):
    respuesta = cliente.get(ruta)
    assert (respuesta.status_code, respuesta.text) == (200, INDICE)
    assert respuesta.headers["content-type"].startswith("text/html")


@pytest.mark.parametrize("ruta", ["/mesa", "/mesa/solicitudes", "/mesa/solicitudes/x/resultado"])
def test_las_paginas_de_la_mesa_piden_credenciales(cliente, ruta):
    sin = cliente.get(ruta)
    assert sin.status_code == 401 and "indice" not in sin.text
    assert sin.headers["www-authenticate"].startswith("Basic")
    assert cliente.get(ruta, headers=basic()).text == INDICE


def test_los_archivos_compilados_salen_con_su_tipo(cliente):
    respuesta = cliente.get("/assets/app-abc.js")
    assert respuesta.text == "console.log(1)"
    assert respuesta.headers["content-type"].startswith("text/javascript")


@pytest.mark.parametrize(
    "ruta", ["/api", "/api/", "/api/nada", "/api/hilos", "/otra", "/assets/no-existe.js", "/assets"]
)
def test_lo_que_no_existe_es_404_y_api_nunca_cae_al_indice(cliente, ruta):
    respuesta = cliente.get(ruta)
    assert (respuesta.status_code, respuesta.json()) == (404, {"error": "no_existe"})


@pytest.mark.parametrize(
    "ruta",
    ["/..%2fsecreto.txt", "/assets/..%2f..%2fsecreto.txt", "/%2e%2e/secreto.txt", "/..%5csecreto.txt",
     "/assets/%2e%2e%5c%2e%2e%5csecreto.txt", "//secreto.txt", "/%00", "/chat/..%2f..%2fsecreto.txt"],
)
def test_no_hay_recorridos_de_directorio(cliente, ruta):
    assert "NO-DEBE-SALIR" not in cliente.get(ruta).text


def test_todas_las_respuestas_llevan_las_cabeceras_basicas(cliente):
    for respuesta in (cliente.get("/"), cliente.get("/api/salud"), cliente.get("/mesa"), cliente.get("/api/nada")):
        assert respuesta.headers["x-content-type-options"] == "nosniff"
        assert respuesta.headers["referrer-policy"] == "no-referrer"
        assert respuesta.headers["x-frame-options"] == "DENY"
        assert "default-src 'self'" in respuesta.headers["content-security-policy"]


def test_sin_dist_solo_hay_api(banco):
    with TestClient(app_de(banco, dist=None)) as abierto:
        assert abierto.get("/api/salud").status_code == 200
        assert abierto.get("/").status_code == 404
        assert abierto.get("/mesa/solicitudes").status_code == 401


# --- La fabrica `crear_app`


def _arrancar(tmp_path, entorno, **opciones):
    lineas: list[str] = []
    app = crear_app(entorno, carpeta=tmp_path / "datos", escribir=lineas.append, **opciones)
    return app, "\n".join(lineas)


def test_con_agentes_simulados_avisa_y_el_recorrido_completo_funciona(tmp_path):
    entorno = {**ENTORNO, "ARIADNA_AGENTES": "simulados", "ARIADNA_CONTACTO_SOLICITANTE": "otro@alfa.example"}
    app, informe = _arrancar(tmp_path, entorno, dist=tmp_path / "no-hay")
    assert "AVISO" in informe and "simulados" in informe
    assert "frontend/dist no existe" in informe
    assert CLAVE not in informe
    with TestClient(app) as cliente:
        assert cliente.get("/api/salud").json() == {"estado": "ok", "agentes": "simulados"}
        for _ in range(3):  # los dobles no se agotan
            assert mensaje(cliente, nuevo_id()).json()["estado"] == "en_revision"
        pendiente = cliente.get(SOLICITUDES, headers=basic()).json()[0]
        aprobado = cliente.post(f"{SOLICITUDES}/{pendiente['id']}/aprobar", headers=basic()).json()
        assert aprobado["tipo"] == "aprobada"
    assert (tmp_path / "datos" / "mesa.db").exists()


def test_sin_credenciales_no_arranca_ni_abre_nada(tmp_path):
    with pytest.raises(ConfiguracionDeEntorno, match="MESA_APROBADOR_USUARIO"):
        _arrancar(tmp_path, {"ARIADNA_AGENTES": "simulados"})
    assert not (tmp_path / "datos").exists()


def test_un_modo_de_agentes_desconocido_no_arranca(tmp_path):
    with pytest.raises(ConfiguracionDeEntorno, match="ARIADNA_AGENTES"):
        _arrancar(tmp_path, {**ENTORNO, "ARIADNA_AGENTES": "otro"})


def test_por_omision_usa_gemini(tmp_path):
    """Sin las variables de Gemini, `crear_aplicacion` las pide: la prueba de que no cayo en simulados."""
    with pytest.raises(ConfiguracionDeEntorno, match="GOOGLE_API_KEY"):
        _arrancar(tmp_path, ENTORNO)
