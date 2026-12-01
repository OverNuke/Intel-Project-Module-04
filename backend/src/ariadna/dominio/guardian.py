"""Guardian: enmascara datos personales y credenciales antes de cualquier modelo.

Porta banco-contexto/codigo-modulo-03/nodo_guardian.js (FR-5, BR-8, BR-9).
Es un filtro por patrones: solo se puede afirmar para los patrones probados (H-6).

Criterio heredado de U3: enmascarar de mas es el error aceptable; dejar a la
vista parte de un dato, no.
"""

import re
import unicodedata
from dataclasses import dataclass

# Lista SINTETICA (BR-12). Debe coincidir con datos/nombres_sinteticos.json.
NOMBRES = (
    "Ana", "Luis", "María", "Maria", "Carlos", "Sofía", "Sofia", "Jorge", "Laura",
    "Pedro", "Lucía", "Lucia", "Miguel", "Elena", "Raúl", "Raul", "Patricia",
    "Diego", "Valeria", "Andrés", "Andres", "Fernanda", "Ricardo", "Daniela",
    "Hugo", "Paola", "Javier", "Gabriela", "Roberto", "Mariana",
)
APELLIDOS = (
    "López", "Lopez", "García", "Garcia", "Hernández", "Hernandez", "Martínez",
    "Martinez", "Pérez", "Perez", "Gómez", "Gomez", "Sánchez", "Sanchez",
    "Ramírez", "Ramirez", "Torres", "Flores", "Rivera", "Morales", "Cruz",
    "Reyes", "Ortiz", "Ruiz", "Mendoza", "Vargas", "Castillo", "Jiménez",
    "Jimenez", "Romero",
)

# Palabras con mayuscula inicial que no son nombres ("con Windows").
_NO_NOMBRE = frozenset({
    "Windows", "Office", "Outlook", "Teams", "Excel", "Word", "PowerPoint",
    "Gmail", "Google", "Chrome", "Edge", "Firefox", "Mac", "MacOS", "Linux",
    "Android", "Zoom", "Skype", "Adobe", "Acrobat", "Internet", "Wifi", "Citrix",
    "Cisco", "Dell", "Lenovo", "Microsoft", "Remedy", "Ariadna", "Hola",
    "Buenas", "Buen", "Ayuda",
})

# Inicio y fin de palabra: antes o despues no hay letra ni digito.
# [^\W_] es "letra o digito"; el modulo re de Python no tiene \p{L}.
_INI = r"(?<![^\W_])"
_FIN = r"(?![^\W_])"

# --- Credenciales: "mi clave es X", "token: X" y cadenas largas tipo token.
# El valor llega hasta una conjuncion, coma o fin de linea (maximo 5 palabras).
_PARAR = r"(?:y|e|pero|porque|que|ya|no|and|but|so|cuando|para|con|en|se|me|le|lo)"
_CREDENCIAL_FRASE = re.compile(
    _INI + r"(clave|contraseña|contrasena|password|passwd|pwd|token|pin|llave|api[ -]?key)"
    r"((?:\s+(?:de|del|para)\s+(?:(?:mi|su|tu|la|el)\s+)?[^\W_]+(?:\s+[^\W_]+)?)?)"
    r"(\s+(?:es|son|is)\s+|\s*[:=]\s*)"
    r"([^\s,;]+(?:[ \t]+(?!" + _PARAR + _FIN + r")[^\s,;]+){0,4})",
    re.IGNORECASE,
)
# Diferencia con U3: en tokens, CURP y RFC el limite solo excluye digitos.
# Un limite "de letra" enmascararia menos que U3.
_TOKEN_PREFIJO = re.compile(
    r"(?<!\d)(?:sk|pk|ghp|gho|xox[bap]|AIza)[-_A-Za-z0-9]{16,}(?!\d)"
)
_TOKEN_LARGO = re.compile(
    r"(?<!\d)(?=[A-Za-z0-9_-]*\d)(?=[A-Za-z0-9_-]*[A-Za-z])[A-Za-z0-9_-]{24,}(?!\d)"
)

