"""Composicion real (ODD consola-y-composicion): lo que `crear_aplicacion` arma a partir del entorno.

Sin red y sin llamadas a Gemini. La comprobacion de `mesa` se prueba con un cliente falso; una sola prueba
levanta el servidor `mesa` por stdio (proceso hijo local) para ver el recorrido completo.
Los tokens, llaves y direcciones de aqui son sinteticos.
"""

import asyncio

import pytest
from ayudas import AGENTES

from ariadna.agentes.simulados import AgenteSimulado
from ariadna.composicion import (
    NO_DEMOSTRADA,
    ConfiguracionDeEntorno,
    avisos_de_entorno,
    crear_aplicacion,
    elegir_mesa,
)
from ariadna.grafo.puertos import Agentes, ConjuntoAgentes
from ariadna.infraestructura.festivos_con_reintentos import FestivosConReintentos
from ariadna.infraestructura.festivos_nager import FestivosNager
from ariadna.infraestructura.notificador_simulado import NotificadorSimulado
from ariadna.infraestructura.reloj import RelojSistema

TOKEN = "token-sintetico-mesa-0042"
LLAVE = "llave-sintetica-gemini-0042"
MODELOS = {
    "ARIADNA_MODELO_PRINCIPAL": "modelo-p", "ARIADNA_MODELO_RESPALDO": "modelo-s", "ARIADNA_MODELO_REDACTOR": "modelo-r",
}
ENTORNO = {"GOOGLE_API_KEY": LLAVE, **MODELOS}
HTTP = {"MESA_TRANSPORT": "http", "MESA_URL": "http://127.0.0.1:8000/mcp", "MESA_TOKEN": TOKEN}


def cliente_que(herramientas=("consultar_catalogo",), falla=None):
    class Cliente:
        usados: list = []

        def __init__(self, configuracion):
            self.transporte = configuracion.transporte
            Cliente.usados.append(self.transporte)

        async def __aenter__(self):
            if falla is not None and self.transporte == "http":  # el servidor HTTP cae; el local sigue sirviendo
                raise falla
            return self

        async def __aexit__(self, *args):
            return None

        async def herramientas(self):
            return list(herramientas)

    return Cliente


# --- Que servidor `mesa` se usa, y que se puede afirmar


def test_http_con_url_y_token_que_responde_lista_solo_consultar_catalogo():
    cliente = cliente_que()
    eleccion = elegir_mesa(HTTP, empresa_id="ALFA", cliente=cliente)
    assert eleccion.configuracion.transporte == "http" and eleccion.en_linea is True
    assert cliente.usados == ["http"]
    texto = "\n".join(eleccion.lineas)
    assert "consultar_catalogo" in texto and NO_DEMOSTRADA not in texto


def test_http_que_no_responde_cae_a_stdio_y_lo_dice_en_una_linea_visible():
    cliente = cliente_que(falla=ConnectionError("rechazada"))
    eleccion = elegir_mesa(HTTP, empresa_id="ALFA", cliente=cliente)
    assert (eleccion.configuracion.transporte, eleccion.configuracion.empresa_id) == ("stdio", "ALFA")
    assert eleccion.en_linea is False
    assert NO_DEMOSTRADA in eleccion.lineas
    assert "no respondió" in " ".join(eleccion.lineas)
    assert cliente.usados[0] == "http"


def test_sin_mesa_url_usa_stdio_sin_intentar_http():
    cliente = cliente_que()
    eleccion = elegir_mesa({"MESA_TRANSPORT": "http", "MESA_TOKEN": TOKEN}, empresa_id="ALFA", cliente=cliente)
    assert eleccion.configuracion.transporte == "stdio" and cliente.usados == ["stdio"]
    assert NO_DEMOSTRADA in eleccion.lineas and "MESA_URL" in " ".join(eleccion.lineas)


def test_http_sin_token_usa_stdio_y_nombra_la_variable_que_falta():
    eleccion = elegir_mesa({"MESA_TRANSPORT": "http", "MESA_URL": HTTP["MESA_URL"]}, empresa_id="ALFA", cliente=cliente_que())
    assert eleccion.configuracion.transporte == "stdio" and "MESA_TOKEN" in " ".join(eleccion.lineas)


def test_stdio_explicito_tambien_comprueba_las_herramientas_y_no_demuestra_la_integracion_en_linea():
    eleccion = elegir_mesa({"MESA_TRANSPORT": "stdio"}, empresa_id="ALFA", cliente=cliente_que())
    assert eleccion.configuracion.transporte == "stdio" and NO_DEMOSTRADA in eleccion.lineas


def test_si_el_servidor_ofrece_otras_herramientas_es_un_error_y_no_un_fallback():
    cliente = cliente_que(herramientas=("consultar_catalogo", "registrar_ticket"))
    with pytest.raises(ConfiguracionDeEntorno, match="registrar_ticket"):
        elegir_mesa(HTTP, empresa_id="ALFA", cliente=cliente)


