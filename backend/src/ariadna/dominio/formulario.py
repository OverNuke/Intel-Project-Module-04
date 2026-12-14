"""Formulario manual de respaldo (SDD 015): campos, plantilla y preparacion del texto. Funciones puras.

Cuando el modelo no esta disponible no hay Redactor: el resumen y la descripcion salen de esta plantilla,
con los rotulos del anexo G.2 (FR-18). Aqui no existe la prioridad, ni el impacto ni la urgencia (BR-3).
"""

import re
from collections.abc import Mapping, Sequence

from ariadna.dominio.completitud import faltante
from ariadna.dominio.fechas import fecha_imposible
from ariadna.dominio.recorte import recortar

# Con este `canal` el grafo sabe que la solicitud se lleno a mano; queda en el ticket (FR-38).
CANAL = "formulario"

# Preguntas que el formulario hace siempre, y su largo maximo (la API usa los mismos numeros).
LARGO_MAXIMO = {"que_ocurre": 400, "donde": 200, "desde_cuando": 100, "afectados": 200, "ya_intentado": 400}
LARGO_DE_CAMPO_PROPIO = 100  # cada campo obligatorio de la categoria que no es una pregunta general

# Campo del catalogo -> pregunta general que ya lo cubre: no se pregunta dos veces.
_EQUIVALE = {
    "desde_cuando": "desde_cuando",
    "ubicacion": "donde",
    "descripcion": "que_ocurre",
    "personas_afectadas": "afectados",
}

ETIQUETAS = {
    "que_ocurre": "Qué ocurre",
    "donde": "Dónde",
    "desde_cuando": "Desde cuándo",
    "afectados": "A quién afecta",
    "ya_intentado": "Qué intentaste",
    "tipo_equipo": "tipo de equipo",
    "sintoma": "síntoma",
    "impresora_o_ubicacion": "impresora o ubicación",
    "software": "software",
    "sistema_operativo": "sistema operativo",
    "motivo": "motivo",
    "tipo_conexion": "tipo de conexión",
    "mensaje_error": "mensaje de error",
    "aplicacion": "aplicación",
    "extension_o_equipo": "extensión o equipo",
    "recurso": "recurso",
}

_EXTENSION = re.compile(r"(?<!\d)\d{2,6}(?!\d)")
_SIN_DATO = "No indicado"

# Topes por linea de la descripcion: juntos, con los rotulos, caben en los 2000 caracteres del ticket.
_LINEAS = (
    ("Dónde", "donde", 200),
    ("Desde cuándo", "desde_cuando", 100),
    ("Impacto", "afectados", 200),
    ("Ya intentó", "ya_intentado", 400),
)


def preparar_valor(campo: str, valor: str) -> str:
    """Deja el valor en una linea y, en el campo de extension, oculta los numeros ANTES del Guardian.

    El Guardian solo reconoce "ext" o "extension" pegado al numero: "extension o equipo: 4521" pasaria a la vista.
    Se oculta de mas a proposito ("PC-0042" queda "PC-[EXT]").
    """
    en_una_linea = " ".join(valor.split())
    return _EXTENSION.sub("[EXT]", en_una_linea) if campo == "extension_o_equipo" else en_una_linea


def campos_propios(obligatorios: Sequence[str]) -> tuple[str, ...]:
    """Los campos de la categoria que necesitan su propia pregunta."""
    return tuple(c for c in obligatorios if c not in _EQUIVALE)


def faltantes(obligatorios: Sequence[str], campos: Mapping[str, str]) -> tuple[str, ...]:
    """Los datos obligatorios sin llenar (BR-2), con la misma regla que el chat. Devuelve nombres del formulario."""
    pedidos = dict.fromkeys(["que_ocurre", *(_EQUIVALE.get(c, c) for c in obligatorios)])
    return tuple(
        campo
        for campo in pedidos
        if faltante(campos.get(campo))
        or (campo == "desde_cuando" and fecha_imposible(campos.get(campo) or ""))
    )


def armar_resumen(categoria: str, campos: Mapping[str, str]) -> str:
    """`[Categoria] Que ocurre — donde`, de 100 caracteres como maximo."""
    donde = campos.get("donde") or _SIN_DATO
    return recortar(f"[{categoria}] {campos.get('que_ocurre') or _SIN_DATO} — {donde}", 100)


def armar_descripcion(campos: Mapping[str, str]) -> str:
    """Las cinco lineas rotuladas. Los campos propios de la categoria van en "Que ocurre"."""
    generales = LARGO_MAXIMO.keys()
    propios = [
        f"{ETIQUETAS.get(campo, campo)}: {recortar(valor, LARGO_DE_CAMPO_PROPIO)}"
        for campo, valor in campos.items()
        if campo not in generales and valor
    ]
    que_ocurre = recortar(campos.get("que_ocurre") or _SIN_DATO, LARGO_MAXIMO["que_ocurre"])
    lineas = [f"Qué ocurre: {recortar('; '.join([que_ocurre, *propios]), 900)}"]
    lineas += [f"{rotulo}: {recortar(campos.get(campo) or _SIN_DATO, tope)}" for rotulo, campo, tope in _LINEAS]
    return "\n".join(lineas)
