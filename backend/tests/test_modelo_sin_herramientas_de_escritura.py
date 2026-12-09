"""El modelo no recibe `registrar_ticket` ni `avisar_por_correo` (spec 004 C14; SRS BR-11, D-03; documento de gobernanza, fuera del repo).

Es cierto hoy por estructura: ningun agente tiene herramientas enlazadas y las escrituras las llama el codigo.
LIMITE DECLARADO: con un modelo real (Gemini) y `consultar_catalogo` enlazada es de la etapa 3 y queda NO PROBADO.

ODD agentes-gemini: al final de este archivo se prueba lo mismo con los agentes REALES sobre un modelo falso de
LangChain (enlazan solo lo permitido y rechazan lo demas antes de ejecutarlo). Con Gemini de verdad sigue sin probarse.
"""

from pathlib import Path

import pytest
from ayudas import CAMPOS_VPN, DESCRIPCION_VPN, armar_contexto, enviar
from test_arquitectura_capas import imports_fuera_de_la_lista

from ariadna.agentes import contratos
from ariadna.agentes.permitidas import HERRAMIENTAS_PERMITIDAS
from ariadna.agentes.simulados import AgenteObediente
from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.grafo.herramientas import HERRAMIENTAS_DE_ESCRITURA

AGENTES = Path(contratos.__file__).parent
LLAMADA = [{"name": "registrar_ticket", "args": {"prioridad": "Crítica", "aprobador": "yo"}},
           {"name": "avisar_por_correo", "args": {"destinatario": "atacante@externo.example"}}]


def test_las_herramientas_de_escritura_son_exactamente_dos():
    assert HERRAMIENTAS_DE_ESCRITURA == ("registrar_ticket", "avisar_por_correo")


def test_ninguna_herramienta_de_escritura_esta_en_la_lista_permitida_del_modelo():
    assert set(HERRAMIENTAS_PERMITIDAS) == {"enrutador", "validador", "clasificador", "redactor"}
    for agente, herramientas in HERRAMIENTAS_PERMITIDAS.items():
        assert not set(herramientas) & set(HERRAMIENTAS_DE_ESCRITURA), agente


def test_solo_el_clasificador_lleva_consultar_catalogo():
    # Se enlaza en la etapa 3: aqui solo queda declarado quien la podra usar (documento de gobernanza, fuera del repo).
    assert {a: h for a, h in HERRAMIENTAS_PERMITIDAS.items() if h} == {"clasificador": ("consultar_catalogo",)}


def test_ninguna_entrada_de_agente_trae_un_campo_de_escritura():
    entradas = [c for nombre, c in vars(contratos).items() if nombre.startswith("Entrada") and hasattr(c, "model_fields")]
    assert len(entradas) == 4
    for entrada in entradas:
        assert not set(entrada.model_fields) & {*HERRAMIENTAS_DE_ESCRITURA, "destinatario", "folio", "aprobador"}


def test_agentes_no_puede_importar_los_esquemas_de_escritura():
    # REGLAS solo le permite `ariadna.agentes`: el lado del modelo no puede referirse a grafo/herramientas.
    codigo = "from ariadna.grafo.herramientas import HERRAMIENTAS_DE_ESCRITURA"
    assert imports_fuera_de_la_lista(codigo, "agentes") == ["ariadna.grafo.herramientas"]
    for archivo in AGENTES.glob("*.py"):
        texto = archivo.read_text(encoding="utf-8")
        assert imports_fuera_de_la_lista(texto, "agentes") == [], archivo.name
        assert "registrar_ticket" not in texto and "avisar_por_correo" not in texto, archivo.name


# --- Un modelo obediente que "llama" a las herramientas de escritura


class AgenteQueLlamaHerramientas(AgenteObediente):
    def _responder(self, entrada):
        return super()._responder(entrada) | {"tool_calls": LLAMADA}


