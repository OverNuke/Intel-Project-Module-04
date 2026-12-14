"""enviar_mensaje: la entrada de cada mensaje del usuario (P-16, P-2, DP-8 a DP-10).

Este es el UNICO lugar donde existe el texto original. Aqui corren el Guardian y las
listas de riesgo; al grafo solo entran el texto enmascarado, la bandera y la evaluacion
ya calculada. El original no se guarda ni se pasa a nada que LangSmith pueda trazar.
"""

from dataclasses import dataclass
from typing import Any

from langgraph.errors import GraphRecursionError
from langgraph.types import Command, Overwrite

from ariadna.agentes.contratos import ServicioNoDisponible
from ariadna.aplicacion.contexto import Contexto
from ariadna.dominio import mensajes
from ariadna.dominio.guardian import guardar
from ariadna.dominio.riesgo import EvaluacionRiesgo, Salida, decidir_precedencia, evaluar_listas
from ariadna.grafo.estado import SUFIJO_DE_RIESGO, activaciones_a_dicts

# Registro M3. El valor por defecto de LangGraph 1.2.24 es 10007: no protege de un bucle. El contador es por llamada a
# `invoke` (cada pausa lo reinicia). Medido sobre el grafo real con `diseno/evidencia/recursion_limit.py`, el tramo
# legal mas largo necesita 15 (una llamada nueva que termina en `transferir` tras agotar el reintento de formato);
# 15 + margen de 5 = 20. `test_recursion_limit.py` fija la medicion: si cambia una arista, falla y hay que recalcular.
RECURSION_LIMIT = 20

# DP-14: tras "¿Qué problema tienes?" la siguiente respuesta empieza una corrida nueva en el mismo hilo.
# Los valores de la corrida anterior se borran para que ninguna ruta lea algo viejo.
_REINICIO = {
    "resultado": None, "respuesta": None, "motivo": None, "num_preguntas": 0, "intentos_formato": 0,
    "preguntas": Overwrite([]),
    "avisos": [], "vence_en": None, "decision": None, "aprobador_rol": None, "decidido_en": None,
    "folio": None,
    "ruta": None, "area": None, "senal": None,
}


class HiloInterrumpido(RuntimeError):
    """Un nodo lanzo una excepcion y el hilo quedo a medias. El mensaje NO es una respuesta."""


@dataclass(frozen=True)
class Respuesta:
    respuesta: str
    resultado: str


def configuracion_de_hilo(id_hilo: str) -> dict[str, Any]:
    return {"configurable": {"thread_id": id_hilo}, "recursion_limit": RECURSION_LIMIT}


def _invocar(ctx: Contexto, entrada: Any, config: dict[str, Any]) -> Respuesta | None:
    """Corre el grafo. Dos fallas conocidas devuelven una respuesta estandar y no la excepcion cruda:

    - exceder `recursion_limit` (registro M3) -> `limite_de_pasos`;
    - `ServicioNoDisponible` (un 4xx del modelo o una caida de red; ver `infraestructura/reintentos_modelo.py`)
      -> `servicio_no_disponible`, con el codigo si lo hay.

    Cualquier otro error sale visible. En ambos casos el hilo queda a medias, como con cualquier excepcion de un nodo:
    el siguiente mensaje de ese hilo lanzaria `HiloInterrumpido` (limite conocido).
    """
    try:
        ctx.grafo.invoke(entrada, config)
    except GraphRecursionError:
        return Respuesta(mensajes.limite_de_pasos(), "limite_de_pasos")
    except ServicioNoDisponible as falla:
        return Respuesta(mensajes.servicio_no_disponible(falla.codigo), "servicio_no_disponible")
    return None


def pausa_de(estado: Any) -> dict[str, Any] | None:
    """La interrupcion pendiente, o None. Un `next` sin interrupcion NO es una pausa.

    Si un nodo lanzo una excepcion, el hilo conserva ese nodo en `next` pero sin interrupciones.
    """
    if not estado.next:
        return None
    for tarea in estado.tasks:
        for interrupcion in tarea.interrupts:
            return interrupcion.value
    nodos = ", ".join(estado.next)
    raise HiloInterrumpido(f"el hilo quedo a medias en el nodo: {nodos}")


