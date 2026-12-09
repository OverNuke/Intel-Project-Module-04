"""Emergencia y escalamiento: listas, senal del Enrutador y precedencia.

Requisitos: BR-13, BR-18, FR-47, D-14, P-5.

Porta evaluar_escalamiento.js de la Unidad 3 (codigo fuera del repo). Los patrones
llegan como filas de la tabla politica_escalamiento de la empresa y se aplican
sobre texto normalizado (minusculas y sin acentos).
"""

import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum

from ariadna.dominio.guardian import Bandera
from ariadna.dominio.texto import a_bool, normalizar

# Reglas inmutables (BR-15): estos criterios no se pueden quitar ni desactivar.
CRITERIOS_BASE = frozenset({
    "EM-1",
    "ESC-P1", "ESC-P2", "ESC-P3", "ESC-P4",
    "ESC-D1", "ESC-D2", "ESC-D3", "ESC-D4", "ESC-D5", "ESC-D6",
    "ESC-L1", "ESC-L2", "ESC-L3", "ESC-L4",
})

# Evidencia de un criterio que solo aparece en el texto original (DP-1).
EVIDENCIA_OMITIDA = "[evidencia omitida por privacidad]"

# El unico criterio que ademas del patron exige un monto sobre el umbral.
_CRITERIO_DE_MONTO = "ESC-P4"
_TIPO_CAMBIO_POR_DEFECTO = 18.0

# Se aplican DOS formas de cortar oraciones y se suma lo que detecte cualquiera.
# La primera no corta en un punto entre dos digitos ("150.000"). La segunda es la
# de U3: sin ella una exclusion alcanza mas texto y puede anular una deteccion.
_FIN_DE_ORACION_SIN_CORTAR_CIFRAS = re.compile(r"(?<![0-9])\.|\.(?![0-9])|[!?;\n]+")
_FIN_DE_ORACION_U3 = re.compile(r"[.!?;\n]+")

# Grupos: "us" de "US$", signo, moneda antes de la cifra (solo codigos), numero,
# multiplicador, moneda despues. El numero con millares puede llevar decimales ("2,000,000.00").
_MONTO = re.compile(
    r"(?:(us)(?=\$))?(\$\s*)?(?:(mxn|usd)\s*)?"
    r"([0-9]{1,3}(?:[.,\s][0-9]{3})+(?:[.,][0-9]{1,2}(?![0-9]))?|[0-9]+(?:[.,][0-9]+)?)"
    r"\s*(millones|millon|mil)?\s*(?:de\s+)?(pesos|mxn|usd|dolares|dlls|dls)?"
)
_CON_MILLARES = re.compile(r"([0-9]{1,3}(?:[.,\s][0-9]{3})+)(?:[.,]([0-9]{1,2}))?")
_MONEDA_USD = frozenset({"usd", "dolares", "dlls", "dls"})
_MULTIPLICADOR = {"millon": 1_000_000, "millones": 1_000_000, "mil": 1_000}

# El Enrutador solo puede senalar escalamiento, nunca emergencia.
_TIPOS_DE_SENAL = frozenset({"perdida", "laboral", "legal"})
_PALABRAS_DE_EVIDENCIA = range(3, 21)  # de 3 a 20 (FR-47)


class TipoRiesgo(StrEnum):
    EMERGENCIA = "emergencia"
    PERDIDA = "perdida"
    LABORAL = "laboral"
    LEGAL = "legal"


class Fuente(StrEnum):
    LISTA = "lista"
    ENRUTADOR = "enrutador"


class Salida(StrEnum):
    EMERGENCIA = "emergencia"
    ESCALAMIENTO = "escalamiento"
    BLOQUEADO = "bloqueado"
    VACIO = "vacio"
    CONTINUAR = "continuar"


@dataclass(frozen=True)
class SenalEnrutador:
    """Lo que propone el modelo. No se confia en ello hasta validarlo."""

    tipo: str
    criterio: str | None
    evidencia: str


@dataclass(frozen=True)
class Criterio:
    criterio_id: str
    tipo: TipoRiesgo
    patron: str
    exclusion: str
    umbral_mxn: float
    tipo_cambio_usd_mxn: float
    contacto_destino: str
    activo: bool


@dataclass(frozen=True)
class Activacion:
    criterio_id: str | None
    tipo: TipoRiesgo
    evidencia: str
    fuente: Fuente
    contacto_destino: str | None


