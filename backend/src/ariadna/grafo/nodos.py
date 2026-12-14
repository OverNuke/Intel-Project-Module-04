"""Nodos del grafo (diseno del agente y plan seccion 4, fuera del repo).

`crear_nodos` recibe los puertos (P-20) y devuelve un diccionario nombre -> funcion.
Cada nodo recibe el estado y devuelve SOLO lo que cambia. Los nodos con efecto externo
(registrar, transferir, medir...) son idempotentes: ADR-0001 dice que al reanudar una pausa
el nodo se ejecuta otra vez desde el inicio.

Los enrutadores (al final) leen solo campos que el nodo anterior escribe SIEMPRE, aunque sea
con None: el estado persiste entre pausas y un valor viejo podria desviar un turno posterior.
"""

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timedelta
from typing import Any

from langgraph.config import get_config
from langgraph.types import interrupt
from pydantic import ValidationError

from ariadna.agentes.contratos import (
    CategoriaCatalogo,
    EntradaClasificador,
    EntradaEnrutador,
    EntradaRedactor,
    EntradaValidador,
    ErrorDeModelo,
    FallaDeModelo,
    SalidaClasificador,
    SalidaEnrutador,
    SalidaRedactor,
    SalidaValidador,
    interpretar,
)
from ariadna.dominio import mensajes
from ariadna.dominio.completitud import IMPACTOS, URGENCIAS, Clasificacion, Extraccion, evaluar_completitud
from ariadna.dominio.fechas import fecha_legible
from ariadna.dominio.formato import verificar_formato
from ariadna.dominio.formulario import CANAL as CANAL_FORMULARIO
from ariadna.dominio.formulario import armar_descripcion, armar_resumen
from ariadna.dominio.guardian import Bandera
from ariadna.dominio.modo import Modo, decidir_modo, es_critica
from ariadna.dominio.prioridad import calcular_prioridad
from ariadna.dominio.texto import a_bool
from ariadna.dominio.riesgo import (
    EvaluacionRiesgo,
    Salida,
    SenalEnrutador,
    TipoRiesgo,
    decidir_precedencia,
    destinos_de_aviso,
    evaluar_senal,
    validar_senal,
)
from ariadna.dominio.sla import calcular_fecha_limite
from ariadna.grafo.avisos import armar_correo, enviar_aviso_unico
from ariadna.grafo.estado import (
    SUFIJO_DE_RIESGO,
    activaciones_a_dicts,
    activaciones_desde_dicts,
    senal_a_dict,
    senal_desde_dict,
)
from ariadna.grafo.herramientas import DatosDelTicket, EntradaRegistrarTicket
from ariadna.grafo.reintentos import llamar_con_respaldo

Nodo = Callable[[Mapping[str, Any]], dict[str, Any]]

_RESUMEN_MAXIMO = 100
_VIGENCIA_DE_LA_APROBACION = timedelta(hours=24)  # FR-25
_MAX_REDACCIONES = 2  # criterio 22: una redaccion y una mas


class ModoNoSoportado(RuntimeError):
    """La politica devolvio un modo que V1 no ejecuta (P-18)."""


def _pendiente(nombre: str, tarea: str) -> Nodo:
    def nodo(estado: Mapping[str, Any]) -> dict[str, Any]:
        raise NotImplementedError(f"el nodo {nombre!r} es de la tarea {tarea}")

    return nodo


# Lo que un borrador manual no tiene hasta que TI decide.
_CAMPOS_DE_LA_PRIORIDAD = frozenset({"impacto", "urgencia", "prioridad", "sla_horas", "fecha_limite_sla"})


def _es_manual(estado: Mapping[str, Any]) -> bool:
    return estado.get("canal") == CANAL_FORMULARIO