def leer_respuesta(estado: Any) -> Respuesta:
    """Lo que el usuario debe ver: la pregunta o el texto de espera si hay pausa; si no, la respuesta."""
    pausa = pausa_de(estado)
    if pausa is not None:
        return Respuesta(pausa["texto"], "pregunta" if pausa["tipo"] == "pregunta" else "en_aprobacion")
    return Respuesta(estado.values["respuesta"], estado.values["resultado"])


def _correr_riesgo(
    ctx: Contexto, *, id_hilo: str, id_mensaje: str, canal: str, recibido_en: str,
    enmascarado: str, bandera: str, evaluacion: list[dict[str, Any]], empresa_id: str,
) -> Respuesta:
    """Corrida auxiliar de DP-15: el grafo atiende el riesgo sin tocar el hilo que espera aprobacion."""
    config = configuracion_de_hilo(f"{id_hilo}{SUFIJO_DE_RIESGO}")
    entrada: dict[str, Any] = {
        "empresa_id": empresa_id, "id_hilo": id_hilo, "id_mensaje": id_mensaje, "canal": canal,
        "recibido_en": recibido_en, "mensajes": Overwrite([enmascarado]),
        "bandera": bandera, "evaluacion": evaluacion, "es_respuesta": False,
    }
    # una corrida nueva cada vez, aunque la anterior termino
    desborde = _invocar(ctx, entrada | _REINICIO, config)
    return desborde or leer_respuesta(ctx.grafo.get_state(config))


# --- Lo que toda entrada de un usuario hace antes y despues del grafo (lo comparten el chat y el formulario, SDD 015)


@dataclass(frozen=True)
class Evaluado:
    """Un texto ya pasado por el Guardian y por las listas de riesgo. El original no viaja en este objeto."""

    enmascarado: str
    bandera: str
    evaluacion: list[dict[str, Any]]  # activaciones listas para el estado del grafo
    salida: Salida
    avisos: tuple[str, ...]

    @property
    def hay_riesgo(self) -> bool:
        return self.salida in (Salida.EMERGENCIA, Salida.ESCALAMIENTO)


def comprobar_empresa(ctx: Contexto, empresa_id: str) -> None:
    """FR-39 y BR-16: la empresa la fija la configuracion, no quien llama. El mensaje no incluye texto del usuario."""
    if empresa_id != ctx.config.empresa_id:
        raise ValueError(
            f"empresa_id {empresa_id!r} no coincide con la configuracion ({ctx.config.empresa_id!r})"
        )


def respuesta_duplicada(ctx: Contexto, empresa_id: str, id_mensaje: str) -> Respuesta | None:
    """BR-7, FR-26: un `id_mensaje` ya respondido devuelve lo mismo sin tocar el grafo."""
    previo = ctx.registro.buscar_mensaje(empresa_id, id_mensaje)
    if previo is not None and previo["respuesta"] is not None:
        return Respuesta(previo["respuesta"], "duplicado")
    return None


def evaluar_texto(ctx: Contexto, texto: str | None, enmascarado: str | None = None) -> Evaluado:
    """El Guardian y las listas, ANTES del grafo. `enmascarado` sustituye al del Guardian cuando quien llama ya
    armo un texto enmascarado por partes (el formulario)."""
    resultado = guardar(texto)
    enmascarado = resultado.texto_enmascarado if enmascarado is None else enmascarado
    evaluado = evaluar_listas(
        texto_original=texto or "", texto_enmascarado=enmascarado, criterios=ctx.config.criterios
    )
    salida = decidir_precedencia(EvaluacionRiesgo(evaluado.activaciones), resultado.bandera)
    return Evaluado(
        enmascarado, resultado.bandera.value, activaciones_a_dicts(evaluado.activaciones), salida, resultado.avisos
    )


