"""Los tickets ya registrados vistos desde la web: lista, detalle y cierre (spec 008).

Cerrar es irreversible y lo hace una persona de TI; aqui no interviene ningun modelo, no se envia nada y el grafo no se
toca (la conversacion ya habia terminado al existir el ticket). La solucion que escribe TI pasa por el Guardian y solo
se guarda enmascarada (BR-9). Ninguna vista trae el contacto del solicitante ni la cuenta que cerro.

Estados: en la base un ticket es `registrado` o `cerrado`; hacia fuera se llaman `nuevo` y `cerrado` (SRS 7.4). Lo que
decide es `cerrado_en`, no el texto de la columna.
"""

from typing import Any

from ariadna.aplicacion.contexto import Contexto
from ariadna.aplicacion.mesa import filas_de_descripcion
from ariadna.aplicacion.vista_hilo import fragmentos
from ariadna.dominio.guardian import Bandera, guardar

# Tope de la lista de TI (spec 008). Los abiertos van primero, pero con mas de 50 abiertos los mas antiguos no salen.
LISTA_MAXIMA = 50


class TicketNoExiste(LookupError):
    """No hay un ticket con ese folio en esta empresa (BR-16)."""


class TicketYaCerrado(RuntimeError):
    """El cierre es definitivo: no se sobrescribe."""


class SolucionVacia(ValueError):
    """La solucion no dice nada (menos de tres letras)."""


def _en_lista(fila: dict[str, Any]) -> dict[str, Any]:
    return {
        "folio": fila["folio"], "resumen": fila["resumen"], "categoria": fila["categoria"],
        "prioridad": fila["prioridad"], "estado": "cerrado" if fila["cerrado_en"] else "nuevo",
        "registradoEn": fila["registrado_en"],
    }


def _cierre(fila: dict[str, Any]) -> dict[str, Any]:
    """Los dos campos que solo existen en un ticket cerrado."""
    if not fila["cerrado_en"]:
        return {}
    return {"cerradoEn": fila["cerrado_en"], "solucion": fragmentos(fila["solucion"])}


def listar(ctx: Contexto) -> list[dict[str, Any]]:
    return [_en_lista(f) for f in ctx.registro.listar_tickets(ctx.config.empresa_id, LISTA_MAXIMA)]


def leer(ctx: Contexto, folio: str) -> dict[str, Any] | None:
    fila = ctx.registro.leer_ticket(ctx.config.empresa_id, folio)
    if fila is None:
        return None
    return {
        **_en_lista(fila),
        "descripcion": filas_de_descripcion(fila["descripcion"] or ""),
        "fechaLimite": fila["fecha_limite_sla"],
        **_cierre(fila),
    }


def cierre_de(ctx: Contexto, folio: str) -> dict[str, Any]:
    """Para la lista del solicitante: `{}` mientras el ticket siga abierto."""
    fila = ctx.registro.leer_ticket(ctx.config.empresa_id, folio)
    return _cierre(fila) if fila else {}


def cerrar(ctx: Contexto, folio: str, solucion: str, *, cuenta_id: str) -> dict[str, Any]:
    """Cierra el ticket y devuelve su detalle. Lanza `SolucionVacia`, `TicketNoExiste` o `TicketYaCerrado`."""
    revisada = guardar(solucion)
    if revisada.bandera is Bandera.VACIO:
        raise SolucionVacia(folio)
    # Con bandera BLOQUEADO tambien se guarda: este texto nunca llega a un modelo.
    cambiado = ctx.registro.cerrar_ticket(
        ctx.config.empresa_id, folio,
        cerrado_en=ctx.reloj.ahora().isoformat(), cuenta_id=cuenta_id,
        solucion=revisada.texto_enmascarado.strip(),
    )
    if not cambiado:
        if ctx.registro.leer_ticket(ctx.config.empresa_id, folio) is None:
            raise TicketNoExiste(folio)
        raise TicketYaCerrado(folio)
    return leer(ctx, folio)
