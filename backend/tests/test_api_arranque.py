"""Un solo servidor y arranque (spec 006 §9 y §10): frontend compilado, cabeceras, variables y modos de agentes."""

import pytest
from fastapi.testclient import TestClient

from ariadna.api import crear_app
from ariadna.composicion import ConfiguracionDeEntorno

from ayudas import armar_contexto, guion_vpn
from ayudas_acceso import CLAVES, COSTO_DE_PRUEBA
from ayudas_api import SOLICITUDES, app_de, iniciar_sesion, mensaje, nuevo_id

ENTORNO = {
    "ARIADNA_CLAVE_USUARIO": CLAVES["usuario"], "ARIADNA_CLAVE_TI": CLAVES["ti"],
    "ARIADNA_CLAVE_SUPERVISOR": CLAVES["supervisor"],
}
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
def test_las_paginas_de_la_mesa_entregan_el_indice_sin_credenciales(cliente, ruta):
    """Spec 007 §6: ya no hay HTTP Basic. El frontend decide con `GET /api/sesion`; la API protege los datos."""
    respuesta = cliente.get(ruta)
    assert (respuesta.status_code, respuesta.text) == (200, INDICE)
    assert "www-authenticate" not in respuesta.headers


def test_los_archivos_compilados_salen_con_su_tipo(cliente):
    respuesta = cliente.get("/assets/app-abc.js")
    assert respuesta.text == "console.log(1)"
    assert respuesta.headers["content-type"].startswith("text/javascript")


@pytest.mark.parametrize("ruta", ["/acceso", "/inicio", "/tickets/abc", "/otra", "/ruta/que/no/existe", "/%00"])
def test_una_direccion_de_pagina_desconocida_entrega_el_indice_para_que_el_frontend_muestre_su_404(cliente, ruta):
    """ODD frontend-prototipo-completo, D-1 (A): el enrutador del navegador decide; el servidor no confirma rutas."""
    respuesta = cliente.get(ruta)
    assert (respuesta.status_code, respuesta.text) == (200, INDICE)
    assert respuesta.headers["content-type"].startswith("text/html")


@pytest.mark.parametrize("ruta", ["/assets/no-existe.js", "/assets", "/assets/otra/cosa", "/no-existe.png", "/x/y.css"])
def test_lo_que_no_existe_es_404(cliente, ruta):
    respuesta = cliente.get(ruta)
    assert (respuesta.status_code, respuesta.json()) == (404, {"error": "no_existe"})


@pytest.mark.parametrize("ruta", ["/api", "/api/", "/api/nada", "/api/hilos"])
def test_api_sin_sesion_es_401_aunque_la_ruta_no_exista_y_nunca_cae_al_indice(cliente, ruta):
    respuesta = cliente.get(ruta)  # spec 007 (precision 6): no se confirma que ruta existe
    assert (respuesta.status_code, respuesta.json()) == (401, {"error": "sin_sesion"})


@pytest.mark.parametrize("ruta", ["/api", "/api/", "/api/nada"])
def test_api_con_sesion_lo_que_no_existe_es_404_y_nunca_cae_al_indice(cliente, ruta):
    iniciar_sesion(cliente)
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
        assert abierto.get("/mesa/solicitudes").status_code == 404  # sin frontend compilado no hay paginas


# --- La fabrica `crear_app`


def _arrancar(tmp_path, entorno, **opciones):
    lineas: list[str] = []
    opciones.setdefault("costo_de_clave", COSTO_DE_PRUEBA)  # aqui no se prueba la dureza del hash
    app = crear_app(entorno, carpeta=tmp_path / "datos", escribir=lineas.append, **opciones)
    return app, "\n".join(lineas)


def test_con_agentes_simulados_avisa_y_el_recorrido_completo_funciona(tmp_path):
    entorno = {**ENTORNO, "ARIADNA_AGENTES": "simulados", "ARIADNA_CONTACTO_SOLICITANTE": "otro@alfa.example"}
    app, informe = _arrancar(tmp_path, entorno, dist=tmp_path / "no-hay")
    assert "AVISO" in informe and "simulados" in informe
    assert "frontend/dist no existe" in informe
    assert all(clave not in informe for clave in CLAVES.values())
    with TestClient(app) as cliente:
        assert cliente.get("/api/salud").json() == {"estado": "ok", "agentes": "simulados"}
        iniciar_sesion(cliente)
        for _ in range(3):  # los dobles no se agotan
            assert mensaje(cliente, nuevo_id()).json()["estado"] == "en_revision"
        pendiente = cliente.get(SOLICITUDES).json()[0]
        aprobado = cliente.post(f"{SOLICITUDES}/{pendiente['id']}/aprobar").json()
        assert aprobado["tipo"] == "aprobada"
    assert (tmp_path / "datos" / "mesa.db").exists()


def test_sin_claves_no_arranca_ni_abre_nada(tmp_path):
    with pytest.raises(ConfiguracionDeEntorno, match="ARIADNA_CLAVE_USUARIO"):
        _arrancar(tmp_path, {"ARIADNA_AGENTES": "simulados"})
    assert not (tmp_path / "datos").exists()


def test_un_modo_de_agentes_desconocido_no_arranca(tmp_path):
    with pytest.raises(ConfiguracionDeEntorno, match="ARIADNA_AGENTES"):
        _arrancar(tmp_path, {**ENTORNO, "ARIADNA_AGENTES": "otro"})


def test_por_omision_usa_gemini(tmp_path):
    """Sin las variables de Gemini, `crear_aplicacion` las pide: la prueba de que no cayo en simulados."""
    with pytest.raises(ConfiguracionDeEntorno, match="GOOGLE_API_KEY"):
        _arrancar(tmp_path, ENTORNO)
