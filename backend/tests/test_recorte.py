"""`recortar`: acota un texto libre con una marca visible (spec 004 N-3; apoya C13)."""

import pytest

from ariadna.dominio.recorte import MARCA, recortar


def test_la_marca_es_visible_y_dice_recortado():
    assert MARCA == "[…recortado]"


def test_si_cabe_devuelve_el_mismo_texto():
    assert recortar("hola", 10) == "hola"
    assert recortar("hola", 4) == "hola"  # justo en el maximo


def test_un_texto_vacio_cabe():
    assert recortar("", 0) == ""
    assert recortar("", 20) == ""


def test_si_no_cabe_mide_a_lo_sumo_el_maximo_y_termina_en_la_marca():
    resultado = recortar("a" * 500, 100)
    assert len(resultado) == 100
    assert resultado.endswith(MARCA)
    assert resultado == "a" * (100 - len(MARCA)) + MARCA


def test_un_caracter_de_mas_ya_recorta():
    resultado = recortar("a" * 101, 100)
    assert len(resultado) == 100 and resultado.endswith(MARCA)


def test_el_maximo_igual_a_la_marca_deja_solo_la_marca():
    assert recortar("a" * 50, len(MARCA)) == MARCA


@pytest.mark.parametrize("maximo", [0, 1, len(MARCA) - 1, -5])
def test_un_maximo_menor_que_la_marca_es_un_error_de_programacion(maximo):
    # Decidido aqui: no se devuelve una marca cortada ni un texto sin marca; el llamador se equivoco.
    with pytest.raises(ValueError, match="maximo"):
        recortar("a" * 50, maximo)


def test_un_texto_que_cabe_no_valida_un_maximo_menor_que_la_marca():
    # Si el texto ya cabe no hace falta ninguna marca, asi que el maximo no importa.
    assert recortar("", 0) == ""
    assert recortar("ab", 2) == "ab"
