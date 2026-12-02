"""Formato del ticket (FR-18, NFR-37): resumen de hasta 100 caracteres y 5 lineas rotuladas."""

import pytest

from ariadna.dominio.formato import ROTULOS, verificar_formato

RESUMEN = "[Red y VPN] No conecta la VPN — oficina"


def descripcion(**cambios):
    valores = {
        "Qué ocurre:": "No conecta a la VPN",
        "Dónde:": "Oficina central",
        "Desde cuándo:": "Desde esta mañana",
        "Impacto:": "No puede trabajar",
        "Ya intentó:": "Reiniciar el equipo",
    }
    valores.update({rotulo: valor for rotulo, valor in cambios.items()})
    return "\n".join(f"{rotulo} {valor}".rstrip() for rotulo, valor in valores.items())


def test_los_rotulos_estan_en_el_orden_del_anexo_g2():
    assert ROTULOS == ("Qué ocurre:", "Dónde:", "Desde cuándo:", "Impacto:", "Ya intentó:")


def test_un_ticket_bien_formado_no_tiene_problemas():
    assert verificar_formato(RESUMEN, descripcion()) == []


def test_no_indicado_es_un_valor_valido():
    todo = {rotulo: "No indicado" for rotulo in ROTULOS}
    assert verificar_formato(RESUMEN, descripcion(**todo)) == []


@pytest.mark.parametrize(("largo", "valido"), [(99, True), (100, True), (101, False)])
def test_el_resumen_tiene_como_maximo_100_caracteres(largo, valido):
    problemas = verificar_formato("x" * largo, descripcion())
    assert (problemas == []) is valido
    if not valido:
        assert any("100" in p and "resumen" in p.lower() for p in problemas)


@pytest.mark.parametrize("resumen", ["", "   ", None])
def test_un_resumen_vacio_falla(resumen):
    assert any("resumen" in p.lower() for p in verificar_formato(resumen, descripcion()))


@pytest.mark.parametrize("rotulo", ROTULOS)
def test_si_falta_una_linea_dice_cual(rotulo):
    lineas = [l for l in descripcion().split("\n") if not l.startswith(rotulo)]
    problemas = verificar_formato(RESUMEN, "\n".join(lineas))
    assert any(rotulo in p and "falta" in p.lower() for p in problemas)


def test_una_linea_repetida_falla():
    texto = descripcion() + "\nDónde: Otro lugar"
    problemas = verificar_formato(RESUMEN, texto)
    assert any("Dónde:" in p and "repet" in p.lower() for p in problemas)


def test_lineas_fuera_de_orden_fallan():
    lineas = descripcion().split("\n")
    lineas[0], lineas[1] = lineas[1], lineas[0]
    problemas = verificar_formato(RESUMEN, "\n".join(lineas))
    assert any("orden" in p.lower() for p in problemas)


@pytest.mark.parametrize("vacio", ["", "   "])
def test_un_valor_vacio_falla_y_dice_cual(vacio):
    problemas = verificar_formato(RESUMEN, descripcion(**{"Impacto:": vacio}))
    assert any("Impacto:" in p and "vac" in p.lower() for p in problemas)


def test_una_linea_sin_rotulo_falla():
    problemas = verificar_formato(RESUMEN, descripcion() + "\nTambién pasa otra cosa")
    assert any("rótulo" in p.lower() for p in problemas)


def test_las_lineas_en_blanco_entre_rotulos_no_cuentan():
    texto = descripcion().replace("\n", "\n\n")
    assert verificar_formato(RESUMEN, texto) == []


@pytest.mark.parametrize("texto", ["", "   ", None])
def test_una_descripcion_vacia_falla_con_todos_los_rotulos_faltantes(texto):
    problemas = verificar_formato(RESUMEN, texto)
    assert len([p for p in problemas if "falta" in p.lower()]) == len(ROTULOS)


def test_no_inventa_ni_corrige_datos():
    # Es solo una verificacion: devuelve problemas, nunca un texto nuevo.
    assert isinstance(verificar_formato("x" * 150, ""), list)
