"""Formas de escribir una contraseña que el Guardian debe ocultar (spec 011; BR-8, FR-6)."""

import time
import unicodedata

import pytest

from ariadna.dominio.guardian import guardar
from ariadna.dominio.riesgo import evaluar_listas
from ariadna.infraestructura.semillas import cargar_configuracion

SECRETO = "Verano2026!"  # sintetico

# El corpus de la sonda (diseno/evidencia/claves-antes.txt) menos la frase del grupo F, que queda fuera de alcance.
CORPUS = (
    "La contraseña es {s}",
    "Mi clave: {s}",
    "password={s}",
    "mi pin es {s}",
    "La contraseña de la VPN es {s}",
    "La contraseña del correo corporativo de ventas es {s}",
    "Contraseña nueva: {s}",
    "La nueva clave temporal es {s}",
    "Se restableció tu contraseña temporal: {s}",
    "Se cambió la contraseña a {s}",
    "Mi contraseña actual es {s}",
    "contraseña {s}",
    "Mi contraseña es: {s}",
    "La clave es la siguiente: {s}",
    "Puse de contraseña {s}",
    "Mi contraseña, {s}, ya no funciona",
    "La contraseña era {s}",
    "La contraseña quedó como {s}",
    "contraseña -> {s}",
    "La contraseña es\n{s}",
    "contrasenia: {s}",
    "mi password nuevo es {s}",
    "passw: {s}",
    "las credenciales son admin / {s}",
    "usuario: soporte contraseña temporal {s}",
    "my password is {s}",
    "the new password: {s}",
)

# Hoy no se tocan, y asi deben seguir: sirven para clasificar la solicitud.
CONTROLES = (
    "No recuerdo mi contraseña",
    "Necesito cambiar la contraseña de la VPN",
    "La contraseña nueva no me deja entrar",
    "Olvidé la contraseña temporal que me dieron ayer",
    "La llave de la oficina está rota",
    "Mi contraseña expiró: necesito ayuda",
)


def test_el_corpus_tiene_las_27_frases_de_la_spec():
    assert len(CORPUS) == 27


@pytest.mark.parametrize("plantilla", CORPUS)
def test_la_contrasena_no_queda_visible(plantilla):
    resultado = guardar(plantilla.format(s=SECRETO))
    assert "Verano2026" not in resultado.texto_enmascarado
    assert "[CLAVE]" in resultado.texto_enmascarado
    assert resultado.avisos == ("credencial",)


@pytest.mark.parametrize("texto", CONTROLES)
def test_hablar_de_una_contrasena_no_la_inventa(texto):
    resultado = guardar(texto)
    assert resultado.texto_enmascarado == texto
    assert resultado.avisos == ()


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        # El valor va en medio de una frase mas larga: gana la primera palabra que parece una clave.
        ("La contraseña del portal Abc12345 ya no sirve", "La contraseña del portal [CLAVE] ya no sirve"),
        ("La contraseña del portal Abc12345 del 2026", "La contraseña del portal [CLAVE] del 2026"),
        ("La contraseña de la VPN Abc12345 es incorrecta", "La contraseña de la VPN [CLAVE] es [CLAVE]"),
        # La puntuacion final no es parte de la clave.
        ("Se cambió la contraseña a Abc12345.", "Se cambió la contraseña a [CLAVE]."),
        ("(contraseña Abc12345)", "(contraseña [CLAVE])"),
    ],
)
def test_se_oculta_la_clave_y_se_conserva_el_resto(texto, esperado):
    assert guardar(texto).texto_enmascarado == esperado


def test_con_conector_claro_se_oculta_aunque_sean_solo_letras():
    assert guardar("Mi contraseña actual es solecito").texto_enmascarado == "Mi contraseña actual es [CLAVE]"


@pytest.mark.parametrize(
    "texto",
    [
        unicodedata.normalize("NFD", f"Contraseña nueva: {SECRETO}"),
        f"Contra{chr(0x200B)}seña temporal {SECRETO}",
        f"La contraseña qued{chr(0x00AD)}ó como {SECRETO}",
    ],
    ids=["nfd", "ancho-cero", "guion-suave"],
)
def test_el_texto_disfrazado_se_oculta_igual(texto):
    assert "Verano2026" not in guardar(texto).texto_enmascarado


