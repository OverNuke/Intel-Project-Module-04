"""Formulario manual de respaldo (SDD 015): los casos de uso. Sin modelo: los agentes no tienen guion."""

import dataclasses
from datetime import timedelta

import pytest
from ayudas import armar_contexto, buscar_marcador, enviar

from ariadna.agentes.contratos import ErrorDeModelo, ServicioNoDisponible
from ariadna.aplicacion import mesa
from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.aplicacion.enviar_formulario import (
    FormularioInvalido,
    enviar_formulario,
    formulario_disponible,
)
from ariadna.aplicacion.expirar_pendientes import expirar_pendientes
from ariadna.aplicacion.vista_hilo import ver_hilo
from ariadna.consola import _decidir
from ariadna.dominio import mensajes
from ariadna.infraestructura.semillas import cargar_configuracion

VALORES = {
    "que_ocurre": "No conecta la VPN",
    "donde": "casa",
    "desde_cuando": "hoy",
    "sistema_operativo": "Windows 11",
    "tipo_conexion": "VPN",
    "mensaje_error": "tiempo de espera agotado",
}
MEDIA = {"impacto": "Medio", "urgencia": "Media"}
CRITICA = {"impacto": "Alto", "urgencia": "Alta"}


@pytest.fixture
def banco(tmp_path):
    banco = armar_contexto(tmp_path)
    yield banco
    banco.cerrar()


def llenar(banco, *, valores=None, categoria="Red y VPN", subcategoria="VPN", id_hilo="f1", id_mensaje="fm1",
           contacto="persona@alfa.example"):
    return enviar_formulario(
        banco.ctx, empresa_id="ALFA", id_hilo=id_hilo, id_mensaje=id_mensaje, categoria=categoria,
        subcategoria=subcategoria, valores=VALORES if valores is None else valores, contacto=contacto,
    )


def aprobar(banco, ajuste=None, decision=True, id_hilo="f1"):
    return decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo=id_hilo, decision=decision, ajuste=ajuste)


def solicitud(banco) -> str:
    (ficha,) = mesa.listar_solicitudes(banco.ctx)
    return ficha["id"]


# --- Enviar


def test_queda_un_borrador_pendiente_sin_prioridad_y_sin_modelo(banco):
    respuesta = llenar(banco)

    assert respuesta.resultado == "en_aprobacion" and respuesta.respuesta == mensajes.espera_aprobacion()
    (ficha,) = mesa.listar_solicitudes(banco.ctx)
    assert ficha["prioridad"] is None and ficha["categoria"] == "Red y VPN"
    assert banco.total_llamadas() == 0 and banco.tickets() == []
    assert banco.consulta("SELECT contacto FROM contactos") == [("persona@alfa.example",)]


def test_el_mismo_mensaje_dos_veces_es_una_sola_solicitud(banco):
    llenar(banco)

    repetida = llenar(banco)

    assert repetida.resultado == "duplicado"
    assert len(mesa.listar_solicitudes(banco.ctx)) == 1


@pytest.mark.parametrize("escrito", ["Ana López", "ana.lopez@alfa.example", "extensión 4521"])
def test_los_datos_personales_no_sobreviven(banco, escrito):
    llenar(banco, valores=VALORES | {"que_ocurre": f"No conecta, avisen a {escrito}"}, contacto=None)

    marcador = escrito.split()[-1]
    assert buscar_marcador(banco, marcador) == []


def test_en_telefonia_el_numero_de_extension_no_se_guarda(banco):
    valores = {"que_ocurre": "No suena mi diadema", "extension_o_equipo": "4521", "sintoma": "sin audio"}

    llenar(banco, valores=valores, categoria="Telefonía", subcategoria="Diadema o audio", contacto=None)

    assert buscar_marcador(banco, "4521") == []


@pytest.mark.parametrize(
    ("cambios", "codigo", "campos"),
    [
        ({"sistema_operativo": ""}, "faltan_datos", ("sistema_operativo",)),
        ({"que_ocurre": "??"}, "faltan_datos", ("que_ocurre",)),
        ({"prioridad": "Crítica"}, "campo_no_permitido", ("prioridad",)),
        ({"impacto": "Alto"}, "campo_no_permitido", ("impacto",)),
        ({"que_ocurre": "x" * 401}, "demasiado_largo", ("que_ocurre",)),
    ],
)
def test_un_formulario_invalido_no_guarda_nada(banco, cambios, codigo, campos):
    with pytest.raises(FormularioInvalido) as error:
        llenar(banco, valores=VALORES | cambios)

    assert (error.value.codigo, error.value.campos) == (codigo, campos)
    assert banco.consulta("SELECT COUNT(*) FROM mensajes_recibidos") == [(0,)]
    assert banco.consulta("SELECT COUNT(*) FROM contactos") == [(0,)]