@dataclass(frozen=True)
class EvaluacionRiesgo:
    activaciones: tuple[Activacion, ...] = ()

    @property
    def emergencia(self) -> bool:
        return any(a.tipo == TipoRiesgo.EMERGENCIA for a in self.activaciones)

    @property
    def escala(self) -> bool:
        return any(a.tipo != TipoRiesgo.EMERGENCIA for a in self.activaciones)


def _numero(valor: object, por_defecto: float) -> float:
    if valor is None or str(valor).strip() == "":
        return por_defecto
    numero = float(str(valor))  # ValueError si no es un numero
    if not math.isfinite(numero):
        raise ValueError(f"numero no valido: {valor!r}")
    return numero


def criterio_desde_fila(fila: Mapping[str, object]) -> Criterio:
    """Valida y convierte una fila de politica_escalamiento."""
    criterio_id = str(fila["criterio_id"])
    patron = str(fila["patron"] or "")
    exclusion = str(fila["exclusion"] or "")
    if not patron:
        # Un patron vacio coincidiria con cualquier mensaje.
        raise ValueError(f"{criterio_id}: patron vacio")
    for expresion in (patron, exclusion):
        try:
            re.compile(expresion, re.ASCII)
        except re.error as error:
            raise ValueError(f"{criterio_id}: expresion no valida: {error}") from error
    return Criterio(
        criterio_id=criterio_id,
        tipo=TipoRiesgo(fila["tipo"]),
        patron=patron,
        exclusion=exclusion,
        umbral_mxn=_numero(fila.get("umbral_mxn"), 0.0),
        tipo_cambio_usd_mxn=(
            _numero(fila.get("tipo_cambio_usd_mxn"), 0.0) or _TIPO_CAMBIO_POR_DEFECTO
        ),
        contacto_destino=str(fila.get("contacto_destino") or ""),
        # DP-2: en un criterio base la columna "activo" no se lee.
        activo=criterio_id in CRITERIOS_BASE or a_bool(fila.get("activo")),
    )


def validar_criterios(criterios: Sequence[Criterio]) -> None:
    """Falla si falta una fila base: sin ella una emergencia pasaria en silencio."""
    faltan = CRITERIOS_BASE - {c.criterio_id for c in criterios}
    if faltan:
        raise ValueError(f"faltan criterios base: {', '.join(sorted(faltan))}")


def extraer_montos_mxn(oracion: str, tipo_cambio: float) -> list[float]:
    """Montos con "$" o moneda, en pesos. Recibe la oracion ya normalizada."""
    montos = []
    for us, signo, moneda_antes, numero, multiplicador, moneda_despues in (
        m.groups() for m in _MONTO.finditer(oracion)
    ):
        moneda = moneda_despues or moneda_antes or ("usd" if us else None)
        if not signo and not moneda:
            continue  # sin "$" ni moneda no es un monto
        con_millares = _CON_MILLARES.fullmatch(numero)
        if con_millares:
            enteros, decimales = con_millares.groups()
            valor = float(re.sub(r"[.,\s]", "", enteros) + "." + (decimales or "0"))
        else:
            valor = float(numero.replace(",", ".", 1))
        valor *= _MULTIPLICADOR.get(multiplicador, 1)
        if moneda in _MONEDA_USD:
            valor *= tipo_cambio
        montos.append(valor)
    return montos


def _oraciones(texto_normalizado: str) -> list[str]:
    # Primero las oraciones completas: de ellas sale la evidencia si ambas activan.
    return [
        oracion.strip()
        for corte in (_FIN_DE_ORACION_SIN_CORTAR_CIFRAS, _FIN_DE_ORACION_U3)
        for oracion in corte.split(texto_normalizado)
        if oracion.strip()
    ]


def _se_activa(criterio: Criterio, oracion: str) -> bool:
    if criterio.exclusion and re.search(criterio.exclusion, oracion, re.ASCII):
        return False
    if criterio.criterio_id == _CRITERIO_DE_MONTO:
        montos = extraer_montos_mxn(oracion, criterio.tipo_cambio_usd_mxn)
        if not any(monto >= criterio.umbral_mxn for monto in montos):
            return False
    return re.search(criterio.patron, oracion, re.ASCII) is not None


