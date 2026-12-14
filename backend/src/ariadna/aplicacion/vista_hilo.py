"""La vista de un hilo tal como la pinta el frontend (spec 006 §2.3 y §4; `frontend/src/domain/hilo.ts`).

Solo LEE: el estado del grafo, la conversacion guardada, las activaciones de riesgo y la ficha de aprobacion.
Nada de aqui decide el negocio, y nunca se lee el contacto del solicitante (BR-9, FR-19).

Quien llama debe impedir que otro hilo de ejecucion este corriendo el grafo de ese mismo `id_hilo`: a mitad de una
corrida, el estado parece "a medias".
"""

import re
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from ariadna.aplicacion.contexto import Contexto
from ariadna.aplicacion.enviar_formulario import formulario_disponible
from ariadna.aplicacion.enviar_mensaje import configuracion_de_hilo
from ariadna.aplicacion.ver_estado import situacion_de
from ariadna.dominio import mensajes
from ariadna.dominio.riesgo import TipoRiesgo

# Los mismos 17 y en el mismo orden que `ESTADOS_DE_HILO` del frontend (una prueba los compara).
ESTADOS_DE_HILO = (
    "procesando", "seguimiento", "en_revision", "aprobada", "rechazada", "sin_respuesta_24h", "emergencia",
    "escalamiento", "prioridad_critica", "preguntas_agotadas", "pidio_persona", "confidencial", "falla_modelo",
    "area_distinta", "fuera_de_alcance", "bloqueado", "hilo_cerrado",
)

_MARCA = re.compile(r"\[(NOMBRE|CORREO|TEL|EXT|EMPLEADO|RFC|CURP|NSS|CLABE|TARJETA|CLAVE)\]")

_POR_RESULTADO = {
    "registrado": "aprobada",
    "rechazado": "rechazada",
    "expirado": "sin_respuesta_24h",
    "bloqueado": "bloqueado",
    "entrada_vacia": "seguimiento",  # Ariadna pregunto "¿Qué problema tienes?"
}
# `categoria_sensible` no esta: no es "pidio una persona". Cae en `hilo_cerrado`, que es lo cierto.
_POR_MOTIVO = {
    "emergencia": "emergencia",
    "escalamiento": "escalamiento",
    "prioridad_critica": "prioridad_critica",
    "preguntas_agotadas": "preguntas_agotadas",
    "falla_modelo": "falla_modelo",
    "formato_invalido": "falla_modelo",  # DP-17: el mismo texto
}
_RESULTADOS_DE_UNA_DECISION = {"registrado", "rechazado", "expirado"}


def estado_de_hilo(
    *, situacion: str | None, resultado: str | None, motivo: str | None, ruta: str | None,
    vencida: bool = False, escrito_tras_cerrar: bool = False,
) -> str:
    """Traduce lo que sabe el backend a uno de los 17 estados. Pura.

    `procesando` es solo del cliente. `pidio_persona` y `confidencial` nunca salen: ningun codigo los detecta.
    Un hilo a medias o ya cerrado se pinta `hilo_cerrado` y no se reabre.
    """
    if escrito_tras_cerrar or situacion == "interrumpido":
        return "hilo_cerrado"
    if situacion is None or situacion == "esperando_respuesta":
        return "seguimiento"
    if situacion == "esperando_aprobacion":
        return "sin_respuesta_24h" if vencida else "en_revision"
    if resultado in _POR_RESULTADO:
        return _POR_RESULTADO[resultado]
    if resultado == "limite":
        return "fuera_de_alcance" if ruta == "fuera_de_alcance" else "area_distinta"
    return _POR_MOTIVO.get(motivo or "", "hilo_cerrado")


def fragmentos(texto: str) -> list[str | dict[str, str]]:
    """`Fragmento[]` del frontend: las marcas conocidas del Guardian salen aparte; lo demas, como texto."""
    partes: list[str | dict[str, str]] = []
    desde = 0
    for marca in _MARCA.finditer(texto):
        if marca.start() > desde:
            partes.append(texto[desde:marca.start()])
        partes.append({"marca": marca.group(1)})
        desde = marca.end()
    if desde < len(texto):
        partes.append(texto[desde:])
    return partes or [texto]


def _mensaje(id_mensaje: str, autor: str, texto: str) -> dict[str, Any]:
    return {"id": id_mensaje, "autor": autor, "contenido": fragmentos(texto)}


