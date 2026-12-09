"""BR-8: la advertencia cuando se oculta una credencial, y el recorrido de punta a punta (spec 011)."""

import pytest
from ayudas import armar_contexto, buscar_marcador, enviar, guion_vpn

from ariadna.aplicacion.vista_hilo import ver_hilo

ADVERTENCIA = (
    "Oculté una contraseña o clave que venía en tu mensaje. No la compartas por este canal; si es real, cámbiala."
)
MARCADOR = "ZXQ7731marcador"
TEXTO = "No puedo conectarme a la VPN, contraseña temporal {s}"


@pytest.fixture
def abrir(tmp_path):
    abiertos = []

    def crear(**opciones):
        carpeta = tmp_path / str(len(abiertos))
        carpeta.mkdir()
        banco = armar_contexto(carpeta, **opciones)
        abiertos.append(banco)
        return banco

    yield crear
    for banco in abiertos:
        banco.cerrar()


def _de_ariadna(banco):
    hilo = ver_hilo(banco.ctx, id_hilo="h1")
    return [
        (m["id"], "".join(f if isinstance(f, str) else f"[{f['marca']}]" for f in m["contenido"]))
        for m in hilo["mensajes"] if m["autor"] == "ariadna"
    ]


@pytest.mark.parametrize(
    "plantilla",
    [
        "Contraseña nueva: {s}",
        "Mi contraseña es: {s}",
        "La contraseña del correo corporativo de ventas es {s}",
        "passw: {s}",
        "Mi contraseña, {s}, ya no funciona",
    ],
    ids=["grupo-a", "grupo-b", "grupo-c", "grupo-d", "grupo-e"],
)
def test_la_contrasena_no_llega_al_modelo_ni_se_guarda(abrir, plantilla):
    banco = abrir(guiones=guion_vpn())
    respuesta = enviar(banco, "No puedo conectarme a la VPN. " + plantilla.format(s=MARCADOR))
    assert banco.total_llamadas() > 0  # el modelo si corrio: la ausencia del valor significa algo
    assert buscar_marcador(banco, MARCADOR) == []
    assert MARCADOR not in respuesta.respuesta
    assert MARCADOR not in str(ver_hilo(banco.ctx, id_hilo="h1"))


def test_la_respuesta_lleva_la_advertencia_una_sola_vez_y_antes(abrir):
    banco = abrir(guiones=guion_vpn())
    respuesta = enviar(banco, TEXTO.format(s=MARCADOR))
    assert respuesta.respuesta.startswith(ADVERTENCIA + "\n\n")
    assert respuesta.respuesta.count(ADVERTENCIA) == 1


def test_sin_credencial_no_hay_advertencia(abrir):
    banco = abrir(guiones=guion_vpn())
    respuesta = enviar(banco, "No puedo conectarme a la VPN y no recuerdo mi contraseña")
    assert ADVERTENCIA not in respuesta.respuesta
    assert [i for i, _ in _de_ariadna(banco)] == ["m1:ariadna"]


def test_una_emergencia_no_lleva_la_advertencia(abrir):
    banco = abrir()
    respuesta = enviar(banco, f"Hay fuego en el cuarto de máquinas y mi contraseña es {MARCADOR}")
    assert "911" in respuesta.respuesta
    assert ADVERTENCIA not in respuesta.respuesta


def test_un_escalamiento_si_la_lleva(abrir):
    banco = abrir()
    respuesta = enviar(banco, f"Un cliente amenazó con demandarnos hoy y mi contraseña es {MARCADOR}")
    assert respuesta.respuesta.startswith(ADVERTENCIA)


def test_un_mensaje_repetido_devuelve_la_misma_respuesta(abrir):
    banco = abrir(guiones=guion_vpn())
    primera = enviar(banco, TEXTO.format(s=MARCADOR))
    segunda = enviar(banco, TEXTO.format(s=MARCADOR))
    assert (segunda.respuesta, segunda.resultado) == (primera.respuesta, "duplicado")
    assert [i for i, _ in _de_ariadna(banco)] == ["m1:aviso", "m1:ariadna"]


def test_en_la_web_son_dos_mensajes_y_la_pregunta_queda_al_final(abrir):
    # Una pregunta del modelo puede tener hasta 80 palabras (D-30): la advertencia no puede ir dentro (FR-24).
    pregunta = "¿Desde cuándo " + "ocurre " * 77 + "esto?"
    assert len(pregunta.split()) == 80
    guion = guion_vpn(campos={"sistema_operativo": "Windows 11", "tipo_conexion": "VPN", "mensaje_error": "x"},
                      faltantes=["desde_cuando"], pregunta=pregunta)
    banco = abrir(guiones=guion)
    enviar(banco, TEXTO.format(s=MARCADOR))
    assert _de_ariadna(banco) == [("m1:aviso", ADVERTENCIA), ("m1:ariadna", pregunta)]


def test_la_advertencia_cumple_fr24_y_no_llega_al_estado_ni_al_modelo(abrir):
    assert len(ADVERTENCIA.split()) <= 80 and "?" not in ADVERTENCIA
    banco = abrir(guiones=guion_vpn())
    enviar(banco, TEXTO.format(s=MARCADOR))
    estado = banco.ctx.grafo.get_state({"configurable": {"thread_id": "h1"}}).values
    assert ADVERTENCIA not in str(estado)
    assert not any(ADVERTENCIA in e for agente in banco.principal.values() for e in agente.entradas)
