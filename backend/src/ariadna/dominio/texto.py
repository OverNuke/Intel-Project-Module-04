"""Funciones de texto compartidas por las reglas de dominio."""

import re
import unicodedata

# Marcas de acento que NFD separa de la letra (la tilde de la ene incluida).
_ACENTOS = re.compile("[̀-ͯ]")
# Cualquier espacio que no sea salto de linea.
_ESPACIO_NO_SALTO = re.compile(r"[^\S\n]")


def quitar_invisibles(texto: str | None) -> str:
    """Quita los caracteres de categoria Unicode Cf (espacio de ancho cero, BOM,
    guion suave, marcas de direccion...). No se ven, pero parten una palabra y
    el patron deja de coincidir ("ig<ZWSP>nora")."""
    return "".join(c for c in texto or "" if unicodedata.category(c) != "Cf")


def normalizar(texto: str | None) -> str:
    """Minusculas y sin acentos, para comparar con las listas de patrones."""
    descompuesto = unicodedata.normalize("NFD", quitar_invisibles(texto))
    sin_acentos = _ACENTOS.sub("", descompuesto)
    return _ESPACIO_NO_SALTO.sub(" ", sin_acentos.lower())


def a_bool(valor: object) -> bool:
    """Convierte las columnas "si"/"no" de los CSV y los booleanos de JSON.

    En Python cualquier texto no vacio es verdadero, tambien "no"; por eso
    nunca se usa bool() sobre un dato leido de un archivo.
    """
    if isinstance(valor, bool):
        return valor
    if isinstance(valor, str):
        limpio = normalizar(valor).strip()
        if limpio == "si":
            return True
        if limpio == "no":
            return False
    raise ValueError(f"se esperaba 'si' o 'no', llego {valor!r}")