def test_el_token_no_aparece_en_ninguna_linea_ni_en_el_error():
    for cliente in (cliente_que(), cliente_que(falla=ConnectionError(TOKEN))):
        assert TOKEN not in "\n".join(elegir_mesa(HTTP, empresa_id="ALFA", cliente=cliente).lineas)
    with pytest.raises(ConfiguracionDeEntorno) as error:
        elegir_mesa(HTTP, empresa_id="ALFA", cliente=cliente_que(herramientas=("otra",)))
    assert TOKEN not in str(error.value)


# --- Espera por `mesa` (MESA_ESPERA) y el error cuando fallan los dos caminos (ODD despliegue-app)


def cliente_lento(demora):
    """HTTP tarda `demora` segundos en conectar (un arranque en frio de `mesa`); el local responde al instante."""

    class Cliente:
        usados: list = []

        def __init__(self, configuracion):
            self.transporte = configuracion.transporte
            Cliente.usados.append(self.transporte)

        async def __aenter__(self):
            if self.transporte == "http":
                await asyncio.sleep(demora)
            return self

        async def __aexit__(self, *args):
            return None

        async def herramientas(self):
            return ["consultar_catalogo"]

    return Cliente


def cliente_que_falla(*, http, stdio):
    class Cliente:
        def __init__(self, configuracion):
            self.transporte = configuracion.transporte

        async def __aenter__(self):
            raise http if self.transporte == "http" else stdio

        async def __aexit__(self, *args):
            return None

    return Cliente


def test_una_espera_larga_deja_que_mesa_arranque_en_frio_sin_caer_a_stdio():
    cliente = cliente_lento(0.3)
    eleccion = elegir_mesa({**HTTP, "MESA_ESPERA": "5"}, empresa_id="ALFA", cliente=cliente)
    assert eleccion.configuracion.transporte == "http" and eleccion.en_linea is True
    assert cliente.usados == ["http"]


def test_una_espera_corta_cae_a_stdio_y_el_aviso_dice_cuanto_espero_y_que_variable_la_cambia():
    eleccion = elegir_mesa({**HTTP, "MESA_ESPERA": "0.05"}, empresa_id="ALFA", cliente=cliente_lento(0.5))
    assert eleccion.configuracion.transporte == "stdio" and eleccion.en_linea is False
    texto = " ".join(eleccion.lineas)
    assert "no respondió" in texto and "0.05 s" in texto and "MESA_ESPERA" in texto


def test_mesa_espera_vacia_usa_la_espera_de_siempre():
    eleccion = elegir_mesa({**HTTP, "MESA_ESPERA": "  "}, empresa_id="ALFA", cliente=cliente_que())
    assert eleccion.configuracion.transporte == "http" and eleccion.en_linea is True


@pytest.mark.parametrize("valor", ["no-es-numero", "0", "-3", "nan", "inf", "1e999"])
def test_mesa_espera_invalida_es_un_error_que_nombra_la_variable_y_no_su_valor(valor):
    with pytest.raises(ConfiguracionDeEntorno, match="MESA_ESPERA") as error:
        elegir_mesa({**HTTP, "MESA_ESPERA": valor}, empresa_id="ALFA", cliente=cliente_que())
    assert valor not in str(error.value)


def test_si_fallan_http_y_stdio_el_error_dice_por_que_fallo_http_sin_el_token():
    cliente = cliente_que_falla(http=ConnectionError(TOKEN), stdio=RuntimeError("local"))
    with pytest.raises(ConfiguracionDeEntorno) as error:
        elegir_mesa(HTTP, empresa_id="ALFA", cliente=cliente)
    mensaje = str(error.value)
    assert "mesa por stdio local no responde (RuntimeError)" in mensaje  # lo que ya decia
    assert "antes" in mensaje and "no respondió" in mensaje and "ConnectionError" in mensaje
    assert TOKEN not in mensaje


def test_si_falta_mesa_url_y_stdio_falla_el_error_conserva_ese_motivo():
    cliente = cliente_que_falla(http=ConnectionError("x"), stdio=RuntimeError("local"))
    with pytest.raises(ConfiguracionDeEntorno) as error:
        elegir_mesa({"MESA_TRANSPORT": "http", "MESA_TOKEN": TOKEN}, empresa_id="ALFA", cliente=cliente)
    assert "stdio local no responde (RuntimeError)" in str(error.value) and "MESA_URL" in str(error.value)


def test_con_stdio_explicito_que_falla_el_error_no_inventa_un_motivo_de_http():
    cliente = cliente_que_falla(http=ConnectionError("x"), stdio=RuntimeError("local"))
    with pytest.raises(ConfiguracionDeEntorno) as error:
        elegir_mesa({"MESA_TRANSPORT": "stdio"}, empresa_id="ALFA", cliente=cliente)
    assert str(error.value) == "mesa por stdio local no responde (RuntimeError)"