# --- Datos personales. El orden importa: lo largo y especifico va primero.
_DATOS_PERSONALES = (
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[CORREO]"),
    (re.compile(r"(?<!\d)[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z\d]\d(?!\d)", re.IGNORECASE), "[CURP]"),
    (re.compile(r"(?<!\d)[A-ZÑ&]{3,4}\d{6}[A-Z\d]{3}(?!\d)", re.IGNORECASE), "[RFC]"),
    (re.compile(r"(?<!\d)\d{18}(?!\d)"), "[CLABE]"),
    (re.compile(r"(?<!\d)(?:\d[ -]?){12,15}\d(?!\d)"), "[TARJETA]"),
    (re.compile(r"(?<!\d)\d{11}(?!\d)"), "[NSS]"),
    (re.compile(r"(?<!\d)(?:\+?52[\s.-]?)?\(?\d{2,3}\)?[\s.-]?\d{3,4}[\s.-]?\d{4}(?!\d)"),
     "[TEL]"),
    (re.compile(_INI + r"ext(?:ensi[oó]n)?\.?\s*:?\s*\d{2,6}(?!\d)", re.IGNORECASE), "[EXT]"),
    (re.compile(
        _INI + r"(?:n[uú]mero de empleado|n[uú]m\.? de empleado|no\.? de empleado"
        r"|id de empleado|gafete)\s*(?:#|:|es)?\s*\d{3,8}(?!\d)",
        re.IGNORECASE),
     "[EMPLEADO]"),
)

# --- Nombres propios: disparador ("me llamo X") y lista sintetica.
_CAPITALIZADA = r"[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+"
_DE = r"(?:(?:de|del)\s+(?:la\s+|los\s+|las\s+)?)?"
_NOMBRE_CON_DISPARADOR = re.compile(
    _INI + r"(?:[Ss]oy|[Mm]e llamo|[Mm]i nombre es|[Hh]abla|[Cc]on)\s+"
    r"(" + _CAPITALIZADA + r"(?:\s+" + _DE + _CAPITALIZADA + r"){0,3})" + _FIN
)
_NOMBRE_DE_LISTA = re.compile(
    _INI + r"(?:" + "|".join(NOMBRES) + r")"
    r"(?:\s+" + _DE + r"(?:" + "|".join(APELLIDOS + NOMBRES) + r")){0,3}" + _FIN
)


@dataclass(frozen=True)
class ResultadoGuardian:
    texto_enmascarado: str
    avisos: tuple[str, ...]


def _enmascarar_credenciales(texto: str) -> tuple[str, bool]:
    # subn devuelve el texto nuevo y cuantos reemplazos hizo.
    texto, en_frase = _CREDENCIAL_FRASE.subn(r"\1\2\3[CLAVE]", texto)
    texto, con_prefijo = _TOKEN_PREFIJO.subn("[CLAVE]", texto)
    texto, largos = _TOKEN_LARGO.subn("[CLAVE]", texto)
    return texto, (en_frase + con_prefijo + largos) > 0


def _reemplazar_nombre_con_disparador(coincidencia: re.Match[str]) -> str:
    nombre = coincidencia.group(1)
    if nombre.split()[0] in _NO_NOMBRE:
        return coincidencia.group(0)
    # Conserva el disparador ("Soy ") y reemplaza solo el nombre.
    disparador = coincidencia.group(0)[: -len(nombre)]
    return disparador + "[NOMBRE]"


def guardar(texto: str | None) -> ResultadoGuardian:
    """Devuelve el texto enmascarado. No recibe ni devuelve el contacto."""
    # NFC junta cada letra con su acento; sin esto "contraseña" puede no coincidir.
    enmascarado = unicodedata.normalize("NFC", texto or "")
    avisos: list[str] = []

    enmascarado, hubo_credencial = _enmascarar_credenciales(enmascarado)
    if hubo_credencial:
        avisos.append("credencial")

    for patron, etiqueta in _DATOS_PERSONALES:
        enmascarado = patron.sub(etiqueta, enmascarado)

    enmascarado = _NOMBRE_CON_DISPARADOR.sub(_reemplazar_nombre_con_disparador, enmascarado)
    enmascarado = _NOMBRE_DE_LISTA.sub("[NOMBRE]", enmascarado)

    return ResultadoGuardian(texto_enmascarado=enmascarado, avisos=tuple(avisos))
