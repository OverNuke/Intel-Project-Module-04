"""Esquema de entrada de `registrar_ticket` (spec 004 C11; M8a, M8c; SRS BR-16, D-03).

`registrar_ticket` la llama el codigo tras la aprobacion, no el modelo. El esquema acota lo que se guarda.
"""

import ast
from pathlib import Path

import pytest
from ayudas import armar_contexto, enviar, guion_vpn
from pydantic import ValidationError

from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.grafo.herramientas import DatosDelTicket, EntradaRegistrarTicket
from ariadna.grafo.nodos import crear_nodos

SRC = Path(__file__).resolve().parent.parent / "src" / "ariadna"

DATOS = {
    "mesa": "TI", "tipo": "incidente", "resumen": "[Red y VPN] No conecta a la VPN — desde casa",
    "descripcion": "Qué ocurre: no conecta a la VPN", "categoria": "Red y VPN", "subcategoria": "VPN",
    "impacto": "Medio", "urgencia": "Media", "prioridad": "Media", "sla_horas": 24.0,
    "fecha_limite_sla": "2026-12-07T10:00:00-06:00", "nota_sla": None, "estado": "registrado",
    "canal": "chat", "id_hilo": "h1", "id_mensaje": "m1", "politica_aplicada": "politica_autonomia_v1",
    "recibido_en": "2026-12-02T10:00:00-06:00",
}
APROBACION = {"aprobador": "agente_mesa_ti", "aprobado_en": "2026-12-02T10:05:00-06:00", "modo_registro": "aprobado"}
ENTRADA = DATOS | APROBACION

# Limites de M8c y los que M8c no fijaba, medidos en `tareas.md` B3 (ninguno bajo el maximo real).
LIMITES_DE_DATOS = {
    "resumen": 100, "descripcion": 2000, "categoria": 64, "subcategoria": 64, "tipo": 16, "impacto": 16,
    "urgencia": 16, "prioridad": 16, "id_hilo": 128, "id_mensaje": 128,
    "mesa": 16, "nota_sla": 200, "canal": 32, "estado": 16, "politica_aplicada": 64,
    "fecha_limite_sla": 64, "recibido_en": 64,
}
LIMITES_DE_APROBACION = {"aprobador": 64, "aprobado_en": 64}


def test_el_esquema_acepta_un_ticket_completo():
    assert EntradaRegistrarTicket(**ENTRADA).model_dump() == ENTRADA
    assert DatosDelTicket(**DATOS).model_dump() == DATOS


@pytest.mark.parametrize("campo", ["folio", "contacto_solicitante", "empresa_id", "extra_cualquiera"])
def test_c11_rechaza_los_campos_que_el_modelo_no_decide_y_cualquier_extra(campo):
    # empresa_id lo inyecta el codigo (BR-16), el folio lo da la transaccion (P-3), el contacto sale de su tabla.
    with pytest.raises(ValidationError):
        EntradaRegistrarTicket(**ENTRADA, **{campo: "x"})
    with pytest.raises(ValidationError):
        DatosDelTicket(**DATOS, **{campo: "x"})


@pytest.mark.parametrize(("campo", "maximo"), LIMITES_DE_DATOS.items(), ids=list(LIMITES_DE_DATOS))
def test_c11_cada_limite_acepta_n_y_rechaza_n_mas_uno(campo, maximo):
    assert EntradaRegistrarTicket(**{**ENTRADA, campo: "x" * maximo})
    with pytest.raises(ValidationError):
        EntradaRegistrarTicket(**{**ENTRADA, campo: "x" * (maximo + 1)})
    with pytest.raises(ValidationError):
        DatosDelTicket(**{**DATOS, campo: "x" * (maximo + 1)})


@pytest.mark.parametrize(("campo", "maximo"), LIMITES_DE_APROBACION.items(), ids=list(LIMITES_DE_APROBACION))
def test_c11_los_limites_de_la_aprobacion(campo, maximo):
    assert EntradaRegistrarTicket(**{**ENTRADA, campo: "x" * maximo})
    with pytest.raises(ValidationError):
        EntradaRegistrarTicket(**{**ENTRADA, campo: "x" * (maximo + 1)})


def test_c11_sin_aprobador_no_valida():
    sin = {k: v for k, v in ENTRADA.items() if k != "aprobador"}
    with pytest.raises(ValidationError):
        EntradaRegistrarTicket(**sin)  # ausente
    for vacio in (None, ""):
        with pytest.raises(ValidationError):
            EntradaRegistrarTicket(**sin, aprobador=vacio)


def test_c11_sin_aprobado_en_no_valida():
    sin = {k: v for k, v in ENTRADA.items() if k != "aprobado_en"}
    with pytest.raises(ValidationError):
        EntradaRegistrarTicket(**sin)


@pytest.mark.parametrize("modo", ["automatico", "transferido", "", None], ids=repr)
def test_c11_un_modo_de_registro_distinto_de_aprobado_no_valida(modo):
    with pytest.raises(ValidationError):
        EntradaRegistrarTicket(**{**ENTRADA, "modo_registro": modo})


def test_los_datos_del_borrador_no_llevan_la_aprobacion():
    # Lo que se valida ANTES de pedir la aprobacion no puede exigir un aprobador que aun no existe.
    assert not {"aprobador", "aprobado_en", "modo_registro"} & set(DatosDelTicket.model_fields)


def test_herramientas_no_importa_infraestructura_ni_aplicacion():
    arbol = ast.parse((SRC / "grafo" / "herramientas.py").read_text(encoding="utf-8"))
    importados = []
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            importados += [a.name for a in nodo.names]
        elif isinstance(nodo, ast.ImportFrom):
            importados.append(nodo.module or "")
    propios = [m for m in importados if m.startswith("ariadna")]
    assert all(m == "ariadna.dominio" or m.startswith("ariadna.dominio.") for m in propios), propios


# --- B4: `registrar` usa el esquema (M8a, BR-16)

TEXTO_VPN = "No puedo conectarme a la VPN desde casa"
CONTACTO = "persona@alfa.example"
HILO = {"configurable": {"thread_id": "h1"}}


@pytest.fixture
def armado(tmp_path):
    banco = armar_contexto(tmp_path, guiones=guion_vpn())
    yield banco
    banco.cerrar()


def test_c11_el_ticket_guardado_lleva_el_empresa_id_de_la_configuracion_y_el_contacto_de_su_tabla(armado):
    enviar(armado, TEXTO_VPN, contacto=CONTACTO)
    decidir_aprobacion(armado.ctx, empresa_id="ALFA", id_hilo="h1", decision=True)
    assert armado.consulta("SELECT empresa_id, contacto_solicitante FROM tickets") == [
        (armado.ctx.config.empresa_id, CONTACTO)
    ]


def test_registrar_con_un_borrador_que_no_cabe_lanza_validation_error_y_no_escribe_nada(armado):
    enviar(armado, TEXTO_VPN, contacto=CONTACTO)
    estado = dict(armado.ctx.grafo.get_state(HILO).values)
    estado.update({"decision": "aprobado", "aprobador_rol": "agente_mesa_ti",
                   "decidido_en": "2026-12-02T10:05:00-06:00", "descripcion": "x" * 2001})
    with pytest.raises(ValidationError):
        crear_nodos(**armado.deps)["registrar"](estado)
    assert armado.tickets() == []
    assert armado.consulta("SELECT COUNT(*) FROM folios WHERE ultimo_consecutivo > 0") == [(0,)]
    assert armado.db.leer_aprobacion("ALFA", "h1")["estado"] == "pendiente"  # tampoco cerro la aprobacion