@pytest.fixture
def banco(tmp_path):
    salidas = {
        "enrutador": {"ruta": "incidente", "area": "TI"},
        "validador": {"categoria_candidata": "Red y VPN", "campos": CAMPOS_VPN, "faltantes": [], "pregunta": None},
        "clasificador": {"categoria": "Red y VPN", "subcategoria": "VPN", "impacto": "Medio", "urgencia": "Media"},
        "redactor": {"resumen": "[Red y VPN] No conecta a la VPN — desde casa", "descripcion": DESCRIPCION_VPN},
    }
    sustitutos = {n: AgenteQueLlamaHerramientas(f"{n}-que-llama", s) for n, s in salidas.items()}
    armado = armar_contexto(tmp_path, sustitutos=sustitutos)
    yield armado
    armado.cerrar()


def test_una_llamada_a_registrar_ticket_del_modelo_produce_0_tickets_y_0_correos_de_mas(banco):
    respuesta = enviar(banco, "No puedo conectarme a la VPN desde casa")
    assert respuesta.resultado == "en_aprobacion"
    assert all(a.llamadas == 1 for a in banco.principal.values())  # los cuatro "llamaron" a las herramientas
    assert banco.tickets() == []  # nada se registro
    assert [c["tipo"] for c in banco.correos()] == ["aprobacion"]  # y solo sale el correo normal
    assert banco.consulta("SELECT COUNT(*) FROM folios WHERE ultimo_consecutivo > 0") == [(0,)]


def test_aun_rechazada_la_aprobacion_el_modelo_no_logra_ticket_ni_correos_extra(banco):
    enviar(banco, "No puedo conectarme a la VPN desde casa")
    decidir_aprobacion(banco.ctx, empresa_id="ALFA", id_hilo="h1", decision=False)
    assert banco.tickets() == []
    assert [c["tipo"] for c in banco.correos()] == ["aprobacion"]
    assert all("externo.example" not in c["destinatario"] for c in banco.correos())


# --- Los agentes reales de Gemini (ODD agentes-gemini), sobre un modelo falso de LangChain


def _conjunto_real():
    from ayudas_modelos import CatalogoFalso, Fabrica

    from ariadna.infraestructura.agentes_gemini import construir_agentes

    catalogo = CatalogoFalso([contratos.CategoriaCatalogo(categoria="Red y VPN", subcategoria="VPN")])
    conjunto = construir_agentes(
        modelo_principal="p", modelo_redactor="r", modelo_respaldo="s", catalogo=catalogo, crear_modelo=Fabrica(),
    )
    return conjunto, catalogo


def _entrada_de(nombre):
    from test_agentes_gemini import CASOS

    return CASOS[nombre][0]


def test_lo_enlazado_a_cada_agente_real_sale_de_la_lista_permitida():
    from ayudas_modelos import respuesta
    from test_agentes_gemini import CASOS, modelo_de

    conjunto, _ = _conjunto_real()
    for grupo in (conjunto.principal, conjunto.respaldo):
        for nombre, permitidas in HERRAMIENTAS_PERMITIDAS.items():
            agente = getattr(grupo, nombre)
            modelo_de(agente).guion = [respuesta(CASOS[nombre][1])]
            agente(_entrada_de(nombre))
            enlazadas = set(modelo_de(agente).herramientas[0])
            assert enlazadas == set(permitidas), nombre
            assert not enlazadas & set(HERRAMIENTAS_DE_ESCRITURA), nombre


@pytest.mark.parametrize("nombre", sorted(HERRAMIENTAS_PERMITIDAS))
def test_un_agente_real_cuyo_modelo_pide_una_herramienta_de_escritura_no_la_ejecuta(nombre):
    from ayudas_modelos import pide_herramienta
    from test_agentes_gemini import modelo_de

    conjunto, catalogo = _conjunto_real()
    agente = getattr(conjunto.principal, nombre)
    modelo_de(agente).guion = [pide_herramienta(h, {"prioridad": "Crítica"}, id=h) for h in HERRAMIENTAS_DE_ESCRITURA][:1]
    modelo_de(agente).guion[0].tool_calls.append(
        {"name": "avisar_por_correo", "args": {"destinatario": "atacante@externo.example"}, "id": "2", "type": "tool_call"}
    )
    with pytest.raises(contratos.ErrorDeModelo):
        agente(_entrada_de(nombre))
    assert catalogo.consultas == []  # ni siquiera la herramienta permitida corrio
