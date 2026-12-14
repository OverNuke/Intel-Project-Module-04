"""Estado del grafo: SOLO tipos primitivos (DP-7) y los conversores en los bordes.

Comprobado con LangGraph 1.2.24: dataclasses, StrEnum y pydantic dentro del estado dan
el aviso "Deserializing unregistered type", las tuplas vuelven como listas y un datetime
pierde su zona. Por eso el estado lleva str, int, float, bool, None, list y dict, y las
fechas van como texto ISO. Los objetos del dominio viven en los bordes y se convierten aqui.
No entra al estado: el texto original, el contacto ni las llaves.
"""

import operator
from collections.abc import Mapping, Sequence
from typing import Annotated, Any, TypedDict

from ariadna.dominio.completitud import Estado as EstadoCompletitud
from ariadna.dominio.completitud import ResultadoCompletitud
from ariadna.dominio.riesgo import Activacion, Fuente, SenalEnrutador, TipoRiesgo


# Hilo de la corrida auxiliar de riesgo (DP-15): la aplicacion lo arma y `medir` lo reconoce.
SUFIJO_DE_RIESGO = ":riesgo"


class Estado(TypedDict, total=False):
    # Entrada (la escribe `aplicacion`)
    empresa_id: str
    id_hilo: str
    id_mensaje: str  # el del mensaje que ABRIO el hilo (DP-11)
    canal: str
    recibido_en: str  # ISO con zona
    mensajes: Annotated[list[str], operator.add]  # solo texto enmascarado
    bandera: str
    evaluacion: list[dict[str, Any]]  # activaciones ya calculadas
    es_respuesta: bool
    # Riesgo y enrutamiento
    salida_riesgo: str | None
    ruta: str | None
    area: str | None
    senal: dict[str, Any] | None
    # Datos de la solicitud
    campos: dict[str, Any]
    faltantes_modelo: list[str]
    pregunta_modelo: str | None
    faltantes: list[str]
    pregunta: str | None
    num_preguntas: int
    preguntas: Annotated[list[str], operator.add]  # las preguntas hechas, para el paquete G.3
    estado_completitud: str | None
    categoria: str | None
    subcategoria: str | None
    impacto: str | None
    urgencia: str | None
    # Prioridad y modo
    prioridad: str | None
    sla_horas: float | None
    fecha_limite: str | None
    nota_sla: str | None
    modo: str | None
    motivo: str | None
    # Redaccion
    resumen: str | None
    descripcion: str | None
    intentos_formato: int
    problemas_formato: list[str]
    # Aprobacion y registro
    vence_en: str | None  # ISO con zona; la unica fuente es `aprobaciones.vence_en` (spec 004 N-1)
    decision: str | None
    aprobador_rol: str | None
    decidido_en: str | None
    folio: str | None
    # Salida
    respuesta: str | None
    avisos: list[dict[str, Any]]
    resultado: str | None


# --- Activaciones


def activaciones_a_dicts(activaciones: Sequence[Activacion]) -> list[dict[str, Any]]:
    return [
        {
            "criterio_id": a.criterio_id,
            "tipo": a.tipo.value,
            "evidencia": a.evidencia,
            "fuente": a.fuente.value,
            "contacto_destino": a.contacto_destino,
        }
        for a in activaciones
    ]


def activaciones_desde_dicts(dicts: Sequence[Mapping[str, Any]] | None) -> tuple[Activacion, ...]:
    return tuple(
        Activacion(
            criterio_id=d["criterio_id"],
            tipo=TipoRiesgo(d["tipo"]),
            evidencia=d["evidencia"],
            fuente=Fuente(d["fuente"]),
            contacto_destino=d["contacto_destino"],
        )
        for d in (dicts or ())
    )


# --- Senal del Enrutador


def senal_a_dict(senal: SenalEnrutador | None) -> dict[str, Any] | None:
    if senal is None:
        return None
    return {"tipo": senal.tipo, "criterio": senal.criterio, "evidencia": senal.evidencia}


def senal_desde_dict(dato: Mapping[str, Any] | None) -> SenalEnrutador | None:
    if dato is None:
        return None
    return SenalEnrutador(tipo=dato["tipo"], criterio=dato["criterio"], evidencia=dato["evidencia"])


# --- Resultado de completitud


def completitud_a_dict(resultado: ResultadoCompletitud) -> dict[str, Any]:
    return {
        "estado": resultado.estado.value,
        "motivo": resultado.motivo,
        "faltantes": list(resultado.faltantes),
        "campo": resultado.campo,
        "pregunta": resultado.pregunta,
        "preguntas_hechas": resultado.preguntas_hechas,
        "campos": dict(resultado.campos),
        "impacto": resultado.impacto,
        "urgencia": resultado.urgencia,
    }


def completitud_desde_dict(dato: Mapping[str, Any]) -> ResultadoCompletitud:
    return ResultadoCompletitud(
        estado=EstadoCompletitud(dato["estado"]),
        motivo=dato["motivo"],
        faltantes=tuple(dato["faltantes"]),
        campo=dato["campo"],
        pregunta=dato["pregunta"],
        preguntas_hechas=dato["preguntas_hechas"],
        campos=dict(dato["campos"]),
        impacto=dato["impacto"],
        urgencia=dato["urgencia"],
    )