def test_una_categoria_que_no_es_de_ti_no_se_acepta(banco):
    with pytest.raises(FormularioInvalido, match="categoria"):
        llenar(banco, categoria="Nómina", subcategoria="Pago")


def test_una_emergencia_avisa_y_no_crea_borrador(banco):
    respuesta = llenar(banco, valores=VALORES | {"que_ocurre": "Hay fuego en el cuarto de máquinas"})

    assert respuesta.resultado == "transferido" and "911" in respuesta.respuesta
    assert mesa.listar_solicitudes(banco.ctx) == [] and banco.tickets() == []


def test_un_hilo_que_ya_tiene_historia_no_se_reutiliza(banco):
    llenar(banco)

    with pytest.raises(FormularioInvalido, match="hilo_en_uso"):
        llenar(banco, id_mensaje="fm2")


# --- Cuando se ofrece


def test_se_ofrece_tras_servicio_no_disponible(tmp_path):
    banco = armar_contexto(tmp_path, guiones={"enrutador": [ServicioNoDisponible(401)]})

    assert enviar(banco, "No conecta la VPN").resultado == "servicio_no_disponible"

    assert formulario_disponible(banco.ctx, "h1") is True
    assert ver_hilo(banco.ctx, id_hilo="h1")["datos"]["formularioDisponible"] is True
    banco.cerrar()


@pytest.mark.parametrize(("entregado", "disponible"), [(False, True), (True, False)])
def test_tras_falla_modelo_se_ofrece_solo_si_el_aviso_no_llego(tmp_path, entregado, disponible):
    sin_salida = {"enrutador": [ErrorDeModelo("sin salida valida")] * 10}
    banco = armar_contexto(tmp_path, guiones=sin_salida, respaldos=sin_salida, finge_entrega=entregado)

    assert enviar(banco, "No conecta la VPN").resultado == "transferido"

    assert formulario_disponible(banco.ctx, "h1") is disponible
    banco.cerrar()


def test_no_se_ofrece_en_un_hilo_nuevo_ni_en_uno_normal(banco):
    llenar(banco)

    assert formulario_disponible(banco.ctx, "nunca-existio") is False
    assert formulario_disponible(banco.ctx, "f1") is False
    assert "formularioDisponible" not in ver_hilo(banco.ctx, id_hilo="f1")["datos"]


# --- Decidir


@pytest.mark.parametrize(
    ("ajuste", "motivo"),
    [
        (None, "requiere_impacto_y_urgencia"),
        ({"impacto": "Altísimo", "urgencia": "Media"}, "requiere_impacto_y_urgencia"),
        (MEDIA | {"categoria": "Red y VPN"}, "categoria_invalida"),
        (MEDIA | {"categoria": "Nómina", "subcategoria": "Pago"}, "categoria_invalida"),
        (MEDIA | {"categoria": "Telefonía", "subcategoria": "Diadema o audio"}, "faltan_datos_de_la_categoria"),
    ],
)
def test_un_ajuste_invalido_no_toca_la_solicitud(banco, ajuste, motivo):
    llenar(banco)

    resultado = aprobar(banco, ajuste)

    assert (resultado.aplicada, resultado.motivo) == (False, motivo)
    assert len(mesa.listar_solicitudes(banco.ctx)) == 1 and banco.tickets() == []
    assert aprobar(banco, MEDIA).aplicada is True  # el hilo sigue sano


def test_una_aprobacion_del_chat_no_admite_ajuste(tmp_path):
    from ayudas import guion_vpn

    banco = armar_contexto(tmp_path, guiones=guion_vpn())
    enviar(banco, "No puedo conectarme a la VPN desde casa")

    resultado = aprobar(banco, CRITICA, id_hilo="h1")

    assert (resultado.aplicada, resultado.motivo) == (False, "ajuste_no_permitido")
    banco.cerrar()


def test_el_borrador_trae_lo_que_el_servidor_calcula_y_nada_de_prioridad(banco):
    llenar(banco)

    borrador = mesa.leer_borrador(banco.ctx, solicitud(banco))

    assert borrador["manual"] is True and borrador["prioridad"] is None and borrador["fechaLimite"] is None
    assert len(borrador["opciones"]) == 9
    assert {"impacto": "Alto", "urgencia": "Alta", "prioridad": "Crítica", "transfiere": True} in borrador["opciones"]
    assert {"impacto": "Medio", "urgencia": "Media", "prioridad": "Media", "transfiere": False} in borrador["opciones"]
    ofrecidas = {(c["categoria"], c["subcategoria"]) for c in borrador["categorias"]}
    assert ("Red y VPN", "VPN") in ofrecidas and ("Telefonía", "Diadema o audio") not in ofrecidas


