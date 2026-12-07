"""expirar_pendientes: cierra las aprobaciones que llevan mas de 24 h sin respuesta (FR-25, D-51).

Nunca crea un ticket ni un folio: reanuda el hilo con una decision vacia, que el nodo
`esperar_aprobacion` interpreta como "expirado".
"""

from collections.abc import Callable
from contextlib import AbstractContextManager, nullcontext
from dataclasses import dataclass
from datetime import datetime

from langgraph.types import Command

from ariadna.aplicacion.contexto import Contexto
from ariadna.aplicacion.decidir_aprobacion import esta_esperando_aprobacion
from ariadna.aplicacion.enviar_mensaje import (
    HiloInterrumpido,
    Respuesta,
    configuracion_de_hilo,
    leer_respuesta,
)


@dataclass(frozen=True)
class AvisoDeExpiracion:
    empresa_id: str
    id_hilo: str
    respuesta: Respuesta  # el aviso que debe recibir el usuario


def expirar_pendientes(
    ctx: Contexto, ahora: datetime, *, candado: Callable[[str], AbstractContextManager] = lambda _: nullcontext()
) -> list[AvisoDeExpiracion]:
    """`candado(id_hilo)` lo pone el servidor para que nadie mas corra ese hilo a la vez (spec 006 §7)."""
    empresa_id = ctx.config.empresa_id
    avisos: list[AvisoDeExpiracion] = []
    for pendiente in ctx.registro.aprobaciones_pendientes(empresa_id):
        if datetime.fromisoformat(pendiente["vence_en"]) > ahora:
            continue
        id_hilo = pendiente["id_hilo"]
        config = configuracion_de_hilo(id_hilo)
        with candado(id_hilo):
            try:
                if not esta_esperando_aprobacion(ctx.grafo.get_state(config)):
                    continue  # la aprobacion y el hilo no coinciden: no se toca (no se inventa un cierre)
            except HiloInterrumpido:
                continue  # un hilo a medias no debe impedir que expiren los demas
            ctx.grafo.invoke(Command(resume={"decision": None}), config)
            avisos.append(AvisoDeExpiracion(empresa_id, id_hilo, leer_respuesta(ctx.grafo.get_state(config))))
    return avisos
