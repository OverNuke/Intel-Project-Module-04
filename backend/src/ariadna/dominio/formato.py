"""Formato del ticket (FR-18, NFR-37; anexo G.2). Solo verifica: nunca corrige ni inventa datos."""

from collections import Counter

MAX_RESUMEN = 100
ROTULOS = ("Qué ocurre:", "Dónde:", "Desde cuándo:", "Impacto:", "Ya intentó:")


def _rotulo_de(linea: str) -> str | None:
    return next((r for r in ROTULOS if linea.startswith(r)), None)


def verificar_formato(resumen: str | None, descripcion: str | None) -> list[str]:
    """Devuelve la lista de problemas, vacia si el formato esta bien.

    "No indicado" es un valor valido. Un valor vacio no lo es.
    """
    problemas: list[str] = []

    texto_resumen = (resumen or "").strip()
    if not texto_resumen:
        problemas.append("El resumen está vacío.")
    elif len(texto_resumen) > MAX_RESUMEN:
        problemas.append(
            f"El resumen tiene {len(texto_resumen)} caracteres y el máximo es {MAX_RESUMEN}."
        )

    encontrados: list[str] = []
    for linea in (descripcion or "").splitlines():
        linea = linea.strip()
        if not linea:
            continue
        rotulo = _rotulo_de(linea)
        if rotulo is None:
            problemas.append(f"Hay una línea sin rótulo: {linea[:40]!r}.")
            continue
        encontrados.append(rotulo)
        if not linea[len(rotulo):].strip():
            problemas.append(f"El valor de {rotulo} está vacío.")

    veces = Counter(encontrados)
    for rotulo in ROTULOS:
        if veces[rotulo] == 0:
            problemas.append(f"Falta la línea {rotulo}")
        elif veces[rotulo] > 1:
            problemas.append(f"La línea {rotulo} está repetida.")

    primeras = list(dict.fromkeys(encontrados))
    esperadas = [r for r in ROTULOS if r in veces]
    if primeras != esperadas:
        problemas.append("Las líneas no siguen el orden: " + ", ".join(ROTULOS) + ".")
    return problemas