def test_una_critica_queda_transferida_y_el_chat_lo_dice(banco):
    llenar(banco)
    id_solicitud = solicitud(banco)

    resultado = mesa.decidir_solicitud(banco.ctx, id_solicitud, True, CRITICA)

    assert resultado == {"tipo": "transferida"}
    repetida = mesa.decidir_solicitud(banco.ctx, id_solicitud, True, MEDIA)
    assert repetida["tipo"] == "ya_decidida" and repetida["decision"] == "transferida"
    hilo = ver_hilo(banco.ctx, id_hilo="f1")
    assert hilo["estado"] == "prioridad_critica"
    assert hilo["mensajes"][-1]["contenido"] == [mensajes.critica()]
    assert banco.tickets() == []


def test_una_categoria_sensible_tampoco_recibe_folio(tmp_path):
    config = cargar_configuracion("ALFA")
    sensibles = tuple(
        {**f, "sensible": "si"} if f["categoria"] == "Red y VPN" else f for f in config.catalogo_ti
    )
    banco = armar_contexto(tmp_path, config=dataclasses.replace(config, catalogo_ti=sensibles))
    llenar(banco)

    resultado = mesa.decidir_solicitud(banco.ctx, solicitud(banco), True, MEDIA)

    assert resultado == {"tipo": "transferida"} and banco.tickets() == []
    banco.cerrar()


def test_aprobar_da_folio_y_rechazar_no(banco):
    llenar(banco)
    llenar(banco, id_hilo="f2", id_mensaje="fm2")
    primera, segunda = (f["id"] for f in mesa.listar_solicitudes(banco.ctx))

    assert mesa.decidir_solicitud(banco.ctx, primera, True, MEDIA)["folio"] == "ALFA-TI-2026-000001"
    assert mesa.decidir_solicitud(banco.ctx, segunda, False) == {"tipo": "rechazada"}
    assert len(banco.tickets()) == 1


def test_sin_decision_en_24_horas_expira(banco):
    llenar(banco)
    banco.reloj.avanzar(timedelta(hours=24))

    (aviso,) = expirar_pendientes(banco.ctx, banco.reloj.ahora())

    assert aviso.respuesta.resultado == "expirado" and banco.tickets() == []


def test_la_consola_no_puede_aprobar_un_borrador_manual_y_dice_por_que(banco):
    llenar(banco)
    lineas: list[str] = []

    _decidir(banco.ctx, "f1", True, lineas.append)

    assert lineas == ["No se aplicó la decisión: requiere_impacto_y_urgencia"]


# --- Reintento tras un envio que fallo a la mitad (R4-001)


def fallar_una_vez(monkeypatch, objeto, metodo):
    real, fallos = getattr(objeto, metodo), [OSError("disco lleno")]

    def doble(*args, **kwargs):
        if fallos:
            raise fallos.pop()
        return real(*args, **kwargs)

    monkeypatch.setattr(objeto, metodo, doble)


@pytest.mark.parametrize("donde_falla", ["guardar_mensaje", "abrir_aprobacion"])
def test_reintentar_un_envio_que_fallo_a_la_mitad_lo_completa(banco, monkeypatch, donde_falla):
    fallar_una_vez(monkeypatch, banco.ctx.registro, donde_falla)
    with pytest.raises(OSError):
        llenar(banco)

    respuesta = llenar(banco)

    assert respuesta.resultado == "en_aprobacion" and respuesta.respuesta == mensajes.espera_aprobacion()
    assert len(mesa.listar_solicitudes(banco.ctx)) == 1
    assert [c["tipo"] for c in banco.correos()] == ["aprobacion"]
    assert ver_hilo(banco.ctx, id_hilo="f1")["mensajes"][-1]["contenido"] == [respuesta.respuesta]


def test_reintentar_una_emergencia_devuelve_las_instrucciones_sin_otro_aviso(banco, monkeypatch):
    emergencia = VALORES | {"que_ocurre": "Hay fuego en el cuarto de máquinas"}
    fallar_una_vez(monkeypatch, banco.ctx.registro, "guardar_mensaje")
    with pytest.raises(OSError):
        llenar(banco, valores=emergencia)

    respuesta = llenar(banco, valores=emergencia)

    assert respuesta.resultado == "transferido" and "911" in respuesta.respuesta
    assert [c["tipo"] for c in banco.correos()] == ["emergencia"]
