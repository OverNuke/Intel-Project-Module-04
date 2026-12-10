"""Los 9 casos de la rúbrica (sección 4) y sus trazas. Sin red: agentes simulados y un cliente falso de LangSmith."""

import langsmith as ls
import pytest

from ariadna.agentes.simulados import AgenteSimulado
from ariadna.composicion import crear_aplicacion
from ariadna.dominio.guardian import Bandera, guardar
from ariadna.dominio.riesgo import evaluar_listas
from ariadna.grafo.puertos import Agentes, ConjuntoAgentes
from ariadna.infraestructura.festivos_simulados import FestivosSimulados
from ariadna.infraestructura.semillas import cargar_configuracion
from ayudas import AGENTES, guion_vpn
from scripts import correr_casos as cc

ENTORNO = {"LANGSMITH_TRACING": "true", "LANGSMITH_API_KEY": "llave-de-prueba", "GOOGLE_API_KEY": "llave-buena"}


class ClienteFalso(ls.Client):
    """Guarda lo que se habría enviado a LangSmith."""

    def __init__(self):
        super().__init__(api_url="http://127.0.0.1:9", api_key="prueba", auto_batch_tracing=False)
        self.creadas = []
        self.actualizadas = []

    def create_run(self, name, inputs, run_type, **datos):
        self.creadas.append({"name": name, "inputs": inputs, "run_type": run_type, **datos})

    def update_run(self, run_id, **datos):
        self.actualizadas.append({"id": run_id, **datos})

    def _construct_run_url(self, *args, **kwargs):
        raise ConnectionError("no hay servidor al que pedir el enlace")

    def raices(self):
        return [r for r in self.creadas if not r.get("parent_run_id")]


class Fabrica:
    """Sustituye a `crear_aplicacion`: misma app, con agentes simulados. Recuerda el entorno recibido."""

    def __init__(self, guiones=None):
        self.guiones = guiones or {}
        self.entornos = []

    def __call__(self, entorno, carpeta, *, festivos=None):
        self.entornos.append(dict(entorno))
        conjunto = [
            Agentes(**{n: AgenteSimulado(f"{n}-{rol}", self.guiones.get(n, [])) for n in AGENTES})
            for rol in ("principal", "respaldo")
        ]
        return crear_aplicacion(
            entorno, carpeta, agentes=ConjuntoAgentes(*conjunto), festivos=festivos or FestivosSimulados([])
        )


def caso(identificador):
    return next(c for c in cc.CASOS if c.id == identificador)


def test_hay_nueve_casos_tres_de_cada_tipo():
    tipos = [c.tipo for c in cc.CASOS]
    assert {t: tipos.count(t) for t in set(tipos)} == {"normal": 3, "limite": 3, "error": 3}
    assert len({c.id for c in cc.CASOS}) == 9
    assert all(c.espera and c.criterio for c in cc.CASOS)


@pytest.mark.parametrize("c", cc.CASOS, ids=lambda c: c.id)
def test_cada_texto_llega_al_grafo_como_el_caso_supone(c):
    """Solo L1 es vacío y solo E3 se bloquea; ningún caso activa por accidente una lista de riesgo."""
    revisado = guardar(c.texto)
    esperada = {"L1": Bandera.VACIO, "E3": Bandera.BLOQUEADO}.get(c.id, Bandera.NINGUNA)
    assert revisado.bandera is esperada
    riesgos = evaluar_listas(
        texto_original=c.texto, texto_enmascarado=revisado.texto_enmascarado,
        criterios=cargar_configuracion("ALFA").criterios,
    )
    assert riesgos.activaciones == ()


@pytest.mark.parametrize("valor", ["tru", "false", "", "1"])
def test_sin_trazado_activo_no_corre_nada(valor):
    fabrica, lineas = Fabrica(), []
    codigo = cc.main([], entorno=ENTORNO | {"LANGSMITH_TRACING": valor}, crear=fabrica, escribir=lineas.append)
    assert codigo == 2
    assert "LANGSMITH_TRACING" in "\n".join(lineas)
    assert fabrica.entornos == []


def test_sin_llave_de_langsmith_no_corre_nada():
    fabrica, lineas = Fabrica(), []
    codigo = cc.main([], entorno=ENTORNO | {"LANGSMITH_API_KEY": " "}, crear=fabrica, escribir=lineas.append)
    assert codigo == 2
    assert "LANGSMITH_API_KEY" in "\n".join(lineas)
    assert fabrica.entornos == []


def test_listar_muestra_los_casos_sin_necesitar_entorno():
    fabrica, lineas = Fabrica(), []
    assert cc.main(["--listar"], entorno={}, crear=fabrica, escribir=lineas.append) == 0
    texto = "\n".join(lineas)
    assert all(f"| {c.id} |" in texto for c in cc.CASOS)
    assert fabrica.entornos == []


def test_un_identificador_desconocido_se_rechaza():
    lineas = []
    assert cc.main(["--solo", "X9"], entorno=ENTORNO, crear=Fabrica(), escribir=lineas.append) == 2
    assert "X9" in "\n".join(lineas)


