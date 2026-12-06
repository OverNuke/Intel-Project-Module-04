"""`es_reintentable` y `traducir_errores` con las clases REALES de la version fijada (registro M5; FR-27, P-19).

Las excepciones se levantan con las propias funciones de `langchain-google-genai` 4.5.4 (`_handle_client_error`,
`_handle_server_error`), igual que las levanta `ChatGoogleGenerativeAI`: asi se prueba lo que de verdad sale del
modelo y no una excepcion armada a mano. Ninguna prueba espera de verdad ni llama a Gemini.
"""

from http import HTTPStatus

import httpx
import pytest
from ayudas import armar_contexto, enviar, guion_vpn
from google.genai.errors import ClientError, ServerError
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai.chat_models import _handle_client_error, _handle_server_error

from ariadna.agentes.contratos import ErrorDeModelo, ServicioNoDisponible
from ariadna.agentes.simulados import AgenteSimulado
from ariadna.aplicacion.enviar_mensaje import Respuesta
from ariadna.dominio import mensajes
from ariadna.grafo.reintentos import llamar_con_respaldo
from ariadna.infraestructura.reintentos_modelo import (
    ESPERAS_MODELO,
    REINTENTOS_DEL_SDK,
    es_reintentable,
    traducir_errores,
)

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
ESTADOS = {429: "RESOURCE_EXHAUSTED", 500: "INTERNAL", 503: "UNAVAILABLE", 400: "INVALID_ARGUMENT",
           401: "UNAUTHENTICATED", 403: "PERMISSION_DENIED", 404: "NOT_FOUND"}


def cuerpo(codigo: int) -> dict:
    return {"error": {"code": codigo, "message": "simulado", "status": ESTADOS.get(codigo, "OTRO")}}


def como_sale_del_modelo(codigo: int) -> Exception:
    """La excepcion que `ChatGoogleGenerativeAI` deja salir ante una respuesta HTTP con `codigo`."""
    try:
        if codigo >= 500:
            _handle_server_error(ServerError(codigo, cuerpo(codigo)))
        else:
            _handle_client_error(ClientError(codigo, cuerpo(codigo)), {"model": "modelo-de-prueba"})
    except Exception as exc:  # noqa: BLE001 - lo que se prueba es justo la clase que sale
        return exc
    raise AssertionError("la libreria no lanzo nada")


def error_httpx(codigo: int) -> httpx.HTTPStatusError:
    peticion = httpx.Request("POST", "https://ejemplo.invalid/modelo")
    return httpx.HTTPStatusError(
        "simulado", request=peticion, response=httpx.Response(codigo, request=peticion)
    )


# --- La clase real, tal como la entrega la libreria

def test_el_429_real_no_trae_codigo_en_la_excepcion_de_arriba():
    # Es la razon de que `es_reintentable` recorra `__cause__`: mirar solo `exc.code` NO reconoce el 429.
    exc = como_sale_del_modelo(429)
    assert type(exc).__name__ == "GoogleRateLimitError"
    assert not hasattr(exc, "code")
    assert isinstance(exc.__cause__, ClientError) and exc.__cause__.code == 429


@pytest.mark.parametrize("codigo", [429, 500, 502, 503, 504, 599])
def test_reconoce_429_y_5xx_con_la_clase_real_de_la_libreria(codigo):
    assert es_reintentable(como_sale_del_modelo(codigo)) is True


@pytest.mark.parametrize("codigo", [429, 500, 503])
def test_reconoce_el_error_crudo_del_sdk_sin_envoltura(codigo):
    clase = ServerError if codigo >= 500 else ClientError
    assert es_reintentable(clase(codigo, cuerpo(codigo))) is True


@pytest.mark.parametrize("codigo", [429, 500, 503])
def test_reconoce_httpx_sea_cual_sea_la_clase(codigo):
    assert es_reintentable(error_httpx(codigo)) is True


@pytest.mark.parametrize("codigo", [400, 401, 403, 404])
def test_no_reintenta_los_4xx_que_no_son_429(codigo):
    assert es_reintentable(como_sale_del_modelo(codigo)) is False
    assert es_reintentable(error_httpx(codigo)) is False


@pytest.mark.parametrize("exc", [ValueError("x"), TypeError("x"), KeyError("x"), ErrorDeModelo("x"), RuntimeError()])
def test_no_reintenta_lo_que_no_tiene_codigo_de_estado(exc):
    assert es_reintentable(exc) is False


