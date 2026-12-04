"""`enviar_mensaje` con un `empresa_id` que no es el de la configuracion (spec 004 Q4; SRS FR-39, BR-16)."""

import pytest
from ayudas import GrafoFalso, armar_contexto, enviar, estado_vacio, guion_vpn

from ariadna.aplicacion import enviar_mensaje as modulo
from ariadna.aplicacion.enviar_mensaje import enviar_mensaje

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
HILO = {"configurable": {"thread_id": "h1"}}


@pytest.fixture
def armado(tmp_path):
    banco = armar_contexto(tmp_path, guiones=guion_vpn())
    yield banco
    banco.cerrar()


def test_otro_empresa_id_lanza_value_error_antes_de_tocar_nada(armado, monkeypatch):
    def no_debe_correr(*argumentos, **kwargs):
        raise AssertionError("el Guardian corrio antes de comprobar la empresa")

    monkeypatch.setattr(modulo, "guardar", no_debe_correr)
    with pytest.raises(ValueError, match="empresa_id"):
        enviar(armado, TEXTO_VPN, empresa_id="BETA")
    assert armado.consulta("SELECT COUNT(*) FROM mensajes_recibidos") == [(0,)]
    assert armado.consulta("SELECT COUNT(*) FROM contactos") == [(0,)]
    assert armado.ctx.grafo.get_state(HILO).values == {}  # el grafo no se toco
    assert armado.total_llamadas() == 0


def test_el_mensaje_de_error_no_incluye_el_texto_del_usuario(armado):
    with pytest.raises(ValueError) as error:
        enviar(armado, "contraseña ZXQ7731marcador", empresa_id="BETA")
    assert "ZXQ7731marcador" not in str(error.value)


def test_con_un_grafo_falso_tampoco_hay_invocaciones(armado):
    grafo = GrafoFalso(estado_vacio())
    ctx = type(armado.ctx)(grafo=grafo, registro=armado.db, config=armado.ctx.config, reloj=armado.reloj)
    with pytest.raises(ValueError):
        enviar_mensaje(ctx, empresa_id="BETA", id_hilo="h1", id_mensaje="m1", canal="chat",
                       texto=TEXTO_VPN, contacto=None)
    assert grafo.invocaciones == [] and grafo.consultas == []


def test_el_empresa_id_de_la_configuracion_sigue_funcionando(armado):
    assert enviar(armado, TEXTO_VPN, empresa_id="ALFA").resultado == "en_aprobacion"
