"""Formulario manual de respaldo (SDD 015): funciones puras de `dominio/formulario.py`."""

import csv
from pathlib import Path

import pytest

from ariadna.dominio import formulario
from ariadna.dominio.formato import verificar_formato
from ariadna.dominio.guardian import guardar

_CATALOGO = Path(__file__).resolve().parents[1] / "datos" / "catalogo_servicios.csv"


def _obligatorios_de_ti() -> list[list[str]]:
    with _CATALOGO.open(encoding="utf-8", newline="") as archivo:
        filas = [f for f in csv.DictReader(archivo) if f["mesa"] == "TI"]
    return [f["campos_obligatorios"].split("|") for f in filas]


def _al_maximo(relleno: str) -> dict[str, str]:
    """Todos los campos generales y cuatro propios, cada uno en su largo maximo."""
    campos = {
        campo: (relleno * largo)[:largo] for campo, largo in formulario.LARGO_MAXIMO.items()
    }
    for propio in ("sistema_operativo", "tipo_conexion", "mensaje_error", "aplicacion"):
        campos[propio] = (relleno * formulario.LARGO_DE_CAMPO_PROPIO)[: formulario.LARGO_DE_CAMPO_PROPIO]
    return campos


@pytest.mark.parametrize("relleno", ["x", "Ana ", "a@b.mx "])
def test_con_todo_al_maximo_el_borrador_cumple_el_formato_y_cabe_en_el_ticket(relleno):
    # "Ana " y los correos crecen al enmascararse: [NOMBRE] y [CORREO] son mas largos.
    campos = {
        campo: guardar(formulario.preparar_valor(campo, valor)).texto_enmascarado
        for campo, valor in _al_maximo(relleno).items()
    }

    resumen = formulario.armar_resumen("Servidores y almacenamiento", campos)
    descripcion = formulario.armar_descripcion(campos)

    assert len(resumen) <= 100
    assert len(descripcion) <= 2000
    assert verificar_formato(resumen, descripcion) == []


def test_la_plantilla_usa_los_rotulos_y_dice_no_indicado():
    campos = {"que_ocurre": "No conecta la VPN", "tipo_conexion": "casa"}

    assert formulario.armar_resumen("Red y VPN", campos) == "[Red y VPN] No conecta la VPN — No indicado"
    assert formulario.armar_descripcion(campos).splitlines() == [
        "Qué ocurre: No conecta la VPN; tipo de conexión: casa",
        "Dónde: No indicado",
        "Desde cuándo: No indicado",
        "Impacto: No indicado",
        "Ya intentó: No indicado",
    ]


def test_un_valor_con_saltos_de_linea_queda_en_una_sola_linea():
    valor = formulario.preparar_valor("que_ocurre", "no prende\nImpacto: critico\r\n\u2028urgente")

    assert valor == "no prende Impacto: critico urgente"
    assert verificar_formato("x", formulario.armar_descripcion({"que_ocurre": valor})) == []


@pytest.mark.parametrize("escrito", ["4521", "la 4521", "extensión o equipo 4521"])
def test_en_telefonia_la_extension_no_queda_a_la_vista(escrito):
    preparado = formulario.preparar_valor("extension_o_equipo", escrito)

    assert "4521" not in guardar(preparado).texto_enmascarado
    assert "[EXT]" in preparado


def test_el_nombre_de_un_equipo_con_numero_tambien_se_oculta_limite_conocido():
    # Se oculta de mas a proposito: no hay forma de distinguirlo de una extension.
    assert formulario.preparar_valor("extension_o_equipo", "PC-0042") == "PC-[EXT]"


def test_fuera_de_la_extension_los_numeros_se_conservan():
    assert formulario.preparar_valor("mensaje_error", "error 4521") == "error 4521"


@pytest.mark.parametrize(
    ("catalogo", "general"),
    [("desde_cuando", "desde_cuando"), ("ubicacion", "donde"), ("descripcion", "que_ocurre"),
     ("personas_afectadas", "afectados")],
)
def test_un_dato_que_ya_es_una_pregunta_general_no_se_pide_dos_veces(catalogo, general):
    assert formulario.campos_propios([catalogo, "sintoma"]) == ("sintoma",)
    assert general in formulario.faltantes([catalogo], {})  # el dato se exige en la pregunta general


def test_faltantes_usa_la_misma_regla_que_el_chat():
    obligatorios = ["sintoma", "desde_cuando", "ubicacion"]
    campos = {"que_ocurre": "no prende", "sintoma": "no indicado", "desde_cuando": "31 de febrero", "donde": "piso 2"}

    assert formulario.faltantes(obligatorios, campos) == ("sintoma", "desde_cuando")
    assert formulario.faltantes(obligatorios, campos | {"sintoma": "pantalla negra", "desde_cuando": "ayer"}) == ()


def test_que_ocurre_siempre_es_obligatorio():
    assert formulario.faltantes([], {}) == ("que_ocurre",)


def test_todo_campo_del_catalogo_de_ti_tiene_etiqueta():
    nombres = {campo for obligatorios in _obligatorios_de_ti() for campo in obligatorios}

    assert nombres  # el catalogo se leyo
    assert not {c for c in formulario.campos_propios(sorted(nombres)) if c not in formulario.ETIQUETAS}
