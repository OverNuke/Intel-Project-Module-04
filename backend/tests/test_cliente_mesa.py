"""Cliente MCP de `mesa` con transporte configurable (registro D1, M8; criterio 4 del encargo).

`MESA_TRANSPORT` elige `stdio` o `http`; `MESA_URL` y `MESA_TOKEN` solo se usan por HTTP. El MISMO codigo de
cliente debe dar el mismo resultado por los dos transportes. Los valores secretos nunca salen en un mensaje
ni en la representacion del objeto. Tokens y empresas de aqui son sinteticos.
"""

import asyncio

import pytest
from pydantic import ValidationError

from ariadna.agentes.contratos import CategoriaCatalogo
from ariadna.infraestructura.cliente_mesa import ClienteMesa, ConfiguracionInvalida, ConfiguracionMesa

TOKEN = "token-secreto-sintetico-77aa"


def correr(corrutina):
    return asyncio.run(corrutina)


# --- La configuracion se lee del entorno


def test_sin_variables_el_transporte_es_stdio():
    configuracion = ConfiguracionMesa.desde_entorno({"MESA_EMPRESA_ID": "ALFA"})
    assert configuracion.transporte == "stdio"


@pytest.mark.parametrize("valor", ["http", "HTTP", " Http "])
def test_http_se_reconoce_sin_importar_mayusculas_ni_espacios(valor):
    entorno = {"MESA_TRANSPORT": valor, "MESA_URL": "http://127.0.0.1:8000/mcp", "MESA_TOKEN": TOKEN}
    configuracion = ConfiguracionMesa.desde_entorno(entorno)
    assert (configuracion.transporte, configuracion.url) == ("http", "http://127.0.0.1:8000/mcp")


def test_un_transporte_desconocido_se_rechaza_y_dice_cuales_hay():
    with pytest.raises(ConfiguracionInvalida, match="stdio.*http"):
        ConfiguracionMesa.desde_entorno({"MESA_TRANSPORT": "websocket"})


def test_http_sin_url_se_rechaza():
    with pytest.raises(ConfiguracionInvalida, match="MESA_URL"):
        ConfiguracionMesa.desde_entorno({"MESA_TRANSPORT": "http", "MESA_TOKEN": TOKEN})


def test_http_sin_token_se_rechaza():
    with pytest.raises(ConfiguracionInvalida, match="MESA_TOKEN"):
        ConfiguracionMesa.desde_entorno({"MESA_TRANSPORT": "http", "MESA_URL": "http://127.0.0.1:8000/mcp"})


@pytest.mark.parametrize("url", ["127.0.0.1:8000/mcp", "ftp://servidor/mcp", "file:///etc/passwd"])
def test_http_con_una_url_que_no_es_http_se_rechaza(url):
    with pytest.raises(ConfiguracionInvalida, match="MESA_URL"):
        ConfiguracionMesa.desde_entorno({"MESA_TRANSPORT": "http", "MESA_URL": url, "MESA_TOKEN": TOKEN})


def test_stdio_sin_empresa_se_rechaza():
    with pytest.raises(ConfiguracionInvalida, match="MESA_EMPRESA_ID"):
        ConfiguracionMesa.desde_entorno({"MESA_TRANSPORT": "stdio"})


def test_stdio_ignora_url_y_token():
    entorno = {"MESA_TRANSPORT": "stdio", "MESA_EMPRESA_ID": "ALFA", "MESA_URL": "no-es-url", "MESA_TOKEN": TOKEN}
    assert ConfiguracionMesa.desde_entorno(entorno).transporte == "stdio"


def test_el_token_no_sale_en_repr_ni_en_str():
    entorno = {"MESA_TRANSPORT": "http", "MESA_URL": "http://127.0.0.1:8000/mcp", "MESA_TOKEN": TOKEN}
    configuracion = ConfiguracionMesa.desde_entorno(entorno)
    assert TOKEN not in repr(configuracion)
    assert TOKEN not in str(configuracion)


def test_los_mensajes_de_error_no_incluyen_el_token():
    with pytest.raises(ConfiguracionInvalida) as error:
        ConfiguracionMesa.desde_entorno({"MESA_TRANSPORT": "http", "MESA_URL": "no-es-url", "MESA_TOKEN": TOKEN})
    assert TOKEN not in str(error.value)


# --- El mismo cliente por los dos transportes


@pytest.fixture(params=["stdio", "http"])
def configuracion(request, servidor_http):
    if request.param == "stdio":
        return ConfiguracionMesa.desde_entorno({"MESA_TRANSPORT": "stdio", "MESA_EMPRESA_ID": "ALFA"})
    return ConfiguracionMesa.desde_entorno(
        {"MESA_TRANSPORT": "http", "MESA_URL": servidor_http["url"], "MESA_TOKEN": servidor_http["token"]}
    )


def test_lista_solo_consultar_catalogo_por_cualquier_transporte(configuracion):
    async def usar():
        async with ClienteMesa(configuracion) as cliente:
            return await cliente.herramientas()

    assert correr(usar()) == ["consultar_catalogo"]


def test_consulta_el_catalogo_por_cualquier_transporte(configuracion):
    async def usar():
        async with ClienteMesa(configuracion) as cliente:
            return await cliente.consultar_catalogo("TI")

    filas = correr(usar())
    assert len(filas) == 22
    assert all(isinstance(f, CategoriaCatalogo) for f in filas)
    assert filas[0].campos_obligatorios == ["tipo_equipo", "sintoma", "desde_cuando", "ubicacion"]


def test_la_mesa_es_ti_por_defecto(configuracion):
    async def usar():
        async with ClienteMesa(configuracion) as cliente:
            return await cliente.consultar_catalogo()

    assert len(correr(usar())) == 22


def test_stdio_y_http_devuelven_lo_mismo(servidor_http):
    async def usar(configuracion):
        async with ClienteMesa(configuracion) as cliente:
            return await cliente.consultar_catalogo("TI")

    por_stdio = ConfiguracionMesa.desde_entorno({"MESA_TRANSPORT": "stdio", "MESA_EMPRESA_ID": "ALFA"})
    por_http = ConfiguracionMesa.desde_entorno(
        {"MESA_TRANSPORT": "http", "MESA_URL": servidor_http["url"], "MESA_TOKEN": servidor_http["token"]}
    )
    assert correr(usar(por_stdio)) == correr(usar(por_http))


def test_una_mesa_demasiado_larga_se_rechaza_en_el_cliente(configuracion):
    """Error de validacion de pydantic (M8), no el `ToolError` que devolveria el servidor."""

    async def usar():
        async with ClienteMesa(configuracion) as cliente:
            return await cliente.consultar_catalogo("T" * 17)

    with pytest.raises(ValidationError):
        correr(usar())


def test_no_acepta_empresa_como_parametro(configuracion):
    async def usar():
        async with ClienteMesa(configuracion) as cliente:
            return await cliente.consultar_catalogo("TI", empresa_id="BETA")  # type: ignore[call-arg]

    with pytest.raises(TypeError):
        correr(usar())


def test_con_un_token_incorrecto_falla_y_no_lo_revela(servidor_http):
    malo = "token-incorrecto-sintetico-5d2e"
    configuracion = ConfiguracionMesa(transporte="http", url=servidor_http["url"], token=malo)

    async def usar():
        async with ClienteMesa(configuracion) as cliente:
            return await cliente.herramientas()

    with pytest.raises(Exception) as error:  # noqa: PT011 - la clase la decide fastmcp; importa que falle sin revelar
        correr(usar())
    assert malo not in repr(error.value) and malo not in str(error.value)
