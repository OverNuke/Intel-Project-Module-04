"""Cifras de «Seguimiento del agente» (SDD 016). Cada una esta definida en `diseno/metricas.md`. Puro."""

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from ariadna.dominio.formulario import CANAL as CANAL_FORMULARIO

# Por debajo de este numero de casos se muestran los conteos, sin porcentaje, promedio ni mediana.
MINIMO = 10

MOTIVOS_DE_TRANSFERENCIA = (
    "emergencia", "escalamiento", "preguntas_agotadas", "categoria_sensible", "prioridad_critica",
    "falla_modelo", "formato_invalido",
)
RESULTADOS = ("registradas", "rechazadas", "vencidas")
FUENTES = ("lista", "enrutador")


def grupo(fila: Mapping[str, Any]) -> str | None:
    """El grupo de una fila de `medicion`. None: no es una solicitud de TI terminada.

    El orden importa: un formulario critico se aprueba y aun asi se transfiere, sin folio (D-05).
    """
    decision = fila["decision_aprobacion"]
    if decision == "rechazado":
        return "rechazadas"
    if decision == "expirado":
        return "vencidas"
    if fila["registrado_en"]:
        return "registradas"
    if fila["motivo_rechazo_o_transferencia"] in MOTIVOS_DE_TRANSFERENCIA:
        return "transferidas"
    return None


def _porcentaje(casos: int, total: int) -> int | None:
    return round(100 * casos / total) if total >= MINIMO else None


def _segundos_hasta_el_registro(fila: Mapping[str, Any]) -> float:
    return (datetime.fromisoformat(fila["registrado_en"]) - datetime.fromisoformat(fila["recibido_en"])).total_seconds()


def _mediana(valores: Sequence[float]) -> float:
    """El valor de en medio; con un numero par de casos, el promedio de los dos. (`statistics` no entra al dominio.)"""
    orden = sorted(valores)
    mitad = len(orden) // 2
    return orden[mitad] if len(orden) % 2 else (orden[mitad - 1] + orden[mitad]) / 2


def resumir(filas: Sequence[Mapping[str, Any]], escalamientos: Mapping[str, int]) -> dict[str, Any]:
    """Las cifras de una empresa. `filas` son sus filas de `medicion`; `escalamientos`, conversaciones por fuente."""
    terminadas = [(g, f) for f in filas if (g := grupo(f)) is not None]
    de_grupo = {g: [f for h, f in terminadas if h == g] for g in (*RESULTADOS, "transferidas")}
    transferidas = len(de_grupo["transferidas"])
    decididas = sum(len(de_grupo[r]) for r in RESULTADOS)

    motivos = []
    for motivo in MOTIVOS_DE_TRANSFERENCIA:
        casos = sum(f["motivo_rechazo_o_transferencia"] == motivo for f in de_grupo["transferidas"])
        if casos:
            motivos.append({"motivo": motivo, "casos": casos, "porcentaje": _porcentaje(casos, transferidas)})

    preguntas = [f["preguntas_seguimiento"] or 0 for _, f in terminadas if f["canal"] != CANAL_FORMULARIO]
    tiempos = [_segundos_hasta_el_registro(f) for f in de_grupo["registradas"]]
    recibidos = [f["recibido_en"] for f in filas if f["recibido_en"]]

    return {
        "desde": min(recibidos, key=datetime.fromisoformat, default=None),
        "terminadas": len(terminadas),
        "transferidas": {"casos": transferidas, "porcentaje": _porcentaje(transferidas, len(terminadas))},
        "motivos": motivos,
        "aprobacion": {
            "casos": decididas,
            "resultados": [
                {"resultado": r, "casos": len(de_grupo[r]), "porcentaje": _porcentaje(len(de_grupo[r]), decididas)}
                for r in RESULTADOS
            ],
        },
        "preguntas": {
            "casos": len(preguntas),
            "promedio": round(sum(preguntas) / len(preguntas), 1) if len(preguntas) >= MINIMO else None,
        },
        "escalamientos": [{"fuente": f, "casos": escalamientos.get(f, 0)} for f in FUENTES],
        "tiempoHastaRegistro": {
            "casos": len(tiempos),
            "medianaSegundos": round(_mediana(tiempos)) if len(tiempos) >= MINIMO else None,
        },
    }
