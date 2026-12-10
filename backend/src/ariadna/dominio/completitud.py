"""Que datos faltan y que preguntar (BR-2, FR-10, FR-48, D-06, D-30, D-63).

Porta evaluarCompletitud de nodo_completitud.js. Los campos obligatorios salen
de la categoria final del Clasificador. Nunca emite prioridad ni SLA (BR-3).
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import StrEnum

from ariadna.dominio.fechas import fecha_imposible
from ariadna.dominio.texto import a_bool

MAX_PREGUNTAS = 3  # valor por defecto: el tope de U3 (SRS D-02). Cada empresa fija el suyo (spec 005).
# Rango que acepta quien carga la configuracion (BR-14(b): siempre hay un tope; no existe "sin limite").
MAX_PREGUNTAS_MINIMO = 1
MAX_PREGUNTAS_TECHO = 15
MAX_PALABRAS = 80

_IMPACTOS = ("Alto", "Medio", "Bajo")
_URGENCIAS = ("Alta", "Media", "Baja")
# Publicas: el grafo valida con la misma escala la salida del Clasificador (FR-13).
IMPACTOS = _IMPACTOS
URGENCIAS = _URGENCIAS
_SIN_DATO = re.compile(r"null|no indicado|desconocido|n/a|ninguno", re.IGNORECASE)
_PLANTILLAS = {
    "impacto": "a cuántas personas o servicios afecta (muchas, un equipo o solo tú)",
    "urgencia": "qué tan urgente es (necesitas resolverlo hoy, esta semana o puede esperar)",
}
_PREGUNTA_FECHA_IMPOSIBLE = "La fecha que indicaste no existe en el calendario. ¿Desde cuándo ocurre el problema?"


class Estado(StrEnum):
    COMPLETO = "completo"
    FALTAN_DATOS = "faltan_datos"
    TRANSFERIR = "transferir"


@dataclass(frozen=True)
class Extraccion:
    """Salida del Validador."""

    campos: Mapping[str, object]
    faltantes: Sequence[str] = ()
    pregunta: str | None = None


@dataclass(frozen=True)
class Clasificacion:
    """Salida del Clasificador."""

    categoria: str
    subcategoria: str
    impacto: str | None
    urgencia: str | None


@dataclass(frozen=True)
class ResultadoCompletitud:
    estado: Estado
    motivo: str | None
    faltantes: tuple[str, ...]
    campo: str | None
    pregunta: str | None
    preguntas_hechas: int
    campos: dict[str, object]
    impacto: str | None
    urgencia: str | None


def faltante(valor: object) -> bool:
    if valor is None:
        return True
    texto = str(valor).strip()
    return not texto or _SIN_DATO.fullmatch(texto) is not None


def pregunta_valida(pregunta: object) -> bool:
    """Una sola pregunta de 80 palabras o menos (D-30)."""
    if not isinstance(pregunta, str):
        return False
    texto = pregunta.strip()
    return texto.count("?") == 1 and len(texto.split()) <= MAX_PALABRAS


def plantilla(campo: str) -> str:
    etiqueta = _PLANTILLAS.get(campo, campo.replace("_", " "))
    return f"¿Puedes decirme {etiqueta}?"


def _buscar_categoria(
    catalogo: Sequence[Mapping[str, str]], clasificacion: Clasificacion
) -> Mapping[str, str] | None:
    de_la_categoria = [f for f in catalogo if f["categoria"] == clasificacion.categoria]
    exacta = next(
        (f for f in de_la_categoria if f["subcategoria"] == clasificacion.subcategoria),
        None,
    )
    # Como en U3: una subcategoria desconocida usa la categoria.
    return exacta or next(iter(de_la_categoria), None)


def evaluar_completitud(
    catalogo: Sequence[Mapping[str, str]],
    extraccion: Extraccion,
    clasificacion: Clasificacion,
    preguntas_hechas: int,
    max_preguntas: int = MAX_PREGUNTAS,
) -> ResultadoCompletitud:
    """`catalogo` son las filas de la mesa de UNA empresa (BR-16). `max_preguntas` ya viene validado."""
    # El modelo devuelve texto: lo que no esta en la escala cuenta como nulo (D-06).
    impacto = clasificacion.impacto if clasificacion.impacto in _IMPACTOS else None
    urgencia = clasificacion.urgencia if clasificacion.urgencia in _URGENCIAS else None
    campos = dict(extraccion.campos or {})

    def resultado(
        estado: Estado,
        *,
        motivo: str | None = None,
        faltantes: Sequence[str] = (),
        campo: str | None = None,
        pregunta: str | None = None,
        hechas: int = preguntas_hechas,
    ) -> ResultadoCompletitud:
        return ResultadoCompletitud(
            estado, motivo, tuple(faltantes), campo, pregunta, hechas,
            campos, impacto, urgencia,
        )

    fila = _buscar_categoria(catalogo, clasificacion)
    if fila is None:
        return resultado(Estado.TRANSFERIR, motivo="falla_modelo")
    if a_bool(fila["sensible"]):
        return resultado(Estado.TRANSFERIR, motivo="categoria_sensible")

    obligatorios = [c for c in fila["campos_obligatorios"].split("|") if c]
    # Una fecha que no existe ("31 de febrero") no es un dato: se borra y cuenta como faltante.
    imposible = "desde_cuando" in obligatorios and fecha_imposible(str(campos.get("desde_cuando") or ""))
    if imposible:
        campos["desde_cuando"] = None
    # D-63: en Alto x Alta no se pregunta "desde_cuando"; no se inventa el dato.
    exento = None
    if (impacto, urgencia) == ("Alto", "Alta") and "desde_cuando" in obligatorios:
        if faltante(campos.get("desde_cuando")):
            campos["desde_cuando"] = "No indicado"
            exento = "desde_cuando"

    faltantes = [c for c in obligatorios if c != exento and faltante(campos.get(c))]
    if impacto is None:
        faltantes.append("impacto")
    if urgencia is None:
        faltantes.append("urgencia")

    if not faltantes:
        return resultado(Estado.COMPLETO)
    if preguntas_hechas >= max_preguntas:
        return resultado(
            Estado.TRANSFERIR, motivo="preguntas_agotadas", faltantes=faltantes
        )

    campo = faltantes[0]
    usar_la_del_modelo = (
        campo in (extraccion.faltantes or ()) and pregunta_valida(extraccion.pregunta)
    )
    if imposible and campo == "desde_cuando":
        pregunta = _PREGUNTA_FECHA_IMPOSIBLE  # hay que decir por que se vuelve a preguntar
    else:
        pregunta = extraccion.pregunta.strip() if usar_la_del_modelo else plantilla(campo)
    return resultado(
        Estado.FALTAN_DATOS,
        faltantes=faltantes,
        campo=campo,
        pregunta=pregunta,
        hechas=preguntas_hechas + 1,
    )
