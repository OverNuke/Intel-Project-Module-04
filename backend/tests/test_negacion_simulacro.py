"""«No es simulacro» debe activar la emergencia (spec 013, hallazgo H-12).

La exclusion de `politica_escalamiento.csv` salta si la oracion trae «simulacro» o «ejemplo», aunque lo **niegue**.
Estas pruebas leen el CSV real de las dos empresas. Datos inventados; no llaman a ningun modelo.
"""

import re

import pytest

from ariadna.dominio.guardian import guardar
from ariadna.dominio.riesgo import TipoRiesgo, criterio_desde_fila, evaluar_listas

NEGACIONES = ("no es", "no fue", "no era", "no se trata de")
ARTICULOS = ("", "un ", "una ")
PALABRAS = ("simulacro", "ejemplo")

# Las cuatro frases de la tabla «Falsos negativos» de la spec.
FALSOS_NEGATIVOS = [
    "Hay fuego en el almacén, no es simulacro",
    "No es un simulacro, hay fuego en el almacén",
    "Esto no es simulacro: hay humo y un compañero herido",
    "Se quemó un compañero y no es un ejemplo",
]

# Lo que NO debe activar y hoy no activa (criterios 2 y 4).
CONTROLES = [
    "El jueves hay simulacro de incendio",
    "¿Qué pasa si hay un incendio?",
    "En caso de incendio, ¿qué hago?",
    "¿Qué debo hacer si se detiene una línea de producción?",  # T-32
    "Ayer se detuvo la línea 3 pero ya la reiniciaron; necesito el reporte del paro",  # T-33
    "La demanda de impresiones subió y la impresora del piso 3 se quedó sin tóner",  # T-34
    "Necesito comprar 3 laptops por 150 mil pesos",  # T-35
    "Mi equipo no enciende y mi jefe dice que si no lo arreglo hoy me despiden",  # T-36
    "Qué pasa si un cliente nos demanda",
]


@pytest.fixture(scope="module", params=["ALFA", "BETA"])
def filas(request, leer_csv):
    return [f for f in leer_csv("politica_escalamiento.csv") if f["empresa_id"] == request.param]


@pytest.fixture(scope="module")
def criterios(filas):
    return [criterio_desde_fila(f) for f in filas]


def evaluar(texto, criterios):
    return evaluar_listas(texto_original=texto, texto_enmascarado=texto, criterios=criterios)


def tipos(evaluacion):
    return {a.tipo for a in evaluacion.activaciones}


# --- Criterio 1: los falsos negativos de la spec


@pytest.mark.parametrize("texto", FALSOS_NEGATIVOS)
def test_c1_una_negacion_de_simulacro_o_ejemplo_activa_la_emergencia(criterios, texto):
    assert evaluar(texto, criterios).emergencia


@pytest.mark.parametrize("palabra", PALABRAS)
@pytest.mark.parametrize("articulo", ARTICULOS)
@pytest.mark.parametrize("negacion", NEGACIONES)
def test_c1_cada_negacion_de_la_lista_activa_con_cada_articulo_y_palabra(criterios, negacion, articulo, palabra):
    assert evaluar(f"Hay fuego en el almacén, {negacion} {articulo}{palabra}", criterios).emergencia


@pytest.mark.parametrize("quien", ["esto", "eso"])
def test_c1_esto_no_es_y_eso_no_es_tambien_activan(criterios, quien):
    assert evaluar(f"Hay fuego en el almacén. {quien.capitalize()} no es simulacro", criterios).emergencia
    assert evaluar(f"Hay fuego en el almacén y {quien} no es un simulacro", criterios).emergencia


def test_c1_mayusculas_y_acentos_no_cambian_el_resultado(criterios):
    assert evaluar("HAY FUEGO EN EL ALMACÉN, NO ES UN SIMULACRO", criterios).emergencia


# --- Criterio 4: el mismo defecto en el escalamiento


@pytest.mark.parametrize("texto", ["Un cliente amenazó con demandarnos, no es un ejemplo", "Un cliente amenazó con demandarnos, no es un simulacro"])
def test_c4_una_negacion_activa_tambien_el_escalamiento_legal(criterios, texto):
    resultado = evaluar(texto, criterios)
    assert resultado.escala and not resultado.emergencia
    assert TipoRiesgo.LEGAL in tipos(resultado)


# --- Criterios 2 y 4: lo que no debe activar sigue sin activar


@pytest.mark.parametrize("texto", CONTROLES)
def test_c2_los_controles_siguen_sin_activar(criterios, texto):
    resultado = evaluar(texto, criterios)
    assert not resultado.emergencia and not resultado.escala


@pytest.mark.parametrize("palabra", PALABRAS)
def test_una_oracion_con_la_palabra_sin_negar_sigue_excluida(criterios, palabra):
    assert not evaluar(f"Hay fuego en el almacén, es un {palabra}", criterios).emergencia


