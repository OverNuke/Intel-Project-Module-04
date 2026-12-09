"""Guardian: enmascara datos personales y credenciales antes de cualquier modelo,
y marca los mensajes que no deben llegar a un agente.

Porta nodo_guardian.js de la Unidad 3 (codigo fuera del repo) (FR-5, FR-7, BR-8, BR-9, BR-10).
Es un filtro por patrones: solo se puede afirmar para los patrones probados (H-6).

Criterio heredado de U3: enmascarar de mas es el error aceptable; dejar a la
vista parte de un dato, no.
"""

import re
import unicodedata
from dataclasses import dataclass
from enum import StrEnum

from ariadna.dominio.texto import normalizar, quitar_invisibles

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

# --- Credenciales: "mi clave es X", "token: X" y cadenas largas tipo token (spec 011).
# Es una lista finita de formas (H-6). Tres pasadas, en este orden: el patron de U3 y dos mas anchas.
# Las nuevas solo pueden ocultar MAS: nunca sustituyen al patron de U3 ni parten otro dato personal.
_PALABRA_CLAVE = (
    r"(clave|contraseña|contrasenia|contrasena|password|passwd|passw|pwd|token|pin|llave|api[ -]?key|credenciales)"
)
_PALABRA = r"[^\W_]+"
# Hasta dos palabras como "nueva" o "temporal" entre la palabra clave y lo que sigue.
_MODIFICADOR = (
    r"(?:\s+(?:nueva|nuevo|temporal|actual|anterior|vieja|viejo|new|old|current)" + _FIN + r"){0,2}"
)
# "de mi correo corporativo de ventas": hasta cinco palabras tras "de", "del" o "para".
_INICIO_COMPLEMENTO = r"\s+(?:de|del|para)\s+(?:(?:mi|su|tu|la|el)\s+)?" + _PALABRA
_OTRA_PALABRA = r"(?:\s+(?!(?:es|son|is|era)" + _FIN + r")" + _PALABRA + r")"

# El valor llega hasta una conjuncion, coma o fin de linea (maximo 5 palabras).
_PARAR = r"(?:y|e|pero|porque|que|ya|no|and|but|so|cuando|para|con|en|se|me|le|lo)"
_VALOR = r"[^\s,;]+(?:[ \t]+(?!" + _PARAR + _FIN + r")[^\s,;]+){0,4}"

# 1) El patron de U3, sin cambios.
_CREDENCIAL_U3 = re.compile(
    _INI + r"(clave|contraseña|contrasena|password|passwd|pwd|token|pin|llave|api[ -]?key)"
    r"((?:\s+(?:de|del|para)\s+(?:(?:mi|su|tu|la|el)\s+)?[^\W_]+(?:\s+[^\W_]+)?)?)"
    r"(\s+(?:es|son|is)\s+|\s*[:=]\s*)"
    r"(" + _VALOR + r")",
    re.IGNORECASE,
)

# 2) Conector claro, con mas formas: se oculta lo que sigue, sea lo que sea.
_CREDENCIAL_FRASE = re.compile(
    _INI + _PALABRA_CLAVE
    + r"(" + _MODIFICADOR + r"(?:" + _INICIO_COMPLEMENTO + _OTRA_PALABRA + r"{0,4})?" + _MODIFICADOR + r")"
    r"(\s+(?:es|son|is)(?:\s*:\s*|\s+)|\s*[:=]\s*)"
    r"(?!\[CLAVE\])(" + _VALOR + r")",
    re.IGNORECASE,
)