@pytest.mark.parametrize("estado", [HTTPStatus.TOO_MANY_REQUESTS, HTTPStatus.SERVICE_UNAVAILABLE])
def test_un_codigo_intenum_cuenta_como_entero(estado):
    exc = RuntimeError("x")
    exc.code = estado  # type: ignore[attr-defined]
    assert es_reintentable(exc) is True


def test_un_codigo_que_no_es_entero_no_cuenta():
    exc = RuntimeError("x")
    exc.code = "429"  # type: ignore[attr-defined]
    assert es_reintentable(exc) is False


def test_una_cadena_de_causas_circular_no_cuelga():
    a, b = RuntimeError("a"), RuntimeError("b")
    a.__cause__, b.__cause__ = b, a
    assert es_reintentable(a) is False


# --- traducir_errores: lo reintentable pasa a ErrorDeModelo, lo demas sale visible

def test_traduce_el_429_real_a_error_de_modelo_conservando_la_causa():
    original = como_sale_del_modelo(429)
    agente = traducir_errores(AgenteSimulado("a", [original]))
    with pytest.raises(ErrorDeModelo) as capturado:
        agente("x")
    assert capturado.value.__cause__ is original


@pytest.mark.parametrize("codigo", [400, 401, 403, 404])
def test_un_4xx_real_pasa_a_servicio_no_disponible_con_su_codigo_y_conserva_la_causa(codigo):
    original = como_sale_del_modelo(codigo)
    with pytest.raises(ServicioNoDisponible) as capturado:
        traducir_errores(AgenteSimulado("a", [original]))("x")
    assert capturado.value.codigo == codigo and capturado.value.__cause__ is original


@pytest.mark.parametrize("codigo", [400, 401, 403, 404])
def test_el_4xx_de_httpx_tambien(codigo):
    with pytest.raises(ServicioNoDisponible) as capturado:
        traducir_errores(AgenteSimulado("a", [error_httpx(codigo)]))("x")
    assert capturado.value.codigo == codigo


def error_de_red(clase):
    peticion = httpx.Request("POST", "https://ejemplo.invalid/modelo")
    return clase("sin respuesta (simulado)", request=peticion) if issubclass(clase, httpx.HTTPError) else clase()


@pytest.mark.parametrize("clase", [httpx.ConnectError, httpx.ReadTimeout, httpx.ConnectTimeout, ConnectionError, TimeoutError])
def test_una_caida_de_red_pasa_a_servicio_no_disponible_sin_codigo(clase):
    original = error_de_red(clase)
    with pytest.raises(ServicioNoDisponible) as capturado:
        traducir_errores(AgenteSimulado("a", [original]))("x")
    assert capturado.value.codigo is None and capturado.value.__cause__ is original


@pytest.mark.parametrize("exc", [ValueError("x"), TypeError("x"), KeyError("x"), ErrorDeModelo("x")])
def test_lo_que_no_es_4xx_ni_red_sale_visible_sin_traducir(exc):
    with pytest.raises(type(exc)) as capturado:
        traducir_errores(AgenteSimulado("a", [exc]))("x")
    assert capturado.value is exc


def test_un_429_o_un_5xx_siguen_siendo_reintentables_y_no_servicio_no_disponible():
    for codigo in (429, 503):
        with pytest.raises(ErrorDeModelo):
            traducir_errores(AgenteSimulado("a", [como_sale_del_modelo(codigo)]))("x")


# --- El mensaje al usuario

def test_el_mensaje_de_un_4xx_abre_con_el_codigo_y_dice_que_se_restablecera():
    assert mensajes.servicio_no_disponible(401) == (
        "Error 401. Lo sentimos, tenemos problemas técnicos. El servicio se restablecerá a la brevedad."
    )


def test_el_mensaje_de_una_caida_de_red_no_lleva_codigo():
    assert mensajes.servicio_no_disponible() == (
        "Lo sentimos, tenemos problemas técnicos. El servicio se restablecerá a la brevedad."
    )


def test_el_mensaje_no_promete_un_aviso_que_este_camino_no_envia():
    assert "avisé" not in mensajes.servicio_no_disponible(404)


def test_el_texto_de_falla_del_modelo_del_srs_no_cambio():
    # SRS (seccion 2.3): "Falla del modelo". Este cambio agrega un mensaje nuevo; no reescribe ese.
    assert mensajes.falla_modelo() == (
        "Tuve un problema técnico al procesar tu solicitud. Ya avisé a una persona del área para que la revise."
    )