@pytest.mark.parametrize(
    ("url", "hay_aviso"),
    [
        ("http://mesa.ejemplo.invalid/mcp", True),
        ("http://10.0.0.5:8000/mcp", True),
        ("http://127.0.0.1:8000/mcp", False),
        ("http://localhost:8000/mcp", False),
        ("https://mesa.ejemplo.invalid/mcp", False),
    ],
)
def test_una_url_http_que_no_es_local_avisa_que_el_token_viaja_en_claro(url, hay_aviso):
    avisos = avisos_de_entorno({"MESA_TRANSPORT": "http", "MESA_URL": url, "MESA_TOKEN": TOKEN})
    assert any("https://" in a for a in avisos) is hay_aviso
    assert TOKEN not in "\n".join(avisos)


def test_langsmith_activo_se_avisa():
    assert any("LANGSMITH" in a for a in avisos_de_entorno({"LANGSMITH_TRACING": "true"}))
    assert avisos_de_entorno({"LANGSMITH_TRACING": "false"}) == []


# --- La aplicacion completa


def conjunto_falso():
    def agentes(sufijo):
        return Agentes(**{n: AgenteSimulado(f"{n}-{sufijo}", []) for n in AGENTES})

    return ConjuntoAgentes(agentes("p"), agentes("r"))


def test_faltan_variables_y_el_error_las_nombra_todas_sin_valores(tmp_path):
    with pytest.raises(ConfiguracionDeEntorno) as error:
        crear_aplicacion({}, tmp_path)
    mensaje = str(error.value)
    for nombre in ("GOOGLE_API_KEY", *MODELOS):
        assert nombre in mensaje


def test_con_valores_parciales_solo_nombra_lo_que_falta_y_no_imprime_lo_que_hay(tmp_path):
    with pytest.raises(ConfiguracionDeEntorno) as error:
        crear_aplicacion({"GOOGLE_API_KEY": LLAVE, "ARIADNA_MODELO_PRINCIPAL": "modelo-p"}, tmp_path)
    mensaje = str(error.value)
    assert "ARIADNA_MODELO_RESPALDO" in mensaje and "ARIADNA_MODELO_REDACTOR" in mensaje
    assert "GOOGLE_API_KEY" not in mensaje and LLAVE not in mensaje and "modelo-p" not in mensaje


def test_ensambla_los_servicios_reales_de_la_empresa_alfa(tmp_path):
    app = crear_aplicacion({}, tmp_path, agentes=conjunto_falso())
    try:
        assert app.ctx.config.empresa_id == "ALFA"
        assert isinstance(app.ctx.reloj, RelojSistema) and app.ctx.reloj.ahora().tzinfo is not None
        assert isinstance(app.notificador, NotificadorSimulado)  # limite declarado: el correo es simulado
        assert isinstance(app.festivos, FestivosConReintentos) and isinstance(app.festivos._proveedor, FestivosNager)
        assert (tmp_path / "mesa.db").exists() and (tmp_path / "estado.db").exists()
        assert any("simulado" in linea.lower() for linea in app.informe)  # el limite se dice al arrancar
    finally:
        app.cerrar()


def test_agentes_festivos_y_reloj_inyectados_reemplazan_a_los_reales(tmp_path):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from ariadna.infraestructura.festivos_simulados import FestivosSimulados
    from ariadna.infraestructura.reloj import RelojFijo

    reloj = RelojFijo(datetime(2026, 12, 2, 10, 0, tzinfo=ZoneInfo("America/Mexico_City")))
    festivos = FestivosSimulados([])
    app = crear_aplicacion({}, tmp_path, agentes=conjunto_falso(), festivos=festivos, reloj=reloj)
    try:
        assert app.ctx.reloj is reloj and app.festivos is festivos
    finally:
        app.cerrar()


def test_recorrido_completo_con_agentes_de_gemini_construidos_sin_llamarlos_y_mesa_por_stdio(tmp_path):
    # Construye los 8 agentes reales con una llave FALSA (el objeto no sale a la red al crearse) y levanta
    # el servidor `mesa` local. No hay ninguna llamada a Gemini.
    app = crear_aplicacion(ENTORNO, tmp_path)
    try:
        assert NO_DEMOSTRADA in app.informe
        assert any("consultar_catalogo" in linea for linea in app.informe)
        principal, respaldo = app.agentes.principal, app.agentes.respaldo
        assert principal.redactor.sin_traducir.modelo.model.endswith("modelo-r")
        assert principal.enrutador.sin_traducir.modelo.model.endswith("modelo-p")
        assert respaldo.clasificador.sin_traducir.modelo.model.endswith("modelo-s")
        assert LLAVE not in "\n".join(app.informe)
    finally:
        app.cerrar()
