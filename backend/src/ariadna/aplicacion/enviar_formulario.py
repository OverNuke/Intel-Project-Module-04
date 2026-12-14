"""Formulario manual de respaldo (SDD 015): levantar una solicitud cuando el modelo no esta disponible.

Salta el modelo, no las reglas: el Guardian, las listas de riesgo, la aprobacion y el plazo son los mismos.
Aqui no hay prioridad, impacto ni urgencia: los fija TI al decidir (BR-3).
"""

from collections.abc import Mapping
from typing import Any

from ariadna.aplicacion.contexto import Contexto
from ariadna.aplicacion.enviar_mensaje import (
    Respuesta,
    cerrar_turno,
    comprobar_empresa,
    configuracion_de_hilo,
    evaluar_texto,
    leer_respuesta,
    respuesta_duplicada,
)
from ariadna.aplicacion.ver_estado import situacion_de
from ariadna.dominio import formulario
from ariadna.dominio.completitud import faltante
from ariadna.dominio.guardian import Bandera, guardar


class FormularioInvalido(ValueError):
    """El formulario no se puede aceptar. `codigo` y `campos` son nombres nuestros, nunca lo que escribio el usuario."""

    def __init__(self, codigo: str, campos: tuple[str, ...] = ()) -> None:
        super().__init__(codigo)
        self.codigo = codigo
        self.campos = campos


def fila_del_catalogo(ctx: Contexto, categoria: str, subcategoria: str) -> Mapping[str, str] | None:
    return next(
        (f for f in ctx.config.catalogo_ti if (f["categoria"], f["subcategoria"]) == (categoria, subcategoria)),
        None,
    )


def obligatorios_de(fila: Mapping[str, str]) -> list[str]:
    return [c for c in fila["campos_obligatorios"].split("|") if c]


def formulario_disponible(ctx: Contexto, id_hilo: str, destino: str | None = None) -> bool:
    """El formulario solo se ofrece tras una falla del modelo, y una vez: no es el canal principal (spec 015).

    `destino` es el hilo al que se quiere enviar: repetirlo no cuenta como un segundo envio.
    """
    empresa_id = ctx.config.empresa_id
    if ctx.registro.origen_usado(empresa_id, id_hilo, destino):
        return False
    filas = ctx.registro.conversacion(empresa_id, id_hilo)
    if filas and filas[-1]["resultado"] == "servicio_no_disponible":
        return True
    valores = ctx.grafo.get_state(configuracion_de_hilo(id_hilo)).values
    if valores.get("resultado") != "transferido" or valores.get("motivo") != "falla_modelo":
        return False
    return not ctx.registro.aviso_entregado(empresa_id, id_hilo, "transferencia")  # nadie se entero todavia


def catalogo_del_formulario(ctx: Contexto) -> dict[str, Any]:
    """Lo que la pantalla necesita para pintar el formulario; los nombres y los topes salen de un solo lugar."""
    categorias = []
    for fila in ctx.config.catalogo_ti:
        obligatorios = obligatorios_de(fila)
        categorias.append({
            "categoria": fila["categoria"],
            "subcategoria": fila["subcategoria"],
            "campos": [
                {"nombre": c, "etiqueta": formulario.ETIQUETAS.get(c, c)}
                for c in formulario.campos_propios(obligatorios)
            ],
            # las preguntas generales obligatorias para esta categoria
            "requeridos": list(formulario.faltantes(
                [c for c in obligatorios if c not in formulario.campos_propios(obligatorios)], {}
            )),
        })
    generales = [
        {"nombre": nombre, "etiqueta": formulario.ETIQUETAS[nombre], "largo": largo}
        for nombre, largo in formulario.LARGO_MAXIMO.items()
    ]
    return {"categorias": categorias, "generales": generales, "largoDeCampo": formulario.LARGO_DE_CAMPO_PROPIO}