def test_si_el_modelo_responde_devuelve_su_salida_intacta():
    assert traducir_errores(AgenteSimulado("a", [{"ruta": "incidente"}]))("x") == {"ruta": "incidente"}


# --- Los tres reintentos de FR-27 con el 429 real

def test_429_real_cuatro_veces_hace_tres_esperas_de_10_30_60_y_pasa_al_respaldo():
    principal = AgenteSimulado("principal", [como_sale_del_modelo(429) for _ in range(4)])
    respaldo = AgenteSimulado("respaldo", [{"ruta": "incidente"}])
    dormidas: list[float] = []
    salida = llamar_con_respaldo(
        traducir_errores(principal), traducir_errores(respaldo), "x",
        esperas=ESPERAS_MODELO, dormir=dormidas.append,
    )
    assert salida == {"ruta": "incidente"}
    assert (principal.llamadas, respaldo.llamadas) == (4, 1)  # 1 intento + 3 reintentos, luego el respaldo
    assert dormidas == [10, 30, 60]


def test_las_esperas_de_fr_27_son_10_30_y_60():
    assert ESPERAS_MODELO == (10, 30, 60)


def test_en_el_grafo_agotar_principal_y_respaldo_con_429_real_transfiere_con_falla_modelo(tmp_path):
    guion = guion_vpn()
    guion["enrutador"] = [como_sale_del_modelo(429) for _ in range(4)]
    banco = armar_contexto(
        tmp_path, guiones=guion, respaldos={"enrutador": [como_sale_del_modelo(503)]},
        esperas=ESPERAS_MODELO, envolver=traducir_errores,
    )
    try:
        # El usuario recibe la respuesta de P-19: ni una excepcion cruda ni un silencio.
        assert enviar(banco, TEXTO_VPN) == Respuesta(mensajes.falla_modelo(), "transferido")
        assert banco.llamadas("enrutador") == (4, 1) and banco.dormidas == [10, 30, 60]
        assert banco.tickets() == []
        assert banco.consulta("SELECT motivo_rechazo_o_transferencia FROM medicion") == [("falla_modelo",)]
    finally:
        banco.cerrar()


@pytest.mark.parametrize(
    ("error", "codigo"),
    [(como_sale_del_modelo(401), 401), (como_sale_del_modelo(404), 404), (error_httpx(403), 403),
     (error_de_red(httpx.ConnectError), None), (error_de_red(httpx.ReadTimeout), None)],
    ids=["401", "404", "httpx-403", "red-conexion", "red-tiempo"],
)
def test_en_el_grafo_un_4xx_o_una_caida_de_red_da_el_mensaje_estandar_sin_reintentar(tmp_path, error, codigo):
    guion = guion_vpn()
    guion["enrutador"] = [error]
    banco = armar_contexto(tmp_path, guiones=guion, esperas=ESPERAS_MODELO, envolver=traducir_errores)
    try:
        respuesta = enviar(banco, TEXTO_VPN)  # ni excepcion cruda ni silencio
        assert respuesta == Respuesta(mensajes.servicio_no_disponible(codigo), "servicio_no_disponible")
        assert banco.llamadas("enrutador") == (1, 0) and banco.dormidas == []  # no se reintenta ni se pasa al respaldo
        assert banco.tickets() == []  # sin aprobacion no hay ticket ni folio (BR-11)
        # BR-7: la respuesta queda guardada y un reenvio devuelve el mismo texto.
        assert enviar(banco, TEXTO_VPN) == Respuesta(mensajes.servicio_no_disponible(codigo), "duplicado")
    finally:
        banco.cerrar()


def test_un_error_que_no_es_4xx_ni_red_sigue_saliendo_visible_del_grafo(tmp_path):
    guion = guion_vpn()
    guion["enrutador"] = [ValueError("error de programacion")]
    banco = armar_contexto(tmp_path, guiones=guion, esperas=ESPERAS_MODELO, envolver=traducir_errores)
    try:
        with pytest.raises(ValueError, match="error de programacion"):
            enviar(banco, TEXTO_VPN)
    finally:
        banco.cerrar()


# --- El SDK trae sus propios reintentos: hay que apagarlos o se multiplican con los de FR-27

def test_el_sdk_reintenta_por_defecto_y_el_agente_real_debe_apagarlo():
    assert ChatGoogleGenerativeAI.model_fields["max_retries"].default == 6  # caracteriza la version fijada
    assert REINTENTOS_DEL_SDK == 1  # `1` = solo la llamada inicial (docs de la libreria): FR-27 manda