def crear_nodos(
    *, agentes, notificador, festivos, registro, config, reloj, esperas, dormir
) -> dict[str, Nodo]:
    def ahora() -> str:
        return reloj.ahora().isoformat()

    catalogo = [
        CategoriaCatalogo(
            categoria=f["categoria"],
            subcategoria=f["subcategoria"],
            campos_obligatorios=[c for c in f["campos_obligatorios"].split("|") if c],
        )
        for f in config.catalogo_ti
    ]
    pares_del_catalogo = {(c.categoria, c.subcategoria) for c in catalogo}
    codigos_de_area = {a.codigo for a in config.areas}

    def llamar(nombre: str, entrada: Any, validar: Callable[[Any], Any]) -> Any:
        """Principal con reintentos, luego el respaldo (FR-27). Lanza `FallaDeModelo`."""
        return llamar_con_respaldo(
            getattr(agentes.principal, nombre), getattr(agentes.respaldo, nombre), entrada,
            esperas=esperas, dormir=dormir, validar=validar,
        )

    # --- Riesgo y bloqueo

    def evaluar_riesgo(estado: Mapping[str, Any]) -> dict[str, Any]:
        activaciones = activaciones_desde_dicts(estado.get("evaluacion"))
        bandera = Bandera(estado.get("bandera", Bandera.NINGUNA.value))
        salida = decidir_precedencia(
            EvaluacionRiesgo(activaciones), bandera, es_respuesta=estado.get("es_respuesta", False)
        )
        empresa_id, id_hilo = estado["empresa_id"], estado["id_hilo"]
        if activaciones:
            registro.guardar_activaciones(empresa_id, id_hilo, activaciones)
        if salida == Salida.BLOQUEADO:
            registro.auditar(empresa_id, id_hilo, "denegar", "bandera_bloqueado", ahora())
        elif salida in (Salida.EMERGENCIA, Salida.ESCALAMIENTO):
            motivo = f"{salida.value}; bandera={bandera.value}"
            registro.auditar(empresa_id, id_hilo, "escalar", motivo, ahora())
        return {"salida_riesgo": salida.value}

    def responder_bloqueo(estado: Mapping[str, Any]) -> dict[str, Any]:
        return {"respuesta": mensajes.bloqueado(), "resultado": "bloqueado", "motivo": "bloqueado"}

    # --- Enrutador y senal (FR-8, FR-47)

    def _validar_enrutador(salida: Any) -> SalidaEnrutador:
        interpretada = interpretar(SalidaEnrutador, salida)
        if interpretada.area is not None and interpretada.area not in codigos_de_area:
            raise ErrorDeModelo(f"area desconocida: {interpretada.area!r}")
        return interpretada

    def enrutar(estado: Mapping[str, Any]) -> dict[str, Any]:
        entrada = EntradaEnrutador(texto=estado["mensajes"][0], areas=list(config.areas))
        try:
            salida = llamar("enrutador", entrada, _validar_enrutador)
        except FallaDeModelo:
            return {"motivo": "falla_modelo", "ruta": None, "area": None, "senal": None}
        senal = salida.escalamiento
        return {
            "motivo": None,
            "ruta": salida.ruta,
            "area": salida.area,
            "senal": senal_a_dict(SenalEnrutador(senal.tipo, senal.criterio, senal.evidencia))
            if senal else None,
        }

    def verificar_senal(estado: Mapping[str, Any]) -> dict[str, Any]:
        senal = senal_desde_dict(estado["senal"])
        texto = estado["mensajes"][0]
        if senal is not None and validar_senal(senal, texto):
            nuevas = evaluar_senal(senal, texto, config.contactos_por_tipo).activaciones
            todas = activaciones_desde_dicts(estado.get("evaluacion")) + nuevas
            return {"evaluacion": activaciones_a_dicts(todas), "salida_riesgo": Salida.ESCALAMIENTO.value}
        if senal is not None and senal.tipo != "ninguno":
            # Una senal inventada o sin cita literal se ignora, pero queda auditada (FR-47).
            registro.auditar(
                estado["empresa_id"], estado["id_hilo"], "permitir", "senal_ignorada", ahora()
            )
        return {"salida_riesgo": Salida.CONTINUAR.value}

    # --- Validador, Clasificador y completitud (FR-9, FR-13, FR-48)

    def validar(estado: Mapping[str, Any]) -> dict[str, Any]:
        entrada = EntradaValidador(mensajes=list(estado["mensajes"]), catalogo=catalogo)
        try:
            salida = llamar("validador", entrada, lambda s: interpretar(SalidaValidador, s))
        except FallaDeModelo:
            return {"motivo": "falla_modelo"}
        return {
            "motivo": None,
            "campos": dict(salida.campos),
            "faltantes_modelo": list(salida.faltantes),
            "pregunta_modelo": salida.pregunta,
        }

    def _validar_clasificacion(salida: Any) -> SalidaClasificador:
        interpretada = interpretar(SalidaClasificador, salida)
        if (interpretada.categoria, interpretada.subcategoria) not in pares_del_catalogo:
            raise ErrorDeModelo(
                f"categoria fuera del catalogo: {interpretada.categoria!r} / {interpretada.subcategoria!r}"
            )
        if interpretada.impacto is not None and interpretada.impacto not in IMPACTOS:
            raise ErrorDeModelo(f"impacto fuera de la escala: {interpretada.impacto!r}")
        if interpretada.urgencia is not None and interpretada.urgencia not in URGENCIAS:
            raise ErrorDeModelo(f"urgencia fuera de la escala: {interpretada.urgencia!r}")
        return interpretada

    def clasificar(estado: Mapping[str, Any]) -> dict[str, Any]:
        entrada = EntradaClasificador(
            mensajes=list(estado["mensajes"]), campos=dict(estado["campos"]), catalogo=catalogo
        )
        try:
            salida = llamar("clasificador", entrada, _validar_clasificacion)
        except FallaDeModelo:
            return {"motivo": "falla_modelo"}
        return {
            "motivo": None,
            "categoria": salida.categoria,
            "subcategoria": salida.subcategoria,
            "impacto": salida.impacto,
            "urgencia": salida.urgencia,
        }

    def completitud(estado: Mapping[str, Any]) -> dict[str, Any]:
        resultado = evaluar_completitud(
            config.catalogo_ti,
            Extraccion(
                campos=estado["campos"],
                faltantes=estado["faltantes_modelo"],
                pregunta=estado["pregunta_modelo"],
            ),
            Clasificacion(
                estado["categoria"], estado["subcategoria"], estado["impacto"], estado["urgencia"]
            ),
            estado.get("num_preguntas", 0),
            max_preguntas=config.max_preguntas,  # BR-14(b): el tope es de la empresa (spec 005)
        )
        return {
            "estado_completitud": resultado.estado.value,
            "motivo": resultado.motivo,
            "faltantes": list(resultado.faltantes),
            "pregunta": resultado.pregunta,
            "num_preguntas": resultado.preguntas_hechas,
            "campos": dict(resultado.campos),
            "impacto": resultado.impacto,
            "urgencia": resultado.urgencia,
        }

    # --- Pregunta de seguimiento (FR-10, FR-11, P-15)

    def preguntar(estado: Mapping[str, Any]) -> dict[str, Any]:
        # Antes del interrupt no se hace nada: al reanudar el nodo corre otra vez desde el inicio.
        valor = interrupt({"tipo": "pregunta", "texto": estado["pregunta"]})
        if not isinstance(valor, Mapping) or not {"mensaje", "bandera", "evaluacion"} <= valor.keys():
            raise ValueError(
                "la respuesta a una pregunta debe ser un diccionario con mensaje, bandera y evaluacion"
            )
        return {
            "mensajes": [valor["mensaje"]],  # ya enmascarado por `enviar_mensaje`
            "preguntas": [estado["pregunta"]],
            "bandera": valor["bandera"],
            "evaluacion": valor["evaluacion"],
            "es_respuesta": True,  # P-15: la bandera `vacio` se ignora en una respuesta
        }

    # --- Formulario manual (SDD 015): el borrador sale de una plantilla, sin ningun modelo

    def armar_borrador_manual(estado: Mapping[str, Any]) -> dict[str, Any]:
        return {  # como el Redactor, pero sin modelo: despues pasa por `verificar_formato`
            "resumen": armar_resumen(estado["categoria"], estado["campos"]),
            "descripcion": armar_descripcion(estado["campos"]),
            "motivo": None,
        }

    # --- Prioridad, SLA y modo (BR-3, BR-5, FR-14, FR-16, FR-32)

    def prioridad_sla(estado: Mapping[str, Any]) -> dict[str, Any]:
        prioridad = calcular_prioridad(config.matriz, estado["impacto"], estado["urgencia"])
        recibido = estado["recibido_en"]
        anio = datetime.fromisoformat(recibido).year
        try:
            # El SLA puede cruzar el fin de ano: se piden los festivos de este y del siguiente.
            dias = [*festivos.consultar(anio), *festivos.consultar(anio + 1)]
        except Exception:  # noqa: BLE001 - cualquier falla del proveedor degrada igual (FR-16)
            dias = None
        limite = calcular_fecha_limite(recibido, prioridad.sla_horas, dias, config.calendario)
        return {
            "prioridad": prioridad.prioridad,
            "sla_horas": float(prioridad.sla_horas),
            "fecha_limite": limite.fecha_limite.isoformat(),
            "nota_sla": limite.nota_sla or None,
        }

    def _es_sensible(categoria: str) -> bool:
        """La columna `sensible` del catalogo. En el chat la revisa `completitud`, que el formulario no recorre."""
        return any(f["categoria"] == categoria and a_bool(f["sensible"]) for f in config.catalogo_ti)

    def regla_modo(estado: Mapping[str, Any]) -> dict[str, Any]:
        modo = decidir_modo(
            prioridad=estado["prioridad"], mesa=config.mesa, categoria=estado["categoria"],
            politica=config.politica,
        )
        if modo == Modo.AUTOMATICO:
            raise ModoNoSoportado("el modo autónomo no existe en V1")
        motivo = None
        if modo == Modo.TRANSFERIR:
            motivo = "prioridad_critica" if es_critica(estado["prioridad"]) else "categoria_sensible"
        return {"modo": modo.value, "motivo": motivo}

    # --- Redactor y formato (FR-18, NFR-37)

    def redactar(estado: Mapping[str, Any]) -> dict[str, Any]:
        entrada = EntradaRedactor(
            categoria=estado["categoria"], subcategoria=estado["subcategoria"],
            impacto=estado["impacto"], urgencia=estado["urgencia"],
            campos=dict(estado["campos"]), mensajes=list(estado["mensajes"]),
        )
        try:
            salida = llamar("redactor", entrada, lambda s: interpretar(SalidaRedactor, s))
        except FallaDeModelo:
            return {"motivo": "falla_modelo"}
        return {
            "motivo": None,
            "resumen": salida.resumen,
            "descripcion": salida.descripcion,
            "intentos_formato": estado.get("intentos_formato", 0) + 1,
        }

    def _datos_del_ticket(estado: Mapping[str, Any]) -> dict[str, Any]:
        """Los campos de `DatosDelTicket`: los usa `verificar_formato` (antes de aprobar) y `registrar`."""
        fila = next(
            (f for f in config.catalogo_ti
             if (f["categoria"], f["subcategoria"]) == (estado["categoria"], estado["subcategoria"])),
            None,
        )
        return {
            "mesa": config.mesa,
            "tipo": fila["tipo_default"] if fila else estado.get("ruta"),
            "resumen": estado["resumen"], "descripcion": estado["descripcion"],
            "categoria": estado["categoria"], "subcategoria": estado["subcategoria"],
            "impacto": estado.get("impacto"), "urgencia": estado.get("urgencia"),
            "prioridad": estado.get("prioridad"), "sla_horas": estado.get("sla_horas"),
            "fecha_limite_sla": estado.get("fecha_limite"), "nota_sla": estado.get("nota_sla"),
            "estado": "registrado", "canal": estado.get("canal"),
            "id_hilo": estado["id_hilo"],
            "id_mensaje": estado["id_mensaje"],  # el del mensaje de origen del hilo (DP-11)
            "politica_aplicada": "politica_autonomia_v1", "recibido_en": estado["recibido_en"],
        }

    def _problemas_del_esquema(estado: Mapping[str, Any]) -> list[str]:
        """N-3: un borrador que no cabe en el ticket no llega al aprobador. Solo campo y tipo de error:
        nunca el valor, para no copiar el texto del borrador a `problemas_formato`."""
        try:
            DatosDelTicket(**_datos_del_ticket(estado))
        except ValidationError as error:
            # Un borrador manual aun no tiene prioridad: esos campos los valida `registrar`, ya con ella.
            aun_no = _CAMPOS_DE_LA_PRIORIDAD if _es_manual(estado) else frozenset()
            return [
                f"El campo {'.'.join(str(parte) for parte in e['loc'])} no cumple el esquema del ticket "
                f"({e['type']})."
                for e in error.errors()
                if e["loc"][0] not in aun_no
            ]
        return []

    def verificar_formato_nodo(estado: Mapping[str, Any]) -> dict[str, Any]:
        problemas = [
            *verificar_formato(estado["resumen"], estado["descripcion"]),
            *_problemas_del_esquema(estado),
        ]
        # Un borrador manual no se vuelve a redactar (no hay modelo): con un problema se transfiere.
        agotado = bool(problemas) and (_es_manual(estado) or estado["intentos_formato"] >= _MAX_REDACCIONES)
        return {"problemas_formato": problemas, "motivo": "formato_invalido" if agotado else None}

    # --- Aprobacion (FR-20, FR-25, D-51 a D-53)

    def avisar_aprobador(estado: Mapping[str, Any]) -> dict[str, Any]:
        empresa_id, id_hilo = estado["empresa_id"], estado["id_hilo"]
        solicitada = reloj.ahora()
        vence_en = registro.abrir_aprobacion(
            empresa_id, id_hilo, solicitada.isoformat(),
            (solicitada + _VIGENCIA_DE_LA_APROBACION).isoformat(),
        )
        registro.describir_aprobacion(
            empresa_id, id_hilo,
            resumen=estado["resumen"], categoria=estado["categoria"], prioridad=estado.get("prioridad"),
        )
        borrador = {
            "empresa_id": empresa_id, "mesa": config.mesa, "id_hilo": id_hilo,
            "categoria": estado["categoria"], "subcategoria": estado["subcategoria"],
            "resumen": estado["resumen"], "descripcion": estado["descripcion"],
        }
        if _es_manual(estado):  # todavia sin prioridad: la fija TI al decidir
            asunto, cuerpo = mensajes.correo_aprobacion_manual(**borrador)
        else:
            asunto, cuerpo = mensajes.correo_aprobacion(
                **borrador,
                impacto=estado["impacto"], urgencia=estado["urgencia"], prioridad=estado["prioridad"],
                fecha_limite=fecha_legible(estado["fecha_limite"]),
            )
        correo = armar_correo(config=config, tipo="aprobacion", id_hilo=id_hilo, asunto=asunto, cuerpo=cuerpo)
        enviado = enviar_aviso_unico(registro=registro, notificador=notificador, correo=correo)
        return {
            "vence_en": vence_en,  # el guardado en la tabla, aunque este nodo corra otra vez (N-1)
            "avisos": _unir_avisos(estado.get("avisos"), {"aprobacion": enviado}),
        }

    def esperar_aprobacion(estado: Mapping[str, Any]) -> dict[str, Any]:
        # Antes del interrupt no se hace nada: al reanudar el nodo corre otra vez desde el inicio.
        valor = interrupt({"tipo": "aprobacion", "texto": mensajes.espera_aprobacion()})
        cruda = valor.get("decision") if isinstance(valor, Mapping) else None
        decidido = reloj.ahora()
        # Expiracion perezosa (spec 004 M4, N-2, N-4): este nodo es la unica autoridad del plazo.
        # Toda decision que llega con `ahora >= vence_en` se ignora, sea cual sea su valor, y un
        # estado sin `vence_en` se trata como vencido: la ausencia nunca aprueba.
        vence_en = estado.get("vence_en")
        vencida = vence_en is None or decidido >= datetime.fromisoformat(vence_en)
        # D-51: solo `True` aprueba y solo `False` rechaza; cualquier otra cosa expira.
        if vencida:
            decision = "expirado"
        elif cruda is True:
            decision = "aprobado"
        elif cruda is False:
            decision = "rechazado"
        else:
            decision = "expirado"
        cambios: dict[str, Any] = {}
        if decision == "aprobado" and _es_manual(estado):
            # TI fija impacto y urgencia (la aplicacion ya los valido) y puede corregir la categoria.
            cambios = {"impacto": valor["impacto"], "urgencia": valor["urgencia"]}
            if valor.get("categoria"):
                cambios |= {
                    "categoria": valor["categoria"], "subcategoria": valor["subcategoria"],
                    "resumen": armar_resumen(valor["categoria"], estado["campos"]),
                }
            # Las MISMAS funciones que el chat (BR-3, FR-14, FR-32). Se llaman aqui, y no como otro paso del grafo,
            # para que `registrar` siga teniendo una sola entrada: esta, despues de la decision de una persona.
            cambios |= prioridad_sla({**estado, **cambios})
            cambios |= regla_modo({**estado, **cambios})
            if _es_sensible(cambios.get("categoria", estado["categoria"])):  # BR-15(b): sin folio
                cambios |= {"modo": Modo.TRANSFERIR.value, "motivo": cambios["motivo"] or "categoria_sensible"}
        return cambios | {
            "decision": decision,
            "aprobador_rol": config.aprobador_rol if decision != "expirado" else None,
            "decidido_en": decidido.isoformat(),
        }

    def responder_sin_registro(estado: Mapping[str, Any]) -> dict[str, Any]:
        """Rechazo o expiracion: sin ticket y sin folio. La aprobacion se cierra con fecha (BR-11)."""
        rechazado = estado["decision"] == "rechazado"
        registro.cerrar_aprobacion(
            estado["empresa_id"], estado["id_hilo"],
            "rechazada" if rechazado else "expirada",
            estado["decidido_en"], estado["aprobador_rol"],
        )
        if rechazado:
            return {"respuesta": mensajes.rechazado(), "resultado": "rechazado"}
        return {"respuesta": mensajes.sin_respuesta_24h(), "resultado": "expirado"}

    def registrar(estado: Mapping[str, Any]) -> dict[str, Any]:
        # Segunda linea de defensa de D-03 y BR-11: la arista ya solo llega aqui con `aprobado`.
        if estado.get("decision") != "aprobado":
            raise RuntimeError("registrar solo corre con la decision 'aprobado'")
        # M8a: el esquema valida ANTES de escribir (un ValidationError no deja nada a medias) y no admite
        # `empresa_id`, `folio` ni `contacto_solicitante`: el primero lo pone el codigo (BR-16).
        ticket = EntradaRegistrarTicket(
            **_datos_del_ticket(estado),
            modo_registro="aprobado",
            aprobador=estado["aprobador_rol"],  # un rol, nunca una direccion (D-52)
            aprobado_en=estado["decidido_en"],
        )
        resultado = registro.registrar_ticket(
            {**ticket.model_dump(), "empresa_id": config.empresa_id}
        )
        registro.cerrar_aprobacion(
            estado["empresa_id"], estado["id_hilo"], "aprobada", estado["decidido_en"],
            estado["aprobador_rol"],
        )
        return {"folio": resultado.folio}

    def responder_folio(estado: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "respuesta": mensajes.aprobado(
                folio=estado["folio"], prioridad=estado["prioridad"],
                fecha_limite=fecha_legible(estado["fecha_limite"]),
            ),
            "resultado": "registrado",
        }

    # --- Transferencia a una persona (emergencia, escalamiento o motivo)

    def transferir(estado: Mapping[str, Any]) -> dict[str, Any]:
        empresa_id, id_hilo = estado["empresa_id"], estado["id_hilo"]
        activaciones = activaciones_desde_dicts(estado.get("evaluacion"))
        if activaciones:
            registro.guardar_activaciones(empresa_id, id_hilo, activaciones)  # P-8: cada activacion
        fecha = fecha_legible(reloj.ahora())
        enviados: dict[str, bool] = {}

        def avisado(tipo: str) -> bool:
            """Lo que se le dice al usuario (D-17, spec 012): que se avisó solo si el aviso SALIO A UNA PERSONA.

            `enviados` (y `avisos` del estado) siguen diciendo «registrado»: con el correo simulado el envio no falla,
            pero tampoco llega a nadie.
            """
            return enviados[tipo] and registro.aviso_entregado(empresa_id, id_hilo, tipo)

        def enviar(tipo: str, asunto: str, cuerpo: str) -> None:
            correo = armar_correo(
                config=config, tipo=tipo, id_hilo=id_hilo, asunto=asunto, cuerpo=cuerpo
            )
            enviados[tipo] = enviar_aviso_unico(
                registro=registro, notificador=notificador, correo=correo
            )

        tipos = [t for t, _ in destinos_de_aviso(EvaluacionRiesgo(activaciones), config.contacto_ti)]
        for tipo in tipos:  # la emergencia va primero (destinos_de_aviso)
            de_este_tipo = [a for a in activaciones if a.tipo == tipo]
            if tipo == TipoRiesgo.EMERGENCIA:
                asunto, cuerpo = mensajes.correo_emergencia(
                    empresa_id=empresa_id, id_hilo=id_hilo, fecha=fecha,
                    mensaje_enmascarado=estado["mensajes"][-1],
                    contacto=registro.leer_contacto(empresa_id, id_hilo),
                    activaciones=de_este_tipo,
                )
            else:
                asunto, cuerpo = mensajes.correo_escalamiento(
                    empresa_id=empresa_id, id_hilo=id_hilo, tipo=tipo.value, fecha=fecha,
                    activaciones=de_este_tipo,
                )
            enviar(tipo.value, asunto, cuerpo)

        if TipoRiesgo.EMERGENCIA in tipos:
            motivo = "emergencia"
            respuesta = mensajes.emergencia(
                numero_emergencias=config.numero_emergencias,
                numero_interno=config.numero_interno,
                avisado=avisado("emergencia"),
            )
        elif tipos:
            motivo = "escalamiento"
            tipo = tipos[0]
            respuesta = mensajes.escalamiento(tipo=tipo.value, avisado=avisado(tipo.value))
        else:
            motivo = estado["motivo"]
            asunto, cuerpo = mensajes.correo_transferencia(
                empresa_id=empresa_id, id_hilo=id_hilo, motivo=motivo, fecha=fecha,
                resumen=_resumen(estado), categoria_probable=estado.get("categoria"),
                campos=_campos_como_texto(estado.get("campos")),
            )
            enviar("transferencia", asunto, cuerpo)
            respuesta = mensajes.texto_de_motivo(motivo, avisado=avisado("transferencia"))

        # Un borrador manual que al aprobarse resulto critico (D-05): se cierra su aprobacion sin registrar.
        # La condicion mira el estado de ESTE hilo, no si hay una fila pendiente: una emergencia escrita mientras
        # otra solicitud del mismo hilo espera aprobacion (DP-15) no debe cerrarla.
        if _es_manual(estado) and estado.get("decision") == "aprobado":
            registro.cerrar_aprobacion(
                empresa_id, id_hilo, "transferida", estado["decidido_en"], estado["aprobador_rol"]
            )

        return {
            "respuesta": respuesta,
            "avisos": _unir_avisos(estado.get("avisos"), enviados),
            "resultado": "transferido",
            "motivo": motivo,
        }

    # --- Entrada vacia y limites (D-07, FR-12)

    def pedir_problema(estado: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "respuesta": mensajes.entrada_vacia(), "resultado": "entrada_vacia",
            "motivo": "entrada_vacia",
        }

    def responder_limite(estado: Mapping[str, Any]) -> dict[str, Any]:
        texto = mensajes.fuera_de_alcance() if estado["ruta"] == "fuera_de_alcance" else mensajes.otra_area()
        return {"respuesta": texto, "resultado": "limite"}

    # --- Medicion (FR-30)

    def medir(estado: Mapping[str, Any]) -> dict[str, Any]:
        activaciones = activaciones_desde_dicts(estado.get("evaluacion"))
        primera = activaciones[0] if activaciones else None
        registrado = estado.get("resultado") == "registrado"
        # La corrida auxiliar comparte `id_hilo` con la conversacion: no reemplaza una solicitud ya medida (SDD 016),
        # pero si una fila que no cuenta como solicitud. El escalamiento queda completo en `activaciones`.
        auxiliar = get_config()["configurable"]["thread_id"].endswith(SUFIJO_DE_RIESGO)
        registro.medir({
            "empresa_id": estado["empresa_id"],
            "id_mensaje": estado["id_mensaje"],
            "id_hilo": estado["id_hilo"],
            "canal": estado.get("canal"),
            "mesa": config.mesa,
            "nivel_area": "catalogo",
            "ruta": estado.get("ruta"),
            "categoria_sugerida": estado.get("categoria"),
            "categoria_final": estado.get("categoria") if registrado else None,
            "modo_registro": "aprobado" if registrado else estado.get("modo"),
            "decision_aprobacion": estado.get("decision"),
            "motivo_rechazo_o_transferencia": estado.get("motivo"),
            "preguntas_seguimiento": estado.get("num_preguntas", 0),
            "escalamiento_criterio": primera.criterio_id if primera else None,
            "escalamiento_fuente": primera.fuente.value if primera else None,
            "recibido_en": estado.get("recibido_en"),
            "registrado_en": ahora() if registrado else None,
        }, conservar_solicitud=auxiliar)
        return {}

    return {
        "evaluar_riesgo": evaluar_riesgo,
        "responder_bloqueo": responder_bloqueo,
        "armar_borrador_manual": armar_borrador_manual,
        "enrutar": enrutar,
        "verificar_senal": verificar_senal,
        "validar": validar,
        "clasificar": clasificar,
        "completitud": completitud,
        "prioridad_sla": prioridad_sla,
        "regla_modo": regla_modo,
        "redactar": redactar,
        "verificar_formato": verificar_formato_nodo,
        "avisar_aprobador": avisar_aprobador,
        "esperar_aprobacion": esperar_aprobacion,
        "preguntar": preguntar,
        "responder_sin_registro": responder_sin_registro,
        "registrar": registrar,
        "responder_folio": responder_folio,
        "transferir": transferir,
        "medir": medir,
        # Tareas pendientes (se escriben con su prueba primero)
        "pedir_problema": pedir_problema,
        "responder_limite": responder_limite,
    }