def validar_formulario(
    ctx: Contexto, categoria: str, subcategoria: str, valores: Mapping[str, str]
) -> dict[str, str]:
    """Los campos en una linea y listos para el Guardian. Lanza `FormularioInvalido` y no guarda nada."""
    fila = fila_del_catalogo(ctx, categoria, subcategoria)
    if fila is None:
        raise FormularioInvalido("categoria_invalida")
    obligatorios = obligatorios_de(fila)
    permitidos = {*formulario.LARGO_MAXIMO, *formulario.campos_propios(obligatorios)}
    de_mas = tuple(sorted(set(valores) - permitidos))
    if de_mas:  # tambien `prioridad`, `impacto` y `urgencia`: el usuario no las fija
        raise FormularioInvalido("campo_no_permitido", de_mas)
    largos = tuple(
        c for c, v in valores.items() if len(v) > formulario.LARGO_MAXIMO.get(c, formulario.LARGO_DE_CAMPO_PROPIO)
    )
    if largos:
        raise FormularioInvalido("demasiado_largo", largos)

    campos = {c: formulario.preparar_valor(c, v) for c, v in valores.items() if v.strip()}
    sin_llenar = list(formulario.faltantes(obligatorios, campos))
    # "??" o solo emojis no dicen que ocurre (D-07).
    if "que_ocurre" not in sin_llenar and guardar(campos["que_ocurre"]).bandera is Bandera.VACIO:
        sin_llenar.insert(0, "que_ocurre")
    if sin_llenar:
        raise FormularioInvalido("faltan_datos", tuple(sin_llenar))
    return campos


def enviar_formulario(
    ctx: Contexto,
    *,
    empresa_id: str,
    id_hilo: str,
    id_mensaje: str,
    categoria: str,
    subcategoria: str,
    valores: Mapping[str, str],
    contacto: str | None,
    hilo_origen: str | None = None,
) -> Respuesta:
    comprobar_empresa(ctx, empresa_id)
    previa = respuesta_duplicada(ctx, empresa_id, id_mensaje)
    if previa is not None:
        return previa

    campos = validar_formulario(ctx, categoria, subcategoria, valores)

    config = configuracion_de_hilo(id_hilo)
    previo = ctx.grafo.get_state(config)
    reintento = previo.values.get("canal") == formulario.CANAL and previo.values.get("id_mensaje") == id_mensaje
    if previo.values and not reintento:
        raise FormularioInvalido("hilo_en_uso")  # el hilo que fallo quedo a medias: la solicitud usa uno nuevo
    # Las listas leen lo que se escribio (solo en memoria, P-9); a la base y al estado llega lo enmascarado, campo
    # por campo para que una mascara no se coma el rotulo de la linea.
    enmascarados = {c: guardar(v).texto_enmascarado for c, v in campos.items() if not faltante(v)}
    evaluado = evaluar_texto(
        ctx, "\n".join(valores.values()), formulario.armar_descripcion(enmascarados)
    )
    recibido_en = previo.values["recibido_en"] if reintento else ctx.reloj.ahora().isoformat()
    if contacto:
        ctx.registro.guardar_contacto(empresa_id, id_hilo, contacto)  # FR-19: fuera del estado

    # R4-001: el envio pudo fallar despues de que el grafo empezo. El mismo envio se termina, no se rechaza: a medias
    # se reanuda (sin modelo; la aprobacion se reutiliza y cada aviso sale una vez) y, si ya llego, solo se guarda.
    if not reintento:
        ctx.grafo.invoke(  # sin agentes en este camino: no puede fallar por el modelo
            {
                "empresa_id": empresa_id, "id_hilo": id_hilo, "id_mensaje": id_mensaje, "canal": formulario.CANAL,
                "recibido_en": recibido_en, "mensajes": [evaluado.enmascarado], "bandera": evaluado.bandera,
                "evaluacion": evaluado.evaluacion, "es_respuesta": False,
                "categoria": categoria, "subcategoria": subcategoria, "campos": enmascarados,
            },
            config,
        )
    elif situacion_de(previo) == "interrumpido":
        ctx.grafo.invoke(None, config)
    return cerrar_turno(
        ctx, empresa_id=empresa_id, id_mensaje=id_mensaje, id_hilo=id_hilo, recibido_en=recibido_en,
        respuesta=leer_respuesta(ctx.grafo.get_state(config)), evaluado=evaluado, hilo_origen=hilo_origen,
    )
