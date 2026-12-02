"""Falla de modelo: reintentos, respaldo y transferencia (criterio 14; FR-27, FR-13, P-19, BR-14c)."""

import pytest
from ayudas import AGENTES, armar_contexto, enviar, guion_vpn

from ariadna.agentes.contratos import ErrorDeModelo
from ariadna.aplicacion.enviar_mensaje import HiloInterrumpido, Respuesta
from ariadna.dominio import mensajes

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
ESPERAS = (10, 30, 60)
RIO_ABAJO = {  # agentes que ya no se llaman cuando falla el de la izquierda
    "enrutador": ("validador", "clasificador", "redactor"),
    "validador": ("clasificador", "redactor"),
    "clasificador": ("redactor",),
    "redactor": (),
}


def caidas(n):
    return [ErrorDeModelo(f"503 simulado {i}") for i in range(n)]


@pytest.fixture
def abrir(tmp_path):
    bancos = []

    def _abrir(**kwargs):
        banco = armar_contexto(tmp_path, esperas=ESPERAS, **kwargs)
        bancos.append(banco)
        return banco

    yield _abrir
    for banco in bancos:
        banco.cerrar()


@pytest.mark.parametrize("agente", AGENTES)
def test_tres_reintentos_fallidos_pasan_al_respaldo_y_el_recorrido_sigue(abrir, agente):
    guion = guion_vpn()
    respaldos = {agente: [guion[agente][0]]}
    guion[agente] = caidas(4)
    banco = abrir(guiones=guion, respaldos=respaldos)
    assert enviar(banco, TEXTO_VPN) == Respuesta(mensajes.espera_aprobacion(), "en_aprobacion")
    assert banco.llamadas(agente) == (4, 1)
    assert banco.dormidas == list(ESPERAS)  # las esperas configuradas; `dormir` solo las anota
    for otro in set(AGENTES) - {agente}:
        assert banco.llamadas(otro) == (1, 0), otro


@pytest.mark.parametrize("agente", AGENTES)
def test_si_tambien_falla_el_respaldo_transfiere_con_falla_modelo_y_el_usuario_recibe_respuesta(abrir, agente):
    guion = guion_vpn()
    guion[agente] = caidas(4)
    banco = abrir(guiones=guion, respaldos={agente: caidas(1)})
    respuesta = enviar(banco, TEXTO_VPN)
    assert respuesta == Respuesta(mensajes.falla_modelo(), "transferido")  # ni excepcion ni silencio
    assert banco.llamadas(agente) == (4, 1) and banco.dormidas == list(ESPERAS)
    for abajo in RIO_ABAJO[agente]:
        assert banco.llamadas(abajo) == (0, 0), abajo
    assert banco.tickets() == []
    (correo,) = banco.correos()
    assert correo["tipo"] == "transferencia" and correo["destinatario"] == "ti@alfa.example"
    assert "El modelo no estuvo disponible o no pudo clasificar la solicitud" in correo["cuerpo"]
    assert banco.consulta("SELECT motivo_rechazo_o_transferencia FROM medicion") == [("falla_modelo",)]


def test_el_principal_que_funciona_a_la_tercera_no_usa_el_respaldo(abrir):
    guion = guion_vpn()
    guion["clasificador"] = [*caidas(2), guion["clasificador"][0]]
    banco = abrir(guiones=guion)
    assert enviar(banco, TEXTO_VPN).resultado == "en_aprobacion"
    assert banco.llamadas("clasificador") == (3, 0) and banco.dormidas == [10, 30]


def test_si_falla_el_envio_del_aviso_el_usuario_igual_recibe_la_respuesta_de_falla(tmp_path):
    guion = guion_vpn()
    guion["enrutador"] = caidas(4)
    banco = armar_contexto(
        tmp_path, esperas=ESPERAS, guiones=guion, respaldos={"enrutador": caidas(1)}, fallos_de_envio=1
    )
    try:
        respuesta = enviar(banco, TEXTO_VPN)
        assert respuesta == Respuesta(mensajes.falla_modelo(avisado=False), "transferido")
        assert "No pude avisar a una persona del área" in respuesta.respuesta
    finally:
        banco.cerrar()


# --- Salidas fuera del catalogo: mismo camino que una falla (FR-13, DP-16)


@pytest.mark.parametrize(
    ("agente", "salida_invalida"),
    [
        ("clasificador", {"categoria": "Inventada", "subcategoria": "X"}),
        ("clasificador", {"categoria": "Red y VPN", "subcategoria": "Inventada"}),
        ("clasificador", {"categoria": "Red y VPN", "subcategoria": "VPN", "impacto": "Gigante"}),
        ("clasificador", {"categoria": "Red y VPN", "subcategoria": "VPN", "urgencia": "Ayer"}),
        ("enrutador", {"ruta": "incidente", "area": "XYZ"}),
        ("enrutador", {"ruta": "inventada"}),
        ("enrutador", "esto no es json"),
        ("redactor", {"resumen": "solo resumen"}),
    ],
    ids=repr,
)
def test_una_salida_fuera_del_catalogo_con_el_reintento_agotado_termina_en_falla_modelo(
    abrir, agente, salida_invalida
):
    guion = guion_vpn()
    guion[agente] = [salida_invalida] * 4
    banco = abrir(guiones=guion, respaldos={agente: [salida_invalida]})
    respuesta = enviar(banco, TEXTO_VPN)
    assert respuesta == Respuesta(mensajes.falla_modelo(), "transferido")
    assert banco.llamadas(agente) == (4, 1) and banco.tickets() == []


def test_una_salida_fuera_del_catalogo_se_corrige_en_el_reintento(abrir):
    guion = guion_vpn()
    invalida = {"categoria": "Inventada", "subcategoria": "X"}
    guion["clasificador"] = [invalida, guion["clasificador"][0]]
    banco = abrir(guiones=guion)
    assert enviar(banco, TEXTO_VPN).resultado == "en_aprobacion"
    assert banco.llamadas("clasificador") == (2, 0) and banco.dormidas == [10]


def test_impacto_nulo_no_es_una_falla_se_pregunta(abrir):
    # D-06: impacto o urgencia pueden ser null; completitud pregunta en vez de reintentar.
    guion = guion_vpn(impacto=None, urgencia="Media")
    guion["validador"] = guion["validador"] * 2
    guion["clasificador"] = guion["clasificador"] * 2
    banco = abrir(guiones=guion)
    respuesta = enviar(banco, TEXTO_VPN)
    assert respuesta.resultado == "pregunta" and banco.llamadas("clasificador") == (1, 0)


# --- Limite declarado: una excepcion que no es de modelo no se convierte en respuesta


def test_una_excepcion_de_programacion_no_se_reintenta_y_sale_visible(abrir):
    guion = guion_vpn()
    guion["validador"] = [TypeError("error de programacion")]
    banco = abrir(guiones=guion)
    with pytest.raises(TypeError, match="programacion"):
        enviar(banco, TEXTO_VPN)
    assert banco.llamadas("validador") == (1, 0) and banco.dormidas == []
    # El hilo queda a medias y el siguiente mensaje NO se toma como una respuesta (limite declarado).
    with pytest.raises(HiloInterrumpido, match="validar"):
        enviar(banco, "hola otra vez", id_mensaje="m2")