def _coincidencias(texto: str, criterios: Sequence[Criterio]) -> dict[str, Activacion]:
    """Una activacion por criterio, con la primera oracion que lo cumple."""
    encontradas: dict[str, Activacion] = {}
    for oracion in _oraciones(normalizar(texto)):
        for criterio in criterios:
            vigente = criterio.activo or criterio.criterio_id in CRITERIOS_BASE
            if not vigente or criterio.criterio_id in encontradas:
                continue
            if _se_activa(criterio, oracion):
                encontradas[criterio.criterio_id] = Activacion(
                    criterio_id=criterio.criterio_id,
                    tipo=criterio.tipo,
                    evidencia=oracion,
                    fuente=Fuente.LISTA,
                    contacto_destino=criterio.contacto_destino,
                )
    return encontradas


def evaluar_listas(
    *, texto_original: str, texto_enmascarado: str, criterios: Sequence[Criterio]
) -> EvaluacionRiesgo:
    """Aplica las listas de la empresa a un mensaje.

    Lee el texto enmascarado y tambien el original, porque una mascara puede
    tragarse las palabras de riesgo (DP-1). Ningun fragmento del original sale
    en el resultado. Quien llame lo mantiene solo en memoria, fuera de
    cualquier traza, y lo descarta despues.
    """
    activaciones = _coincidencias(texto_enmascarado, criterios)
    for criterio_id, activacion in _coincidencias(texto_original, criterios).items():
        if criterio_id not in activaciones:
            activaciones[criterio_id] = replace(activacion, evidencia=EVIDENCIA_OMITIDA)
    return EvaluacionRiesgo(tuple(activaciones.values()))


def validar_senal(senal: SenalEnrutador | None, texto_enmascarado: str) -> bool:
    """La senal solo vale si su evidencia es una cita literal del mensaje."""
    if senal is None or senal.tipo not in _TIPOS_DE_SENAL:
        return False
    evidencia = normalizar(senal.evidencia).strip()
    return (
        len(evidencia.split()) in _PALABRAS_DE_EVIDENCIA
        and evidencia in normalizar(texto_enmascarado)
    )


def evaluar_senal(
    senal: SenalEnrutador | None,
    texto_enmascarado: str,
    contactos: Mapping[TipoRiesgo, str],
) -> EvaluacionRiesgo:
    """Segunda fase: solo se usa si las listas no activaron nada."""
    if not validar_senal(senal, texto_enmascarado):
        return EvaluacionRiesgo()
    tipo = TipoRiesgo(senal.tipo)
    return EvaluacionRiesgo((Activacion(
        criterio_id=senal.criterio or None,
        tipo=tipo,
        evidencia=senal.evidencia,
        fuente=Fuente.ENRUTADOR,
        contacto_destino=contactos.get(tipo),
    ),))


def decidir_precedencia(
    evaluacion: EvaluacionRiesgo, bandera: Bandera, *, es_respuesta: bool = False
) -> Salida:
    """Emergencia > escalamiento > bloqueado > vacio (D-14, P-5).

    `es_respuesta` (P-15): el mensaje contesta una pregunta de seguimiento.
    Ahi "no", "si" o "10" son validos, asi que `vacio` se ignora. Lo demas vale igual.
    """
    if evaluacion.emergencia:
        return Salida.EMERGENCIA
    if evaluacion.escala:
        return Salida.ESCALAMIENTO
    if bandera == Bandera.BLOQUEADO:
        return Salida.BLOQUEADO
    if bandera == Bandera.VACIO and not es_respuesta:
        return Salida.VACIO
    return Salida.CONTINUAR


def destinos_de_aviso(
    evaluacion: EvaluacionRiesgo, contacto_ti: str
) -> tuple[tuple[TipoRiesgo, str], ...]:
    """A quien habria que avisar: un destino por tipo, la emergencia primero.

    No envia nada. La emergencia va al contacto de TI porque las semillas no
    traen contacto de emergencias (spec 001).
    """
    destinos: dict[TipoRiesgo, str] = {}
    # sorted conserva el orden entre iguales, y False va antes que True.
    for activacion in sorted(
        evaluacion.activaciones, key=lambda a: a.tipo != TipoRiesgo.EMERGENCIA
    ):
        if activacion.tipo == TipoRiesgo.EMERGENCIA:
            contacto = contacto_ti
        else:
            contacto = activacion.contacto_destino or contacto_ti
        destinos.setdefault(activacion.tipo, contacto)
    return tuple(destinos.items())