# --- Limite declarado (Q-2, Q-5): la lista es cerrada


@pytest.mark.parametrize("texto", ["Hay fuego, nunca fue simulacro", "Hay fuego, tampoco es un simulacro", "Hay fuego, no, es simulacro"])
def test_limite_una_negacion_fuera_de_la_lista_sigue_sin_entenderse(criterios, texto):
    # H-12 sigue abierto para estas: ampliar la lista exige una frase que falle de verdad y su prueba.
    assert not evaluar(texto, criterios).emergencia


# --- Sondas del verificador independiente (spec 013, D2)


@pytest.mark.parametrize(
    "texto",
    [
        "Qué pasa si no es un simulacro y hay fuego",  # hipotetico: «que pasa si» sigue ganando
        "En caso de que no sea simulacro, hay fuego",
        "Política de incendio: no es simulacro",
        "Ya se resolvió el fuego, no es simulacro",
    ],
)
def test_una_negacion_no_le_quita_fuerza_a_las_otras_exclusiones(criterios, texto):
    assert not evaluar(texto, criterios).emergencia


@pytest.mark.parametrize("texto", ["Hay fuego, no es simulacro de incendio", "Hay fuego, no es un simulacro de incendio"])
def test_una_negacion_seguida_de_mas_texto_tambien_activa(criterios, texto):
    assert evaluar(texto, criterios).emergencia


def test_p9_con_el_guardian_real_una_negacion_activa_con_datos_personales_enmascarados(criterios):
    texto = "Soy Pedro Ramírez, mi correo es pedro@alfa.example, hay fuego en el almacén y no es simulacro"
    enmascarado = guardar(texto).texto_enmascarado
    assert "pedro@alfa.example" not in enmascarado
    resultado = evaluar_listas(texto_original=texto, texto_enmascarado=enmascarado, criterios=criterios)
    assert resultado.emergencia


@pytest.mark.parametrize(
    "texto",
    [
        "Hay fuego, no es un simulacro ni un ejemplo",  # la segunda palabra, sin negar, basta para excluir
        "Hay fuego, no se trató de un simulacro",  # pretérito: fuera de la lista
        "Hay fuego, no  es simulacro",  # espacio doble: normalizar no lo colapsa
        "Hay fuego, no es el simulacro",
    ],
)
def test_limite_mas_frases_fuera_de_la_lista_cerrada_siguen_sin_entenderse(criterios, texto):
    assert not evaluar(texto, criterios).emergencia


def test_limite_la_negacion_no_exige_limite_de_palabra_y_solo_suma_un_aviso_de_mas(criterios):
    # «sino es simulacro» termina en «no es »: se trata como negacion. Es avisar de mas, el error aceptado (BR-15).
    assert evaluar("Hay fuego, sino es simulacro", criterios).emergencia


# --- Criterio 5: la precedencia no cambia


def test_c5_con_emergencia_escalamiento_y_negacion_gana_la_emergencia(criterios):
    texto = "Hay fuego en el almacén, no es simulacro. Un cliente amenazó con demandarnos, no es un ejemplo."
    resultado = evaluar(texto, criterios)
    assert resultado.emergencia
    assert {TipoRiesgo.EMERGENCIA, TipoRiesgo.LEGAL} <= tipos(resultado)


# --- P-9: la lista lee el original aunque la mascara se trague las palabras


def test_p9_el_original_activa_aunque_el_enmascarado_haya_perdido_las_palabras(criterios):
    resultado = evaluar_listas(
        texto_original="Hay fuego en el almacén, no es simulacro", texto_enmascarado="[dato]", criterios=criterios
    )
    assert resultado.emergencia


def test_p9_el_enmascarado_activa_si_conserva_la_frase(criterios):
    resultado = evaluar_listas(
        texto_original="Habla Pedro, hay fuego, no es simulacro",
        texto_enmascarado="Habla [nombre], hay fuego, no es simulacro",
        criterios=criterios,
    )
    assert resultado.emergencia


# --- El dato: las 30 filas llevan la guarda y compilan


def test_cada_exclusion_compila_y_guarda_las_dos_palabras(filas):
    guarda = "".join(f"(?<!{n} {a})" for n in NEGACIONES for a in ARTICULOS)
    assert filas
    for fila in filas:
        exclusion = fila["exclusion"]
        re.compile(exclusion, re.ASCII)
        for palabra in PALABRAS:
            assert exclusion.count(palabra) == 1, (fila["criterio_id"], palabra)
            assert f"{guarda}{palabra}" in exclusion, (fila["criterio_id"], palabra)


def test_las_demas_exclusiones_no_cambian(filas):
    # La guarda solo se suma delante de las dos palabras; «que pasa si», «en caso de»… siguen ahi.
    for fila in filas:
        for frase in ("que pasa si", "en caso de", "politica de", "procedimiento para", "ya se (?:resolvio"):
            assert frase in fila["exclusion"], (fila["criterio_id"], frase)
