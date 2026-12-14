"""Formulario manual de respaldo (SDD 015): la otra entrada al grafo. Ningun agente tiene guion: si el camino
manual llamara a un modelo, la prueba fallaria con GuionAgotado."""

from datetime import timedelta

import pytest
from ayudas import armar_contexto, enviar, guion_vpn
from langgraph.types import Command

from ariadna.aplicacion.enviar_mensaje import configuracion_de_hilo, evaluar_texto
from ariadna.dominio import formulario, mensajes

CAMPOS = {
    "que_ocurre": "No conecta la VPN",
    "donde": "casa",
    "desde_cuando": "hoy",
    "sistema_operativo": "Windows 11",
    "tipo_conexion": "VPN",
    "mensaje_error": "tiempo de espera agotado",
}
APROBAR = {"decision": True, "impacto": "Medio", "urgencia": "Media"}
CRITICA = {"decision": True, "impacto": "Alto", "urgencia": "Alta"}


@pytest.fixture
def banco(tmp_path):
    banco = armar_contexto(tmp_path)  # agentes sin guion
    yield banco
    banco.cerrar()


def llenar(banco, *, campos=None, categoria="Red y VPN", subcategoria="VPN", id_hilo="f1"):
    campos = CAMPOS if campos is None else campos
    evaluado = evaluar_texto(banco.ctx, "\n".join(campos.values()), formulario.armar_descripcion(campos))
    banco.ctx.grafo.invoke(
        {
            "empresa_id": "ALFA", "id_hilo": id_hilo, "id_mensaje": f"{id_hilo}-m", "canal": formulario.CANAL,
            "recibido_en": banco.reloj.ahora().isoformat(), "mensajes": [evaluado.enmascarado],
            "bandera": evaluado.bandera, "evaluacion": evaluado.evaluacion, "es_respuesta": False,
            "categoria": categoria, "subcategoria": subcategoria, "campos": campos,
        },
        configuracion_de_hilo(id_hilo),
    )
    return estado(banco, id_hilo)


def decidir(banco, respuesta, id_hilo="f1"):
    banco.ctx.grafo.invoke(Command(resume=respuesta), configuracion_de_hilo(id_hilo))
    return estado(banco, id_hilo)


def estado(banco, id_hilo="f1"):
    return banco.ctx.grafo.get_state(configuracion_de_hilo(id_hilo))


def test_llega_a_la_pausa_sin_modelo_y_sin_prioridad(banco):
    foto = llenar(banco)

    assert foto.next == ("esperar_aprobacion",)
    assert banco.total_llamadas() == 0
    assert banco.consulta("SELECT estado, categoria, prioridad FROM aprobaciones") == [
        ("pendiente", "Red y VPN", None)
    ]
    assert foto.values["resumen"] == "[Red y VPN] No conecta la VPN — casa"
    assert foto.values.get("prioridad") is None
    (correo,) = banco.correos()
    assert correo["tipo"] == "aprobacion" and correo["destinatario"] == "ti@alfa.example"
    assert "Prioridad" not in correo["asunto"] + correo["cuerpo"]
    assert "Sin prioridad" in correo["cuerpo"] or "sin prioridad" in correo["asunto"]
    assert banco.tickets() == []


@pytest.mark.parametrize(
    ("texto", "tipo"),
    [("Hay fuego en el cuarto de máquinas", "emergencia"),
     ("Un cliente amenazó con demandarnos si no resolvemos hoy", "legal")],
)
def test_un_riesgo_en_el_formulario_se_transfiere_sin_borrador(banco, texto, tipo):
    foto = llenar(banco, campos=CAMPOS | {"que_ocurre": texto})

    assert not foto.next and foto.values["resultado"] == "transferido"
    assert [c["tipo"] for c in banco.correos()] == [tipo]
    assert banco.consulta("SELECT COUNT(*) FROM aprobaciones") == [(0,)]
    assert banco.tickets() == [] and banco.total_llamadas() == 0


def test_al_aprobar_la_prioridad_sale_de_la_matriz_y_hay_folio(banco):
    llenar(banco)

    foto = decidir(banco, APROBAR)

    assert foto.values["prioridad"] == "Media" and foto.values["resultado"] == "registrado"
    assert banco.consulta("SELECT folio, canal, impacto, urgencia, prioridad, modo_registro FROM tickets") == [
        ("ALFA-TI-2026-000001", "formulario", "Medio", "Media", "Media", "aprobado")
    ]
    assert banco.consulta("SELECT estado FROM aprobaciones") == [("aprobada",)]
    assert banco.total_llamadas() == 0


def test_una_critica_se_transfiere_sin_folio_y_cierra_la_aprobacion(banco):
    llenar(banco)

    foto = decidir(banco, CRITICA)

    assert not foto.next
    assert foto.values["resultado"] == "transferido" and foto.values["motivo"] == "prioridad_critica"
    assert foto.values["respuesta"] == mensajes.critica()
    assert banco.tickets() == []
    assert banco.consulta("SELECT estado, decidida_en IS NOT NULL FROM aprobaciones") == [("transferida", 1)]
    assert [c["tipo"] for c in banco.correos()] == ["aprobacion", "transferencia"]


def test_con_todo_al_maximo_aprobar_registra_un_ticket_valido(banco):
    campos = {c: ("Ana " * largo)[:largo] for c, largo in formulario.LARGO_MAXIMO.items()}
    campos |= {c: "x" * formulario.LARGO_DE_CAMPO_PROPIO for c in ("sistema_operativo", "tipo_conexion", "mensaje_error")}
    llenar(banco, campos=campos)

    foto = decidir(banco, APROBAR)

    assert foto.values["resultado"] == "registrado" and len(banco.tickets()) == 1


def test_si_ti_cambia_la_categoria_el_resumen_la_sigue(banco):
    llenar(banco)

    decidir(banco, APROBAR | {"categoria": "Otro (TI)", "subcategoria": "Otro"})

    assert banco.consulta("SELECT categoria, subcategoria, resumen FROM tickets") == [
        ("Otro (TI)", "Otro", "[Otro (TI)] No conecta la VPN — casa")
    ]


def test_rechazar_no_registra_nada(banco):
    llenar(banco)

    foto = decidir(banco, {"decision": False})

    assert foto.values["resultado"] == "rechazado" and banco.tickets() == []
    assert banco.consulta("SELECT estado FROM aprobaciones") == [("rechazada",)]


def test_a_las_24_horas_expira_y_una_aprobacion_tardia_se_ignora(banco):
    llenar(banco)
    banco.reloj.avanzar(timedelta(hours=24))

    foto = decidir(banco, APROBAR)

    assert foto.values["resultado"] == "expirado" and banco.tickets() == []
    assert banco.consulta("SELECT estado FROM aprobaciones") == [("expirada",)]


def test_una_emergencia_mientras_el_chat_espera_no_cierra_su_aprobacion(tmp_path):
    banco = armar_contexto(tmp_path, guiones=guion_vpn())
    enviar(banco, "No puedo conectarme a la VPN desde casa")

    enviar(banco, "Hay fuego en el almacén", id_mensaje="m2")

    assert banco.consulta("SELECT estado FROM aprobaciones") == [("pendiente",)]
    banco.cerrar()