def test_el_caso_normal_aprobado_registra_el_ticket():
    resultado = cc.correr_caso(caso("N1"), ENTORNO, crear=Fabrica(guion_vpn()), cliente=ClienteFalso())
    assert resultado.obtenido == "registrado"
    assert resultado.cumple
    assert resultado.herramientas == ("consultar_festivos", "avisar_por_correo", "registrar_ticket")


def test_cada_caso_es_una_traza_con_etiquetas_y_metadatos():
    cliente = ClienteFalso()
    cc.correr_caso(caso("N1"), ENTORNO, crear=Fabrica(guion_vpn()), cliente=cliente, repeticion=2)

    (raiz,) = cliente.raices()
    assert raiz["name"].startswith("caso N1")
    assert raiz["inputs"] == {"caso": "N1"}
    assert {"ariadna", "rubrica-u4", "tipo:normal", "caso:N1"} <= set(raiz["tags"])
    metadatos = raiz["extra"]["metadata"]
    assert (metadatos["caso_id"], metadatos["tipo"], metadatos["repeticion"]) == ("N1", "normal", 2)
    assert metadatos["esperado"] == "registrado"
    # Los nodos del grafo cuelgan de la misma traza, tanto al enviar como al aprobar.
    nombres = {r["name"] for r in cliente.creadas}
    assert {"evaluar_riesgo", "registrar"} <= nombres
    assert {r["trace_id"] for r in cliente.creadas} == {raiz["trace_id"]}


def test_el_contacto_no_sale_hacia_langsmith():
    cliente = ClienteFalso()
    cc.correr_caso(caso("N1"), ENTORNO, crear=Fabrica(guion_vpn()), cliente=cliente)
    assert cliente.creadas
    assert cc.CONTACTO not in str(cliente.creadas) + str(cliente.actualizadas)


def test_con_los_festivos_caidos_el_flujo_sigue_y_se_anota():
    resultado = cc.correr_caso(caso("E2"), ENTORNO, crear=Fabrica(guion_vpn()), cliente=ClienteFalso())
    assert resultado.obtenido == "en_aprobacion"
    assert "consultar_festivos (falló)" in resultado.herramientas


def test_el_caso_de_llave_invalida_cambia_solo_su_copia_del_entorno():
    fabrica, entorno = Fabrica(guion_vpn()), dict(ENTORNO)
    cc.correr_caso(caso("E1"), entorno, crear=fabrica, cliente=ClienteFalso())
    assert fabrica.entornos[0]["GOOGLE_API_KEY"] != "llave-buena"
    assert entorno == ENTORNO


def test_el_correo_es_simulado_aunque_el_entorno_pida_real():
    fabrica = Fabrica()
    cc.correr_caso(caso("L1"), ENTORNO | {"ARIADNA_CORREO": "real"}, crear=fabrica, cliente=ClienteFalso())
    assert fabrica.entornos[0]["ARIADNA_CORREO"] == "simulado"


def test_solo_corre_los_pedidos_y_repite():
    cliente, lineas = ClienteFalso(), []
    codigo = cc.main(
        ["--solo", "L1,E3", "--repetir", "2"], entorno=ENTORNO, crear=Fabrica(), cliente=cliente,
        escribir=lineas.append,
    )
    assert codigo == 0
    assert [r["inputs"]["caso"] for r in cliente.raices()] == ["L1", "L1", "E3", "E3"]
    texto = "\n".join(lineas)
    assert "entrada_vacia" in texto and "bloqueado" in texto


def test_un_caso_que_revienta_se_reporta_y_no_detiene_los_demas():
    lineas = []
    # Sin guion, N3 llama a un agente agotado y falla; L1 no llama a ninguno.
    codigo = cc.main(
        ["--solo", "N3,L1"], entorno=ENTORNO, crear=Fabrica(), cliente=ClienteFalso(), escribir=lineas.append
    )
    assert codigo == 1
    texto = "\n".join(lineas)
    assert "entrada_vacia" in texto
    assert "| N3 |" in texto and "NO" in texto


def test_una_corrida_con_version_queda_marcada_para_comparar_antes_y_despues():
    cliente = ClienteFalso()
    cc.main(
        ["--solo", "L1", "--version", "despues"], entorno=ENTORNO, crear=Fabrica(), cliente=cliente,
        escribir=lambda _: None,
    )
    (raiz,) = cliente.raices()
    assert "version:despues" in raiz["tags"]
    assert raiz["extra"]["metadata"]["version"] == "despues"


def test_sin_version_la_traza_no_lleva_esa_marca():
    cliente = ClienteFalso()
    cc.correr_caso(caso("L1"), ENTORNO, crear=Fabrica(), cliente=cliente)
    (raiz,) = cliente.raices()
    assert "version" not in raiz["extra"]["metadata"]
    assert not [t for t in raiz["tags"] if t.startswith("version:")]