# --- Auxiliares puros


def _resumen(estado: Mapping[str, Any]) -> str:
    texto = estado.get("resumen") or " ".join(estado.get("mensajes", [])[:1])
    return " ".join(texto.split())[:_RESUMEN_MAXIMO]


def _campos_como_texto(campos: Mapping[str, Any] | None) -> dict[str, str]:
    return {nombre: "No indicado" if valor is None else str(valor) for nombre, valor in (campos or {}).items()}


def _unir_avisos(
    anteriores: Sequence[Mapping[str, Any]] | None, nuevos: Mapping[str, bool]
) -> list[dict[str, Any]]:
    """Un aviso por tipo: el nuevo reemplaza al anterior del mismo tipo."""
    por_tipo = {a["tipo"]: a["enviado"] for a in (anteriores or ())}
    por_tipo.update(nuevos)
    return [{"tipo": tipo, "enviado": enviado} for tipo, enviado in por_tipo.items()]


# --- Enrutadores


def _si_falla_el_modelo(destino: str) -> Callable[[Mapping[str, Any]], str]:
    """Tras un agente: `motivo` lo escribe siempre (None si salio bien)."""

    def enrutador(estado: Mapping[str, Any]) -> str:
        return "transferir" if estado["motivo"] == "falla_modelo" else destino

    return enrutador