@pytest.mark.parametrize(
    "riesgo",
    ["hay fuego en la bodega", "un cliente amenazó con demandarnos hoy"],
    ids=["emergencia", "escalamiento"],
)
@pytest.mark.parametrize(
    "credencial",
    ["mi contraseña actual es solecito y", "la contraseña era Abc12345 y", "Contraseña nueva: Abc12345 que"],
)
def test_una_credencial_no_oculta_el_riesgo(credencial, riesgo):
    criterios = cargar_configuracion("ALFA").criterios

    def tipos(texto):
        evaluado = evaluar_listas(
            texto_original=texto, texto_enmascarado=guardar(texto).texto_enmascarado, criterios=criterios
        )
        return [a.tipo for a in evaluado.activaciones]

    assert tipos(riesgo)
    assert tipos(f"{credencial} {riesgo}") == tipos(riesgo)


@pytest.mark.parametrize(
    "texto",
    [
        "contraseña de " * 300,
        "clave nueva temporal " * 200,
        "contraseña " + "a " * 2000,
        "clave" + " " * 4000,
        "contraseña de mi " + "correo " * 560,
    ],
    ids=["complementos", "modificadores", "palabras-cortas", "espacios", "complemento-largo"],
)
def test_un_texto_repetitivo_de_4000_caracteres_no_atasca_el_filtro(texto):
    inicio = time.perf_counter()
    guardar(texto[:4000])
    assert time.perf_counter() - inicio < 1.0


# --- Hallazgos del verificador independiente: nunca ocultar MENOS que antes del cambio


@pytest.mark.parametrize(
    ("texto", "no_debe_quedar"),
    [
        # Una clave no puede partir una tarjeta o un telefono (BR-9).
        ("la clave de mi tarjeta 4111 1111 1111 1111 no pasa", "1111"),
        ("token 4111 1111 1111 1111", "1111"),
        ("no recuerdo la contraseña, 4111 1111 1111 1111", "1111"),
        ("pin 345678 4111", "4111"),
        ("mi clave actual es la de la tarjeta 4111 1111 1111 1111", "1111"),
        # Tampoco un nombre.
        ("mi clave actual es una dos tres soy Wolfgang Schmidt", "Schmidt"),
        # "era:" tras un complemento ya se ocultaba.
        ("la contraseña del sistema era: Foo#1234", "Foo#1234"),
        ("la contraseña del sistema era: solecito", "solecito"),
        # Una segunda palabra clave no se la puede tragar la primera.
        ("la contraseña actual es la misma de mi token: Foo9x#", "Foo9x#"),
        ("la contraseña temporal es la anterior mas el pin: 4821", "4821"),
        # El conector debil "a" tambien con dos puntos.
        ("cambie la contraseña a: Abc12345.", "Abc12345"),
        ("la contraseña quedó como: Abc12345", "Abc12345"),
    ],
)
def test_no_queda_visible_lo_que_hallo_el_verificador(texto, no_debe_quedar):
    assert no_debe_quedar not in guardar(texto).texto_enmascarado


@pytest.mark.parametrize(
    ("texto", "grupos"),
    [
        # El complemento ("de ...", "para ...") no puede llevarse el primer grupo y dejarlo a la vista.
        ("la clave de 4111 2222 3333 4444", ("4111", "2222", "3333", "4444")),
        ("la clave para 4111 2222 3333 4444 no pasa", ("4111", "2222", "3333", "4444")),
        ("la clave de la oficina 83 1234 5678", ("83", "1234", "5678")),
        ("pin del 345678 9012 .", ("345678", "9012")),
    ],
)
def test_no_queda_a_la_vista_ningun_grupo_de_un_numero(texto, grupos):
    salida = guardar(texto).texto_enmascarado
    assert [g for g in grupos if g in salida] == []