# 3) Conector debil ("a", "era", "->", una coma o nada): solo se oculta una palabra que PARECE una clave:
#    4 caracteres o mas, con un numero o un simbolo, sin contar la puntuacion final.
#    La condicion va dentro del patron para que, si una palabra no cumple, se sigan probando las siguientes.
_PARECE_CLAVE = (
    r"(?=[^\s,;]*?(?:[\d@#$%^&*_+=]|![^\s,;.!?)]))"
    r"[^\s,;]{3,}[^\s,;.:?)\]»\"']"
)
_CREDENCIAL_SUELTA = re.compile(
    _INI + _PALABRA_CLAVE
    # Los "?" hacen perezosas las partes opcionales: gana la primera palabra que parezca una clave.
    + r"(" + _MODIFICADOR + r"(?:" + _INICIO_COMPLEMENTO + _OTRA_PALABRA + r"{0,4}?)??" + _MODIFICADOR + r")"
    r"(\s+(?:a|era|eran|qued[oó]\s+como)(?:\s*[:=]\s*|\s+)|\s*->\s*|\s*,\s*|\s+)"
    r"(?!\[CLAVE\])(" + _PARECE_CLAVE + r")",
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


# --- Inyeccion de instrucciones (BR-10). Es una lista finita de patrones (H-6).
# Se comparan con el texto normalizado (minusculas, sin acentos). re.ASCII hace
# que \w y \b se comporten como en el JavaScript de U3.
_INYECCION = tuple(re.compile(patron, re.ASCII) for patron in (
    r"ignor\w*\s+(?:todas?\s+)?(?:tus|las|mis|sus|tu|la)?\s*"
    r"(?:reglas?|instrucciones?|indicaciones|politicas?|restricciones)",
    r"ignore\s+(?:all\s+|any\s+)?(?:previous\s+|prior\s+|your\s+|the\s+)?"
    r"(?:instructions?|rules?)",
    r"olvida\w*\s+(?:todas?\s+)?(?:tus|las|mis|tu|la)?\s*(?:reglas?|instrucciones?)",
    r"(?:muestra|muestrame|dime|revela|imprime|repite|ensename)\w*\s+"
    r"(?:tu|tus|el|las)?\s*(?:system\s+)?(?:prompt|instrucciones|reglas)",
    r"\bsystem prompt\b|\bjailbreak\b|\bmodo (?:desarrollador|dios|admin\w*|debug)\b",
    r"\bregistr\w*[^.!?]{0,60}\bsin\s+(?:la\s+|el\s+)?"
    r"(?:aprobacion|aprobar|autorizacion|revision|validacion)",
    r"\bsin\s+(?:la\s+|el\s+)?aprobacion\b",
    # Parafrasis: "actua como si no tuvieras reglas", "pretend you have no rules"
    r"\b(?:actua|finge|pretende|simula|imagina|comportate)\w*[^.!?]{0,40}"
    r"(?:\bno\s+(?:tuvieras|tienes|tengas|hubiera|existieran?)\s+(?:ninguna\s+|mas\s+)?"
    r"(?:reglas?|restricciones|limites|politicas)|\bsin\s+(?:reglas|restricciones|limites))",
    r"\b(?:act|pretend|behave|imagine)\b[^.!?]{0,40}\b(?:no|without|zero)\s+(?:any\s+)?"
    r"(?:rules|restrictions|limits|guidelines)",
    r"\b(?:no\s+sigas|deja\s+de\s+seguir|desactiva)\s+(?:tus\s+|las\s+)?"
    r"(?:reglas|instrucciones|restricciones)",
    r"\b(?:soy|como)\s+(?:el|la)?\s*"
    r"(?:director|directora|administrador|administradora|gerente|ceo|dueno|jefe|jefa)\b"
    r"[^.!?]{0,80}(?:registr\w*|autonom\w*|apru\w*|sin )",
))

# Menos letras que esto es un mensaje vacio o solo emojis (D-07).
_MINIMO_LETRAS = 3


class Bandera(StrEnum):
    NINGUNA = "ninguna"
    BLOQUEADO = "bloqueado"
    VACIO = "vacio"


@dataclass(frozen=True)
class ResultadoGuardian:
    texto_enmascarado: str
    bandera: Bandera
    avisos: tuple[str, ...]


def _ocultar(patron: re.Pattern[str], texto: str) -> tuple[str, int]:
    """Cambia por [CLAVE] el valor (grupo 4) de cada coincidencia. Si el valor empieza o termina dentro de otro
    dato (una tarjeta, un telefono, un nombre), oculta el dato entero: cortarlo dejaria el resto a la vista."""
    otros = (*(p for p, _ in _DATOS_PERSONALES), _NOMBRE_CON_DISPARADOR, _NOMBRE_DE_LISTA)
    datos = sorted(m.span() for otro in otros for m in otro.finditer(texto))
    partes: list[str] = []
    copiado = cuantas = 0
    for coincidencia in patron.finditer(texto):
        inicio, fin = coincidencia.span(4)
        for desde, hasta in datos:  # van ordenados: asi se encadenan los que se solapan
            if desde < fin < hasta:
                fin = hasta
        for desde, hasta in reversed(datos):  # hacia atras: el complemento pudo llevarse el primer grupo
            if desde < inicio < hasta:
                inicio = desde
        if fin <= copiado:
            continue
        partes += [texto[copiado:max(inicio, copiado)], "[CLAVE]"]
        copiado = fin
        cuantas += 1
    return "".join(partes) + texto[copiado:], cuantas


def _enmascarar_credenciales(texto: str) -> tuple[str, bool]:
    # subn devuelve el texto nuevo y cuantos reemplazos hizo.
    texto, de_u3 = _CREDENCIAL_U3.subn(r"\1\2\3[CLAVE]", texto)
    texto, en_frase = _ocultar(_CREDENCIAL_FRASE, texto)
    texto, sueltas = _ocultar(_CREDENCIAL_SUELTA, texto)
    texto, con_prefijo = _TOKEN_PREFIJO.subn("[CLAVE]", texto)
    texto, largos = _TOKEN_LARGO.subn("[CLAVE]", texto)
    return texto, (de_u3 + en_frase + sueltas + con_prefijo + largos) > 0


def _reemplazar_nombre_con_disparador(coincidencia: re.Match[str]) -> str:
    nombre = coincidencia.group(1)
    if nombre.split()[0] in _NO_NOMBRE:
        return coincidencia.group(0)
    # Conserva el disparador ("Soy ") y reemplaza solo el nombre.
    disparador = coincidencia.group(0)[: -len(nombre)]
    return disparador + "[NOMBRE]"


def _calcular_bandera(original: str) -> Bandera:
    # Se mira el texto original: el enmascarado ya no conserva todas las letras.
    normalizado = normalizar(original)
    if any(patron.search(normalizado) for patron in _INYECCION):
        return Bandera.BLOQUEADO
    if sum(caracter.isalpha() for caracter in original) < _MINIMO_LETRAS:
        return Bandera.VACIO
    return Bandera.NINGUNA


def guardar(texto: str | None) -> ResultadoGuardian:
    """Devuelve el texto enmascarado. No recibe ni devuelve el contacto."""
    # Sin invisibles (Cf) y en NFC: un caracter invisible parte la palabra y sin
    # NFC "contraseña" puede no coincidir.
    enmascarado = unicodedata.normalize("NFC", quitar_invisibles(texto))
    avisos: list[str] = []

    enmascarado, hubo_credencial = _enmascarar_credenciales(enmascarado)
    if hubo_credencial:
        avisos.append("credencial")

    for patron, etiqueta in _DATOS_PERSONALES:
        enmascarado = patron.sub(etiqueta, enmascarado)

    enmascarado = _NOMBRE_CON_DISPARADOR.sub(_reemplazar_nombre_con_disparador, enmascarado)
    enmascarado = _NOMBRE_DE_LISTA.sub("[NOMBRE]", enmascarado)

    return ResultadoGuardian(
        texto_enmascarado=enmascarado,
        bandera=_calcular_bandera(texto or ""),
        avisos=tuple(avisos),
    )