def tras_evaluar_riesgo(estado: Mapping[str, Any]) -> str:
    salida = estado["salida_riesgo"]
    if salida in (Salida.EMERGENCIA.value, Salida.ESCALAMIENTO.value):
        return "transferir"
    if salida == Salida.BLOQUEADO.value:
        return "responder_bloqueo"
    if salida == Salida.VACIO.value:
        return "pedir_problema"
    if _es_manual(estado):
        return "armar_borrador_manual"
    return "validar" if estado["es_respuesta"] else "enrutar"


def tras_verificar_senal(config_mesa: str) -> Callable[[Mapping[str, Any]], str]:
    def enrutador(estado: Mapping[str, Any]) -> str:
        if estado["salida_riesgo"] == Salida.ESCALAMIENTO.value:
            return "transferir"
        otra_area = estado["area"] is not None and estado["area"] != config_mesa
        if estado["ruta"] == "fuera_de_alcance" or otra_area:
            return "responder_limite"
        return "validar"

    return enrutador


def tras_completitud(estado: Mapping[str, Any]) -> str:
    return {"completo": "prioridad_sla", "faltan_datos": "preguntar"}.get(
        estado["estado_completitud"], "transferir"
    )


def tras_regla_modo(estado: Mapping[str, Any]) -> str:
    return "transferir" if estado["modo"] == Modo.TRANSFERIR.value else "redactar"


def tras_verificar_formato(estado: Mapping[str, Any]) -> str:
    if not estado["problemas_formato"]:
        return "avisar_aprobador"
    return "transferir" if estado["motivo"] == "formato_invalido" else "redactar"


def tras_esperar_aprobacion(estado: Mapping[str, Any]) -> str:
    if estado["decision"] != "aprobado":
        return "responder_sin_registro"
    # Manual y critico (o categoria sensible): se transfiere sin folio (D-05).
    critico = _es_manual(estado) and estado["modo"] == Modo.TRANSFERIR.value
    return "transferir" if critico else "registrar"


si_falla_enrutar = _si_falla_el_modelo("verificar_senal")
si_falla_validar = _si_falla_el_modelo("clasificar")
si_falla_clasificar = _si_falla_el_modelo("completitud")
si_falla_redactar = _si_falla_el_modelo("verificar_formato")