def _conversacion(id_hilo: str, filas: list[dict[str, Any]], valores: Mapping[str, Any], terminado: bool):
    """Los turnos guardados y, en su lugar, el aviso de la decision (que no llega como mensaje del usuario)."""
    decision = None
    # Un borrador manual critico termina "transferido" DESPUES de una decision de TI: tambien se anuncia.
    decidida = valores.get("resultado") == "transferido" and valores.get("decidido_en")
    if terminado and (valores.get("resultado") in _RESULTADOS_DE_UNA_DECISION or decidida):
        decision = _mensaje(f"{id_hilo}:decision", "ariadna", valores["respuesta"])
        decidido = datetime.fromisoformat(valores["decidido_en"])
    salida: list[dict[str, Any]] = []
    for fila in filas:
        # La decision va antes del primer turno posterior: uno que ya encontro el hilo cerrado, o uno mas tardio.
        if decision and (fila["resultado"] == "cerrado" or datetime.fromisoformat(fila["recibido_en"]) > decidido):
            salida.append(decision)
            decision = None
        if fila["texto_enmascarado"] is not None:
            salida.append(_mensaje(f"{fila['id_mensaje']}:usuario", "usuario", fila["texto_enmascarado"]))
        if fila["respuesta"] is not None:
            advertencia, respuesta = mensajes.separar_advertencia(fila["respuesta"])
            if advertencia:  # BR-8: mensaje propio, antes de la respuesta (spec 011)
                salida.append(_mensaje(f"{fila['id_mensaje']}:aviso", "ariadna", advertencia))
            salida.append(_mensaje(f"{fila['id_mensaje']}:ariadna", "ariadna", respuesta))
    if decision:
        salida.append(decision)
    return salida


def _aviso_fijo(ctx: Contexto, id_hilo: str, datos: dict[str, Any]) -> str | None:
    """BR-15: sale de `activaciones`, que nunca se borra; asi el aviso no desaparece al cambiar el estado."""
    empresa_id = ctx.config.empresa_id
    tipos = [fila["tipo"] for fila in ctx.registro.activaciones_de(empresa_id, id_hilo)]
    escalados = [t for t in tipos if t != TipoRiesgo.EMERGENCIA.value]
    if escalados:
        descripcion, area = mensajes.destino_de_escalamiento(escalados[0])  # un area, nunca una direccion (P-1)
        datos["escalamiento"] = {"tipo": descripcion, "contacto": area}
    if TipoRiesgo.EMERGENCIA.value in tipos:
        aviso, tipo = "emergencia", TipoRiesgo.EMERGENCIA.value
    elif escalados:
        aviso, tipo = "escalamiento", escalados[0]
    else:
        return None
    # D-17, P-8 y spec 012: «avisado» es que el aviso SALIO A UNA PERSONA, lo mismo que dice el texto del chat.
    datos["avisado"] = ctx.registro.aviso_entregado(empresa_id, id_hilo, tipo)
    return aviso


def ver_hilo(ctx: Contexto, *, id_hilo: str) -> dict[str, Any]:
    empresa_id = ctx.config.empresa_id
    estado = ctx.grafo.get_state(configuracion_de_hilo(id_hilo))
    valores = estado.values
    situacion = situacion_de(estado) if valores else None
    filas = ctx.registro.conversacion(empresa_id, id_hilo)

    # El frontend escribe "ext. {numero}": aqui van solo los digitos.
    datos: dict[str, Any] = {"extensionEmergencias": "".join(c for c in ctx.config.numero_interno if c.isdigit())}
    ficha = ctx.registro.ficha_de_aprobacion(empresa_id, id_hilo)
    if ficha and ficha["referencia"]:
        datos["referencia"] = ficha["referencia"]
    if valores.get("folio"):  # solo existe tras una aprobacion (BR-11)
        datos |= {"folio": valores["folio"], "prioridad": valores["prioridad"], "fechaLimite": valores["fecha_limite"]}
    aviso = _aviso_fijo(ctx, id_hilo, datos)
    datos["borradorEnChat"] = False  # el chat no puede leer borradores de la mesa (spec 006 §3)
    if formulario_disponible(ctx, id_hilo):
        datos["formularioDisponible"] = True  # SDD 015: solo tras una falla del modelo

    vence_en = valores.get("vence_en")
    hilo: dict[str, Any] = {
        "id": id_hilo,
        "estado": estado_de_hilo(
            situacion=situacion, resultado=valores.get("resultado"), motivo=valores.get("motivo"),
            ruta=valores.get("ruta"),
            vencida=vence_en is None or ctx.reloj.ahora() >= datetime.fromisoformat(vence_en),
            escrito_tras_cerrar=any(fila["resultado"] == "cerrado" for fila in filas),
        ),
        "mensajes": _conversacion(id_hilo, filas, valores, situacion == "terminado"),
        "opciones": [],
        "datos": datos,
    }
    if aviso:
        hilo["avisoFijo"] = aviso
    return hilo
