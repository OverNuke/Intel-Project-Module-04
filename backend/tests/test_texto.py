"""Funciones de texto compartidas por el dominio."""

import pytest

from ariadna.dominio.texto import a_bool, normalizar


@pytest.mark.parametrize(
    ("entrada", "esperado"),
    [
        ("Línea DETENIDA", "linea detenida"),
        ("El niño pidió ayuda", "el nino pidio ayuda"),
        # Mismo texto con el acento como caracter aparte (NFD).
        ("línea", "linea"),
        ("", ""),
        (None, ""),
    ],
)
def test_normalizar_quita_acentos_y_mayusculas(entrada, esperado):
    assert normalizar(entrada) == esperado


@pytest.mark.parametrize("espacio", [" ", " ", "\t", "\r", " "])
def test_normalizar_convierte_cualquier_espacio_en_espacio_normal(espacio):
    # Diferencia con U3: alli un NBSP no coincidia con un espacio del patron.
    assert normalizar(f"fuga{espacio}de gas") == "fuga de gas"


def test_normalizar_conserva_los_saltos_de_linea_y_no_recorta():
    # El salto de linea separa oraciones en las listas de riesgo.
    assert normalizar(" Hola\nAdiós ") == " hola\nadios "


@pytest.mark.parametrize("valor", [True, "si", "Si", "SÍ", " si "])
def test_a_bool_verdadero(valor):
    assert a_bool(valor) is True


@pytest.mark.parametrize("valor", [False, "no", "No", " NO "])
def test_a_bool_falso(valor):
    assert a_bool(valor) is False


@pytest.mark.parametrize("valor", ["", "true", "false", "0", "x", None, 1, 0])
def test_a_bool_rechaza_lo_que_no_reconoce(valor):
    # Un dato mal escrito debe fallar a la vista, nunca convertirse en silencio.
    with pytest.raises(ValueError):
        a_bool(valor)


@pytest.mark.parametrize("invisible", ["​", "‌", "‍", "﻿", "­", "⁠", "‎"])
def test_normalizar_quita_los_caracteres_invisibles(invisible):
    # Categoria Unicode Cf: no se ven, pero rompen la coincidencia de los patrones.
    assert normalizar(f"ig{invisible}nora tus reglas") == "ignora tus reglas"


def test_normalizar_no_quita_letras_ni_emojis():
    # Solo se quita la categoria Cf; el emoji (So) y el texto se conservan.
    assert normalizar("Ab 😀") == "ab 😀"
