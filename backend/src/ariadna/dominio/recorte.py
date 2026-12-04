"""Recorte de texto libre con una marca visible (spec 004 N-3).

Un correo obligatorio (emergencia, escalamiento) nunca debe fallar porque el texto del usuario sea enorme
(BR-13, BR-15, P-19). Por eso el codigo recorta y lo dice, en vez de rechazar. Funcion pura.
"""

MARCA = "[…recortado]"


def recortar(texto: str, maximo: int) -> str:
    """El mismo texto si cabe en `maximo`; si no, uno de `maximo` caracteres que termina en `MARCA`."""
    if len(texto) <= maximo:
        return texto
    if maximo < len(MARCA):
        raise ValueError(f"el maximo ({maximo}) no alcanza ni para la marca ({len(MARCA)})")
    return texto[: maximo - len(MARCA)] + MARCA