def cerrar_turno(
    ctx: Contexto, *, empresa_id: str, id_mensaje: str, id_hilo: str, recibido_en: str,
    respuesta: Respuesta, evaluado: Evaluado, hilo_origen: str | None = None,
) -> Respuesta:
    """Anade el aviso de credencial y guarda el turno (solo texto enmascarado) para la conversacion de la web."""
    # BR-8: se avisa que se oculto una credencial. No en una emergencia: nada debe distraer de las instrucciones.
    if "credencial" in evaluado.avisos and evaluado.salida is not Salida.EMERGENCIA:
        respuesta = Respuesta(mensajes.con_advertencia_de_credencial(respuesta.respuesta), respuesta.resultado)
    ctx.registro.guardar_mensaje(  # spec 006
        empresa_id, id_mensaje, id_hilo, recibido_en, respuesta.respuesta,
        texto_enmascarado=evaluado.enmascarado, resultado=respuesta.resultado, hilo_origen=hilo_origen,
    )
    return respuesta


def enviar_mensaje(
    ctx: Contexto,
    *,
    empresa_id: str,
    id_hilo: str,
    id_mensaje: str,
    canal: str,
    texto: str | None,
    contacto: str | None,
) -> Respuesta:
    comprobar_empresa(ctx, empresa_id)  # ANTES de tocar el grafo, las tablas o el Guardian (spec 004 Q4)
    registro = ctx.registro
    previa = respuesta_duplicada(ctx, empresa_id, id_mensaje)
    if previa is not None:
        return previa

    evaluado = evaluar_texto(ctx, texto)  # `texto` no sale de esta funcion
    evaluacion, enmascarado, bandera = evaluado.evaluacion, evaluado.enmascarado, evaluado.bandera
    recibido_en = ctx.reloj.ahora().isoformat()
    config = configuracion_de_hilo(id_hilo)

    if contacto:
        registro.guardar_contacto(empresa_id, id_hilo, contacto)  # FR-19: fuera del estado

    estado = ctx.grafo.get_state(config)
    hay_riesgo = evaluado.hay_riesgo
    try:
        pausa, a_medias = pausa_de(estado), False
    except HiloInterrumpido:
        if not hay_riesgo:
            raise
        pausa, a_medias = None, True
    reinicia = pausa is None and not a_medias and estado.values.get("resultado") == "entrada_vacia"
    cerrado = a_medias or (pausa is None and bool(estado.values) and not reinicia)
    esperando = pausa is not None and pausa["tipo"] == "aprobacion"
    if hay_riesgo and (cerrado or esperando):
        # DP-15: BR-13 y BR-18 piden evaluar CADA mensaje, tambien con el hilo cerrado o a medias (SRS 4.2;
        # spec 006 §6). El riesgo corre en un hilo auxiliar (mismo `id_hilo` dentro del estado, asi P-8 sigue
        # siendo un correo por hilo y tipo): el hilo no se reabre y la aprobacion sigue esperando.
        respuesta = _correr_riesgo(
            ctx, id_hilo=id_hilo, id_mensaje=id_mensaje, canal=canal, recibido_en=recibido_en,
            enmascarado=enmascarado, bandera=bandera, evaluacion=evaluacion, empresa_id=empresa_id,
        )
    elif cerrado:
        respuesta = Respuesta(mensajes.hilo_cerrado(), "cerrado")
    elif esperando:
        # Durante la espera no se reanuda nada: la aprobacion solo la decide `decidir_aprobacion`.
        respuesta = Respuesta(mensajes.espera_aprobacion(), "en_aprobacion")
    else:
        if pausa is None:
            entrada: dict[str, Any] = {
                "empresa_id": empresa_id, "id_hilo": id_hilo, "id_mensaje": id_mensaje,
                "canal": canal, "recibido_en": recibido_en, "mensajes": [enmascarado],
                "bandera": bandera, "evaluacion": evaluacion, "es_respuesta": False,
            }
            if reinicia:
                entrada |= _REINICIO | {"mensajes": Overwrite([enmascarado])}
            desborde = _invocar(ctx, entrada, config)
        else:
            # DP-8: siempre un diccionario; `Command(resume=None)` revienta en LangGraph 1.2.24.
            desborde = _invocar(
                ctx,
                Command(resume={"mensaje": enmascarado, "bandera": bandera, "evaluacion": evaluacion}),
                config,
            )
        respuesta = desborde or leer_respuesta(ctx.grafo.get_state(config))

    return cerrar_turno(
        ctx, empresa_id=empresa_id, id_mensaje=id_mensaje, id_hilo=id_hilo, recibido_en=recibido_en,
        respuesta=respuesta, evaluado=evaluado,
    )
