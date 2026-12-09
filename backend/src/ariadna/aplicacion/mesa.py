"""La mesa vista desde la web (spec 006 §2.4 a §2.7): lista, borrador, decision y resultado.

Las formas son las de `frontend/src/domain/` (Solicitud, Borrador, Resultado). Todo sale de la ficha de aprobacion
o del estado ya enmascarado; el contacto del solicitante no se lee (BR-9). El folio solo aparece despues de aprobar
(BR-11). La decision la sigue tomando `decidir_aprobacion`: aqui solo se traduce.

`leer_borrador` y `decidir_solicitud` tocan el hilo: quien llama debe impedir que otra ejecucion corra ese `id_hilo`
a la vez (`buscar_solicitud` dice cual es).
"""

from datetime import datetime
from typing import Any

from ariadna.aplicacion.contexto import Contexto
from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.aplicacion.enviar_mensaje import configuracion_de_hilo
from ariadna.aplicacion.vista_hilo import fragmentos
from ariadna.dominio.formato import ROTULOS

_MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


class NoEsperaAprobacion(RuntimeError):
    """La ficha y el hilo no coinciden: no se inventa un resultado."""


def buscar_solicitud(ctx: Contexto, id_solicitud: str) -> dict[str, Any] | None:
    return ctx.registro.buscar_solicitud(ctx.config.empresa_id, id_solicitud)


def listar_solicitudes(ctx: Contexto) -> list[dict[str, Any]]:
    """Las que esperan decision, la que vence antes primero. No toca el grafo."""
    return [
        {
            "id": f["id_solicitud"], "referencia": f["referencia"], "resumen": f["resumen"],
            "categoria": f["categoria"], "prioridad": f["prioridad"], "venceEn": f["vence_en"],
        }
        for f in ctx.registro.solicitudes_pendientes(ctx.config.empresa_id)
    ]


def _valores(ctx: Contexto, id_hilo: str) -> dict[str, Any]:
    return ctx.grafo.get_state(configuracion_de_hilo(id_hilo)).values


def filas_de_descripcion(texto: str) -> list[dict[str, Any]]:
    """Las cinco lineas rotuladas (SRS 7.4). "No indicado" o vacio -> None. La usan el borrador y el ticket."""
    valores: dict[str, list[str]] = {rotulo: [] for rotulo in ROTULOS}
    actual = None
    for linea in texto.splitlines():
        rotulo = next((r for r in ROTULOS if linea.startswith(r)), None)
        if rotulo:
            actual, linea = rotulo, linea[len(rotulo):]
        if actual:
            valores[actual].append(linea.strip())
    salida = []
    for rotulo in ROTULOS:
        valor = "\n".join(valores[rotulo]).strip()
        vacio = not valor or valor.rstrip(".").casefold() == "no indicado"
        salida.append({"etiqueta": rotulo.removesuffix(":"), "valor": None if vacio else fragmentos(valor)})
    return salida


def leer_borrador(ctx: Contexto, id_solicitud: str) -> dict[str, Any] | None:
    """El borrador de una solicitud que sigue pendiente; None si no existe o ya se cerro."""
    ficha = buscar_solicitud(ctx, id_solicitud)
    if ficha is None or ficha["estado"] != "pendiente":
        return None
    valores = _valores(ctx, ficha["id_hilo"])
    if not valores.get("descripcion"):
        return None
    return {
        "id": ficha["id_solicitud"],
        "referencia": ficha["referencia"],
        "categoria": valores["categoria"],
        "subcategoria": valores.get("subcategoria"),
        "impacto": valores.get("impacto"),
        "urgencia": valores.get("urgencia"),
        "prioridad": valores["prioridad"],
        "fechaLimite": valores.get("fecha_limite"),
        "resumen": valores["resumen"],
        "descripcion": filas_de_descripcion(valores["descripcion"]),
        "venceEn": ficha["vence_en"],
    }


def _cuando(decidida_en: str, ahora: datetime) -> str:
    # Un solo usuario de mesa compartido: no se puede decir quien (spec 006 S-5).
    fecha = datetime.fromisoformat(decidida_en)
    dia = "Hoy" if fecha.date() == ahora.date() else f"{fecha.day} {_MESES[fecha.month - 1]}"
    return f"{dia} · {fecha:%H:%M}, desde la mesa de TI"


def _resultado(ctx: Contexto, ficha: dict[str, Any], *, repetida: bool) -> dict[str, Any]:
    """El resultado de una ficha ya cerrada. `repetida`: alguien intento decidir otra vez."""
    estado = ficha["estado"]
    if estado == "expirada":
        return {"tipo": "llego_tarde"}
    folio = {"folio": _valores(ctx, ficha["id_hilo"])["folio"]} if estado == "aprobada" else {}
    if not repetida:
        return {"tipo": estado, **folio}
    return {"tipo": "ya_decidida", "decision": estado, **folio, "cuando": _cuando(ficha["decidida_en"], ctx.reloj.ahora())}


def leer_resultado(ctx: Contexto, id_solicitud: str) -> dict[str, Any] | None:
    """None si no existe o si todavia no se decide."""
    ficha = buscar_solicitud(ctx, id_solicitud)
    if ficha is None or ficha["estado"] == "pendiente":
        return None
    return _resultado(ctx, ficha, repetida=False)


def decidir_solicitud(ctx: Contexto, id_solicitud: str, decision: bool) -> dict[str, Any]:
    """Aprueba (True) o rechaza (False). `KeyError` si la solicitud no existe."""
    ficha = buscar_solicitud(ctx, id_solicitud)
    if ficha is None:
        raise KeyError(id_solicitud)
    if ficha["estado"] != "pendiente":
        return _resultado(ctx, ficha, repetida=True)
    hecho = decidir_aprobacion(ctx, empresa_id=ctx.config.empresa_id, id_hilo=ficha["id_hilo"], decision=decision)
    if hecho.motivo == "expirada":
        return {"tipo": "llego_tarde"}  # A27: la decision se ignoro
    ficha = buscar_solicitud(ctx, id_solicitud)
    if ficha["estado"] == "pendiente":
        raise NoEsperaAprobacion(hecho.motivo or "pendiente")
    return _resultado(ctx, ficha, repetida=not hecho.aplicada)
