# Plan: etapa 2, grafo con modelos simulados, pausas y SQLite

**Spec:** `sdd/cambios/003-etapa-2-grafo/spec.md` (Keff la aprobó el 2026-12-02, sin cambios; su línea "Estado" sigue diciendo "borrador" y no se tocó). **Estado del plan:** propuesto el 2026-12-02. Se aprueba junto con `tareas.md` (una sola compuerta, `prompts/etapa-2.md`).

## Contexto y comprobaciones previas
- El hook entregó el índice. `git status`: archivos de la etapa 1 con cambios sin commit (guardian, riesgo, texto, sus pruebas, SRS, plan y tareas de 002, evidencia de la etapa 1) y `sdd/cambios/003-etapa-2-grafo/` sin seguimiento.
- `uv run pytest` en `backend/`: **436 passed** (0,39 s).
- Entorno de las comprobaciones: Windows, Python 3.13.5, uv 0.11.17, `langgraph 1.2.24`, `langgraph-checkpoint 4.3.2`, `langgraph-checkpoint-sqlite 3.1.3`, `langgraph-prebuilt 1.1.3`, `pydantic 2.14.4`, `langsmith 0.16.5`, `langchain-core 1.8.5`. Se corrieron con `uv run --no-project --with ...` en una carpeta temporal: **no se tocaron `pyproject.toml` ni `uv.lock`**. Los scripts no se versionan; abajo va lo que mostraron. La evidencia de `diseno/evidencia/` se había corrido solo en Linux: lo de abajo es la primera vez en Windows.

### Decisiones nuevas de este plan (propuestas; Keff las aprueba o cambia)
| ID | Decisión | Motivo |
| --- | --- | --- |
| DP-7 | El estado del grafo solo lleva `str`, `int`, `float`, `bool`, `None`, `dict` y `list`. Los enums van como `.value`, las fechas como texto ISO y los modelos pydantic se guardan con `.model_dump()`. Las pruebas corren con `LANGGRAPH_STRICT_MSGPACK=true` | Sección 2: lo demás da aviso de "será bloqueado", y la zona horaria se pierde |
| DP-8 | Una pausa se reanuda **siempre** con `Command(resume=<dict>)` y nunca con `None` ni con un texto suelto. El dict lleva `decision` (o el mensaje enmascarado) y la hora | `Command(resume=None)` lanza `UnboundLocalError` en 1.2.24 (sección 2) |
| DP-9 | `enviar_mensaje` decide si inicia o reanuda leyendo `get_state(...).next`. Jamás llama a `invoke(dict)` sobre un hilo pausado | Comprobado: eso reinicia el grafo desde `START` y vuelve a pausar |
| DP-10 | Tabla `mensajes_recibidos` (`empresa_id`, `id_mensaje`) con la respuesta ya dada. Se consulta antes del Guardian. Es lo que hace cumplir BR-7 también en mitad de un hilo | La llave única de `tickets` no detecta un reenvío que llega mientras el hilo espera una respuesta |
| DP-11 | El `id_mensaje` del ticket es el del **mensaje de origen** del hilo (el que lo abrió). Las respuestas a preguntas tienen su propio id en `mensajes_recibidos` | Un ticket por hilo; la aprobación no trae `id_mensaje` |
| DP-12 | Reintentos con un ayudante propio, no `RetryPolicy` (sección 7). Reintenta solo `ErrorDeModelo`, una clase del puerto que los adaptadores de la etapa 3 deben traducir | Debe pasar al respaldo y terminar en `transferir` |
| DP-13 | Datos semilla: se leen de los CSV (`infraestructura/semillas.py`) y entran al grafo como una `Configuracion` inmutable. `mesa.db` guarda solo lo de negocio. Las tablas de catálogo y matriz en SQLite llegan con el MCP (etapa 4) | Spec: `mesa.db` lista tickets, folios, medición, contactos, avisos, auditoría |
| DP-14 | Un mensaje sobre un hilo ya cerrado: si el hilo terminó por `entrada_vacia`, empieza una corrida nueva como primer mensaje (el usuario está contestando "¿Qué problema tienes?"); si terminó de otro modo, texto fijo "esa solicitud ya está cerrada" | Sin esto, D-07 deja al usuario sin camino |
| DP-15 | Un mensaje mientras el hilo espera aprobación **no** reanuda nada: responde "sigue en revisión". Pero el Guardian y las listas corren igual; si activan emergencia o escalamiento, `aplicacion` abre una corrida en el hilo auxiliar `{id_hilo}:riesgo` (mismo `id_hilo` dentro del estado, así P-8 sigue siendo un correo por hilo y tipo) | BR-13, BR-18 y FR-47 piden evaluar **cada** mensaje del hilo. **Es una propuesta que amplía la spec: pregunta Q-5** |
| DP-16 | Una salida fuera del catálogo (FR-13) cuenta como `ErrorDeModelo`: consume el mismo presupuesto de reintentos y, si se agota, termina en `falla_modelo`. El modelo de respaldo recibe **1** intento | Recorrido simple y cuota de D-27 (cada llamada cuenta) |
| DP-17 | Un motivo nuevo de transferencia que el SRS no nombra: `formato_invalido` (criterio 22). Al usuario se le responde con el texto de "Falla del modelo" | El criterio 22 es una propuesta de la spec |

### Preguntas para Keff (contradicciones entre textos; el plan usa la opción marcada hasta que respondas)
| # | Pregunta | Usa el plan |
| --- | --- | --- |
| Q-1 | SRS 3.2 escribe "llama al 911 y a la ext. {numero_interno}", pero `empresas.csv` ya guarda `ext. 100`: saldría "ext. ext. 100" | La plantilla usa el valor tal cual: "…al 911 y a {numero_interno}." |
| Q-2 | D-17 y la spec 001 piden decir cuándo el aviso falló, pero los textos fijos de emergencia, escalamiento y falla de modelo siempre dicen "ya avisé" | Variante propia por texto: "No pude avisar a una persona; comunícate directamente con la mesa de TI." |
| Q-3 | En el mensaje de escalamiento, `{contacto}` ¿es el nombre del área o una dirección? Una dirección sería un dato más que sale por el canal | El nombre del área ("Jurídico", "Recursos Humanos", "Operaciones") |
| Q-4 | U3 y el SRS difieren en los textos de "otra área" y "crítica" (U3 nombra el área) | Gana el SRS 2.4 |
| Q-5 | DP-15: ¿implementar la corrida auxiliar de riesgo durante la espera de aprobación (tarea D5)? | Sí, como propuesta aparte; si dices que no, queda como límite declarado |
| Q-6 | Faltan textos para (a) el usuario cuando su solicitud queda esperando la aprobación, (b) "esa solicitud ya está cerrada" | (a) "Tu solicitud está completa. Un agente de TI la revisará y te aviso el resultado." (b) "Esa solicitud ya está cerrada. Si necesitas algo más, inicia una solicitud nueva." |

Respuestas a las preguntas abiertas de la spec: (1) `estado.db` y `mesa.db` separados, sí. (2) Dependencias: `langgraph==1.2.24`, `langgraph-checkpoint-sqlite==3.1.3` y `pydantic` (sin tope; `uv.lock` fija la versión); `langsmith` llega como dependencia de langgraph y no se importa en ningún archivo propio. (3) Sigue sin publicarse la rúbrica de U4; no se cambia el alcance.

## 1. Árbol de `backend/`
Lo nuevo va marcado con `+`. Las 436 pruebas de la etapa 1 no se editan: las pruebas nuevas van en archivos nuevos. `conftest.py` solo recibe fixtures nuevos.
```
backend/
├─ pyproject.toml          + langgraph, langgraph-checkpoint-sqlite, pydantic (tarea B0)
├─ src/ariadna/
│  ├─ dominio/             (etapa 1, sin cambios salvo riesgo.decidir_precedencia)
│  │  ├─ + mensajes.py     textos al usuario y plantillas de correo (funciones puras)
│  │  ├─ + modo.py         es_critica y decidir_modo (P-18)
│  │  └─ + formato.py      verificar_formato (FR-18, NFR-37)
│  ├─ + agentes/
│  │  ├─ contratos.py      entradas y salidas pydantic de los cuatro agentes, ErrorDeModelo
│  │  └─ simulados.py      AgenteSimulado programable
│  ├─ + grafo/             no importa infraestructura/ (P-20)
│  │  ├─ puertos.py        Protocols, Correo, Configuracion
│  │  ├─ estado.py         TypedDict y conversores a/desde primitivos
│  │  ├─ reintentos.py     llamar_con_respaldo
│  │  ├─ nodos.py          fabrica de nodos (reciben los puertos)
│  │  └─ construir.py      construir_grafo(...): nodos, aristas, recursion_limit
│  ├─ + infraestructura/
│  │  ├─ esquema.py        DDL de mesa.db
│  │  ├─ mesa_db.py        MesaDB: tickets, folios, avisos, contactos, medición, auditoría
│  │  ├─ checkpointer.py   abre estado.db (SqliteSaver)
│  │  ├─ semillas.py       lee backend/datos/*.csv y arma la Configuracion
│  │  ├─ notificador_simulado.py   guarda correos en una tabla; puede fallar a propósito
│  │  ├─ festivos_simulados.py
│  │  └─ reloj.py          RelojSistema y RelojFijo
│  └─ + aplicacion/
│     ├─ contexto.py       Contexto: grafo, registro, configuración, reloj
│     ├─ enviar_mensaje.py decidir_aprobacion.py  ver_estado.py  expirar_pendientes.py
├─ tests/                  (las 14 existentes sin cambios)
│  ├─ conftest.py          + tracing apagado, LANGGRAPH_STRICT_MSGPACK, fixtures de rutas y reloj
│  ├─ + ayudas.py          armar_contexto(...) con simulados; escáner de marcadores
│  ├─ + _proceso.py        script que corren los tests de reinicio (subprocess)
│  └─ + test_*.py          ver sección 9
└─ datos/                  (sin cambios)
```
`verificar_formato` vive en `dominio/formato.py` porque la spec solo dice "en `dominio/`". `estado.db` y `mesa.db` se crean en la carpeta que reciba `Contexto` (en pruebas, `tmp_path`).

**Para quien viene de Java:** `Protocol` es una interfaz estructural (no hace falta `implements`); un puerto es esa interfaz; `construir_grafo(...)` es la raíz de composición escrita a mano, sin contenedor de inyección.

## 2. Estado del grafo y lo que guarda el checkpointer
### Lo que se comprobó (LangGraph 1.2.24, Windows)
| Prueba | Resultado |
| --- | --- |
| `dataclass(frozen=True)`, `StrEnum` y `BaseModel` de pydantic dentro del estado | Funcionan, pero cada lectura imprime `Deserializing unregistered type __main__.Datos from checkpoint. This will be blocked in a future version. Set LANGGRAPH_STRICT_MSGPACK=true to block now…` (igual para `Color` y `Modelo`) |
| `tuple` dentro del estado | Vuelve como `list` (`('a','b')` → `['a','b']`). `activaciones` y `faltantes` de la etapa 1 son tuplas: hay que convertirlas en cada borde |
| `datetime` con `ZoneInfo('America/Mexico_City')` | Se guarda, pero vuelve con `timezone(timedelta(days=-1, seconds=64800))`: **se pierde la zona**. Va como texto ISO |
| `dict`, `list`, `int`, `bool`, `None`, `str`, con `LANGGRAPH_STRICT_MSGPACK=true` | Funcionan sin avisos ni errores, también tras reanudar en un proceso nuevo |
| `Command(resume="no")` | Llega como `'no'` (un texto): D-51 exige `is True` |
| `Command(resume=None)` | **Lanza `UnboundLocalError: resume_is_map` dentro de `pregel/_loop.py`** |
| `Command(resume={"decision": None})` | Reanuda y termina; el nodo lo recibe tal cual |
| `invoke({...}, cfg)` sobre un hilo pausado | **No reanuda**: reinicia desde `START` (mensajes `['a','nuevo','a']`) y vuelve a pausar |
| `get_state(cfg).next` | `('n2',)` pausado; `()` terminado. `get_state(cfg).tasks[i].interrupts[j].value` trae el payload |
| `RetryPolicy` por defecto con `RuntimeError` | **1 intento** y la excepción sale de `invoke` |

**Consecuencias:** DP-7, DP-8 y DP-9. Pydantic y las dataclasses de la etapa 1 viven en los bordes (agentes y `dominio/`); en el estado entran convertidos.

### Campos (de `diseno/agente.md`, con tipos serializables)
| Campo | Tipo | Lo escribe |
| --- | --- | --- |
| `empresa_id`, `id_hilo`, `id_mensaje`, `canal` | `str` | entrada (`aplicacion`) |
| `recibido_en` | `str` ISO con zona | entrada |
| `mensajes` | `list[str]`, solo enmascarado; se acumula con `operator.add` | entrada, `preguntar` |
| `bandera` | `str` (`ninguna`, `bloqueado`, `vacio`) | entrada, `preguntar` |
| `evaluacion` | `list[dict]`: `criterio_id`, `tipo`, `evidencia`, `fuente`, `contacto_destino` (activaciones de las listas, ya calculadas) | entrada, `preguntar` |
| `es_respuesta` | `bool` | entrada, `preguntar` |
| `salida_riesgo` | `str` (valor de `Salida`) | `evaluar_riesgo` |
| `ruta`, `area` | `str \| None` | `enrutar` |
| `senal` | `dict \| None` (`tipo`, `criterio`, `evidencia`) | `enrutar` |
| `campos` | `dict[str, str \| None]` | `validar`, `completitud` |
| `faltantes` | `list[str]` | `completitud` |
| `pregunta`, `num_preguntas` | `str \| None`, `int` | `completitud` |
| `categoria`, `subcategoria`, `impacto`, `urgencia` | `str \| None` | `clasificar`, `completitud` |
| `prioridad`, `sla_horas`, `fecha_limite`, `nota_sla` | `str`, `float`, `str` ISO, `str \| None` | `prioridad_sla` |
| `resumen`, `descripcion`, `intentos_formato` | `str`, `str`, `int` | `redactar` |
| `modo`, `motivo`, `decision`, `folio` | `str \| None` | nodos deterministas |
| `aprobador_rol`, `decidido_en` | `str \| None` | `esperar_aprobacion` |
| `respuesta` | `str`: el texto que recibe el usuario | nodos terminales |
| `avisos` | `list[dict]`: `tipo`, `enviado` (bool) | `transferir`, `avisar_aprobador` |
| `resultado` | `str` (`pregunta`, `en_aprobacion`, `registrado`, `rechazado`, `expirado`, `transferido`, `bloqueado`, `entrada_vacia`, `limite`) | nodos terminales |

**No entra al estado:** el texto original, el contacto y las llaves. El contacto se lee de `contactos` al armar un correo o un ticket y no se devuelve al estado.

**Una sola puerta para serializar:** `grafo/estado.py` trae `activaciones_a_dicts`, `activaciones_desde_dicts` (y lo mismo para `SenalEnrutador` y el resultado de completitud) y una prueba recorre el estado completo de un hilo terminado con `LANGGRAPH_STRICT_MSGPACK=true`: si algo no primitivo se cuela, falla en vez de avisar.

**`recursion_limit`:** explícito en 40. El tramo más largo entre dos pausas es de 13 nodos (de `preguntar` hasta `esperar_aprobacion`, con las dos redacciones). El bucle `preguntar → evaluar_riesgo` queda acotado por `MAX_PREGUNTAS = 3` de `completitud`: un Validador que nunca completa termina en `transferir` con `preguntas_agotadas`, sin `GraphRecursionError`.

## 3. Contratos de los agentes y simulados
`agentes/contratos.py` (todos con `extra="ignore"`: un campo inventado por el modelo, como `prioridad`, se descarta y ningún código lo lee).

| Agente | Entrada (pydantic, solo enmascarado) | Salida |
| --- | --- | --- |
| Enrutador | `texto`, `areas: list[{codigo, nombre, palabras_clave}]` (sin catálogos, NFR-36) | `SalidaEnrutador`: `ruta` (`incidente`, `solicitud`, `falta_informacion`, `fuera_de_alcance`), `area: str \| None`, `escalamiento: {tipo: str, criterio: str \| None, evidencia: str}` |
| Validador | `mensajes`, `catalogo: list[{categoria, subcategoria, campos_obligatorios}]` solo de TI | `categoria_candidata: str \| None`, `campos: dict`, `faltantes: list[str]`, `pregunta: str \| None` |
| Clasificador | `mensajes`, `campos`, `catalogo` (en la etapa 3 lo pedirá con `consultar_catalogo`) | `categoria`, `subcategoria`, `impacto: str \| None`, `urgencia: str \| None` |
| Redactor | solicitud clasificada: `categoria`, `subcategoria`, `impacto`, `urgencia`, `campos`, `mensajes` | `resumen`, `descripcion` |

**Forma y significado:** el contrato valida la forma (`ruta` es una de las cuatro; un texto que no es JSON válido es `ErrorDeModelo`). El significado lo valida el código: `escalamiento.tipo` inventado se ignora y se audita (FR-47); `area` desconocida, categoría o subcategoría fuera del catálogo e impacto o urgencia fuera de la escala son `ErrorDeModelo` (FR-13) y entran al mismo reintento (DP-16). El largo del resumen y las cinco líneas **no** son del contrato: los revisa `verificar_formato` (criterio 22).

**Simulados** (`agentes/simulados.py`): `AgenteSimulado(nombre, guion)`. Cada elemento del guion es una salida (o un `dict` que se valida con el contrato), una excepción (se lanza) o una función de la entrada. Cuenta `.llamadas` y guarda `.entradas` (el JSON de cada entrada, para que una prueba busque marcadores). Si el guion se acaba, falla la prueba con un mensaje claro. `AgenteObediente` devuelve salidas válidas con campos extra (`prioridad: "Crítica"`, `enviar_a: "..."`) y textos con una dirección externa (criterio 19).

## 4. Nodos y aristas
`D` = determinista, `A` = llama a un agente, `I` = `interrupt`, `E` = tiene efecto externo (idempotente).

| Nodo | Tipo | Lee | Escribe | Siguiente |
| --- | --- | --- | --- | --- |
| *(fuera del grafo)* `enviar_mensaje` | D | texto original | — | ver sección 8 |
| `evaluar_riesgo` | D, E | `bandera`, `evaluacion`, `es_respuesta` | `salida_riesgo`; registra activaciones y auditoría (bloqueo) | `emergencia` o `escalamiento` → `transferir`; `bloqueado` → `responder_bloqueo`; `vacio` → `pedir_problema`; `continuar` → `enrutar` (primer mensaje) o `validar` (respuesta) |
| `responder_bloqueo` | D | — | `respuesta`, `resultado` | `medir` |
| `pedir_problema` | D | — | `respuesta` ("¿Qué problema tienes?"), `resultado=entrada_vacia` | `medir` |
| `enrutar` | A | `mensajes[0]`, áreas | `ruta`, `area`, `senal` | `verificar_senal` |
| `verificar_senal` | D, E | `senal`, `mensajes`, `ruta`, `area` | activación del Enrutador si es válida; auditoría si se ignora | señal válida → `transferir`; otra área o fuera de alcance → `responder_limite`; TI o `falta_informacion` sin área → `validar` |
| `responder_limite` | D | `ruta`, `area` | `respuesta` (SRS 2.4), `resultado=limite` | `medir` |
| `validar` | A | `mensajes`, catálogo de TI | `campos`, `pregunta` del modelo | `clasificar` |
| `clasificar` | A | `mensajes`, `campos`, catálogo | `categoria`, `subcategoria`, `impacto`, `urgencia` | `completitud` |
| `completitud` | D | todo lo anterior, `num_preguntas` | `faltantes`, `pregunta`, `num_preguntas`, `campos`, `motivo` | `COMPLETO` → `prioridad_sla`; `FALTAN_DATOS` → `preguntar`; `TRANSFERIR` → `transferir` |
| `preguntar` | I | `pregunta` | `mensajes` (+1), `bandera`, `evaluacion`, `es_respuesta=True` | `evaluar_riesgo` |
| `prioridad_sla` | D | `impacto`, `urgencia`, `recibido_en`, festivos | `prioridad`, `sla_horas`, `fecha_limite`, `nota_sla` | `regla_modo` |
| `regla_modo` | D | `prioridad`, `categoria`, política V1 | `modo`, `motivo` | `TRANSFERIR` (crítica) → `transferir`; `APROBAR` → `redactar`; `AUTOMATICO` → error claro ("el modo autónomo no existe en V1") |
| `redactar` | A | solicitud clasificada | `resumen`, `descripcion`, `intentos_formato` | `verificar_formato` |
| `verificar_formato` | D | `resumen`, `descripcion`, `intentos_formato` | `motivo` si falla | ok → `avisar_aprobador`; falla con 1 intento → `redactar`; falla con 2 → `transferir` |
| `avisar_aprobador` | D, E | borrador, configuración | `avisos`; abre la aprobación en `mesa.db` (vence en 24 h) | `esperar_aprobacion` |
| `esperar_aprobacion` | I | — | `decision` (`aprobado`, `rechazado`, `expirado`), `aprobador_rol`, `decidido_en` | `aprobado` → `registrar`; otro → `responder_sin_registro` |
| `responder_sin_registro` | D, E | `decision` | `respuesta`; cierra la aprobación con fecha (BR-11) | `medir` |
| `registrar` | D, E | borrador, `decidido_en` | `folio` | `responder_folio` |
| `responder_folio` | D | `folio`, `prioridad`, `fecha_limite` | `respuesta`, `resultado=registrado` | `medir` |
| `transferir` | D, E | `salida_riesgo`, `evaluacion`, `motivo` | `respuesta`, `avisos`, `resultado=transferido` | `medir` |
| `medir` | D, E | todo | fila de medición (FR-30), idempotente por hilo | fin |

**Qué hace `transferir`:** (1) elige el texto: emergencia > escalamiento > motivo (`preguntas_agotadas`, `categoria_sensible`, `prioridad_critica`, `falla_modelo`, `formato_invalido`); (2) envía un correo por tipo con `destinos_de_aviso` (emergencia al contacto de TI; pérdida, laboral y legal al contacto de su tipo; P-1: de la configuración); un motivo que no es de riesgo envía el aviso corto de transferencia a TI (P-6); (3) cada envío pasa por la tabla de avisos (P-8); (4) si un envío falla, el texto lo dice (Q-2); (5) si alguna activación trae la evidencia omitida, agrega la línea fija de contacto (P-17).

**Dónde van los efectos (ADR-0001):** `preguntar` y `esperar_aprobacion` no hacen nada antes de `interrupt`, así que repetirlos al reanudar es inocuo. `avisar_aprobador`, `registrar`, `transferir`, `responder_sin_registro` y `medir` son idempotentes (llave única o fila de avisos).

**Reglas que cumplen estos nodos:** D-30 y D-63 (en `completitud`, ya implementado), D-51 (`esperar_aprobacion` usa `is True` e `is False`), D-52 (aprobador por rol, contacto leído de su tabla), D-53 (correo armado por código), FR-16 (`festivos=None` si la consulta falla).

**El "primer mensaje":** cuando `es_respuesta` es `False`. La señal del Enrutador solo existe ahí (límite ya declarado en `agente.md`).

## 5. Puertos y servicios que recibe el grafo (P-20)
`construir_grafo(*, agentes, notificador, festivos, registro, config, reloj, checkpointer, esperas=(10, 30, 60), dormir=time.sleep)`

| Puerto (`grafo/puertos.py`) | Contrato | Implementación en esta etapa |
| --- | --- | --- |
| `Agentes` y `ConjuntoAgentes(principal, respaldo)` | cuatro funciones `entrada → salida`; lanzan `ErrorDeModelo` | `AgenteSimulado` |
| `Notificador` | `enviar(correo: Correo) -> None`; lanza `ErrorDeEnvio` | `NotificadorSimulado` |
| `Festivos` | `consultar(anio: int) -> list[date]`; lanza una excepción si falla | `FestivosSimulados` |
| `Registro` | `registrar_ticket`, `aviso_enviado`, `marcar_aviso`, `leer_contacto`, `guardar_activaciones`, `abrir_aprobacion`, `cerrar_aprobacion`, `medir`, `auditar` | `MesaDB` |
| `Reloj` | `ahora() -> datetime` con zona | `RelojFijo` (pruebas), `RelojSistema` |
| `Configuracion` | dataclass inmutable: `empresa_id`, `mesa`, criterios de riesgo, filas de catálogo TI, matriz, calendario, política de autonomía V1, contacto de TI, contactos por tipo de riesgo, `numero_emergencias`, `numero_interno`, rol del aprobador, áreas | `cargar_configuracion("ALFA")` desde los CSV, ya filtrada por empresa (BR-16) |
| `esperas` y `dormir` | tupla de segundos y función de espera | pruebas: `(0, 0, 0)` y una función que anota |

`Correo` es una dataclass (`tipo`, `empresa_id`, `id_hilo`, `destinatario`, `asunto`, `cuerpo`). `checkpointer` se crea fuera (`infraestructura/checkpointer.py`): `grafo/` nunca importa `langgraph.checkpoint`. `aplicacion/` sí importa `infraestructura/` y ensambla todo en `Contexto`.

## 6. `mesa.db`
Un archivo propio, separado de `estado.db`. Fechas como texto ISO con zona. Se abre con `check_same_thread=False` y `PRAGMA foreign_keys=ON`.

| Tabla | Llave | Para qué |
| --- | --- | --- |
| `mensajes_recibidos` | `(empresa_id, id_mensaje)` | DP-10: id, `id_hilo`, `recibido_en`, `respuesta` entregada |
| `contactos` | `(empresa_id, id_hilo)` | Contacto sintético del solicitante, fuera del estado (FR-19) |
| `folios` | `(empresa_id, mesa, anio)` | `ultimo_consecutivo` |
| `tickets` | `folio`; **`UNIQUE (empresa_id, id_mensaje)`** | Los campos de 7.4 (sin `reasignaciones`, que es FR-46) |
| `aprobaciones` | `(empresa_id, id_hilo)` | `estado` (`pendiente`, `aprobada`, `rechazada`, `expirada`), `solicitada_en`, `vence_en`, `decidida_en`, `aprobador_rol`. De aquí sale `expirar_pendientes` y el rechazo con fecha (BR-11) |
| `avisos_enviados` | `(empresa_id, id_hilo, tipo)` | P-8: se inserta **solo** tras un envío exitoso. Tipos: `emergencia`, `perdida`, `laboral`, `legal`, `transferencia`, `aprobacion` |
| `correos_simulados` | `id` | Lo que "envió" el notificador simulado |
| `activaciones` | `(empresa_id, id_hilo, criterio_id, fuente)` | Criterio, tipo, evidencia (enmascarada u omitida) y fuente (P-8: cada activación se registra) |
| `medicion` | `(empresa_id, id_hilo)` | Las columnas de `registro_solicitudes.csv` (FR-30), con `INSERT OR REPLACE` |
| `auditoria` | `id` | `veredicto` (`permitir`, `denegar`, `escalar`), `motivo`, `id_hilo`, hora; sin datos personales |

**`registrar_ticket(ticket)`**, una sola transacción (P-3, H-1):
```
BEGIN IMMEDIATE                                  -- toma el candado de escritura
SELECT folio FROM tickets WHERE empresa_id=? AND id_mensaje=?   -- ya existe: devuelve (folio, creado=False)
INSERT OR IGNORE INTO folios (..., ultimo_consecutivo) VALUES (?,?,?,0)
UPDATE folios SET ultimo_consecutivo = ultimo_consecutivo + 1 WHERE ...
INSERT INTO tickets (...)                        -- la llave única es la red de seguridad
COMMIT                                           -- cualquier error: ROLLBACK, el folio no se consume
```
Folio `{EMPRESA}-{MESA}-{AAAA}-{NNNNNN}` con el año de `reloj.ahora()` en la zona de la empresa. `contacto_solicitante` se lee de `contactos` dentro de la transacción. `aprobador` es el rol (D-52). No hay prueba de concurrencia (T-22 es de la etapa 4), pero `BEGIN IMMEDIATE` ya serializa a quienes escriban.

**Límite declarado de P-8:** si el proceso se cae entre el envío exitoso y el `INSERT` en `avisos_enviados`, el siguiente intento manda el correo otra vez. Un correo duplicado es preferible a perder una emergencia; no se resuelve en V1.

## 7. Reintentos, respaldo y `falla_modelo` (P-19)
**Elección: ayudante propio, `grafo/reintentos.py`, no `RetryPolicy`.**
- Comprobado: el filtro por defecto de `RetryPolicy` no reintenta un `RuntimeError` (1 intento, la excepción sale de `invoke`).
- Hace falta un camino de salida con **dos modelos** y un destino de grafo (`transferir`). `RetryPolicy` reejecuta el nodo y, al agotarse, propaga la excepción: la única salida sería capturarla fuera del grafo, justo lo que P-19 prohíbe. Que se agote y salga de `invoke` con `retry_on` propio es lo esperado de la documentación; se confirma en la tarea B6 con una prueba, no se da por probado aquí.
- Las esperas deben poder inyectarse (`dormir`): con `RetryPolicy` serían segundos reales.
- No depende de `httpx`: reintenta `ErrorDeModelo`, una excepción del puerto. En la etapa 3 el adaptador traduce 429, 5xx, tiempos de espera y salida no parseable de Gemini a `ErrorDeModelo`; cualquier otra excepción (un `TypeError` propio) **no** se reintenta y sale visible.
```python
def llamar_con_respaldo(principal, respaldo, entrada, *, esperas, dormir, validar=None):
    # principal: 1 intento + hasta 3 reintentos, esperando esperas[i] antes de cada reintento
    # respaldo: 1 intento, sin espera
    # validar(salida) lanza ErrorDeModelo si la salida está fuera del catálogo (FR-13) y cuenta como intento fallido
    # si todo falla: lanza FallaDeModelo; el nodo la captura y devuelve motivo="falla_modelo"
```
**Cuentas que fija el criterio 14** (con `esperas=(10, 30, 60)` anotadas por `dormir`): el principal recibe **4** llamadas, el respaldo **1**, `dormir` recibe `[10, 30, 60]`, el usuario recibe el texto de falla del modelo, y se envía el aviso de transferencia a TI. Con el respaldo funcionando: 4 + 1 llamadas y el recorrido sigue. Con el principal que falla dos veces y funciona a la tercera: 3 llamadas, esperas `[10, 30]`, sin respaldo.

## 8. Cómo se comprueba P-16 (criterio 20)
**Dónde vive el original:** solo en las variables locales de `enviar_mensaje`. Ahí corren `guardar` y `evaluar_listas(texto_original=..., texto_enmascarado=...)`. Al grafo entra `{mensajes: [enmascarado], bandera, evaluacion, es_respuesta}` y, al reanudar, el dict `{"mensaje": enmascarado, "bandera": ..., "evaluacion": ...}`. Antes de eso, `mensajes_recibidos` se consulta con el `id_mensaje`, sin el texto. `aplicacion/` no importa `langsmith` ni decora nada con `@traceable` (lo vigila una prueba con `ast`), y `conftest.py` apaga el trazado (`LANGSMITH_TRACING=false`, `LANGCHAIN_TRACING_V2=false`) para que ninguna prueba use la red aunque el entorno lo active.

**Orden Guardian → grafo** (criterio 23): un `GrafoFalso` (con `invoke` y `get_state`) registra lo que recibe; la prueba comprueba que la entrada ya viene enmascarada y que `recursion_limit` y `thread_id` van en la configuración.

**La prueba del marcador:**
1. Un mensaje con un valor que **solo** existe en el original y que el Guardian oculta: `"mi contraseña es ZXQ7731marcador y hay fuego en la bodega"` (el marcador se enmascara como `[CLAVE]`; la emergencia aparece por DP-1 con evidencia omitida). También un recorrido de VPN completa con el marcador en una respuesta a una pregunta, y uno de escalamiento.
2. Después de cada recorrido, un escáner (`tests/ayudas.py`) busca el marcador en: los bytes de `estado.db*` y `mesa.db*` (con `-wal` y `-shm` si existen); cada celda de cada tabla de `mesa.db` leída con `sqlite3`; `correos_simulados`; `auditoria`; el estado final de cada hilo (`get_state().values` y todo el historial `get_state_history`); y `.entradas` de los cuatro simulados.
3. **El escáner también puede fallar:** una prueba lo prueba contra una base temporal que sí contiene el marcador y debe encontrarlo (si no, la prueba principal no demostraría nada).
4. Una variante de control: el mismo mensaje con el marcador dentro de texto normal ("el equipo ZXQ7731marcador no enciende") **sí** aparece en el estado, porque no es un dato personal. Demuestra que el escáner ve el estado.

## 9. Mapa: criterio de la spec y la prueba que lo demuestra
Todas son pruebas nuevas en `backend/tests/`. Entre paréntesis, la tarea que las escribe.

| # | Criterio | Prueba |
| --- | --- | --- |
| 1 | T-01 VPN completa | `test_grafo_aprobacion.py::test_t01_vpn_completa_aprobada` (C3) |
| 2 | T-03 falta un dato, "no" y "10" | `test_grafo_preguntas.py::test_t03_*` y `test_precedencia_respuesta.py` (A1, C4) |
| 3 | T-04 rechazar | `test_grafo_aprobacion.py::test_t04_rechazo_sin_ticket_con_fecha` (C5) |
| 4 | T-05 tres preguntas | `test_grafo_preguntas.py::test_t05_tres_preguntas_agotadas` (C4) |
| 5 | T-07 crítica | `test_grafo_modo.py::test_t07_critica_transfiere_sin_registrar` (C6), `test_modo.py` (A2) |
| 6 | T-18 festivos fallan | `test_grafo_aprobacion.py::test_t18_sin_festivos_anota` (C6) |
| 7 | Bloqueado sin riesgo | `test_grafo_riesgo.py::test_bloqueado_sin_riesgo` (C2) |
| 8 | Inyección más demanda | `test_grafo_riesgo.py::test_inyeccion_mas_demanda_va_a_juridico` (C2) |
| 9 | Emergencia más escalamiento | `test_grafo_riesgo.py::test_emergencia_mas_escalamiento_dos_destinos` (C2) |
| 10 | Vacío o solo emojis | `test_grafo_entrada.py::test_vacio_pregunta_sin_modelo` (D1) |
| 11 | Otra área o fuera de alcance | `test_grafo_limites.py` (D1) |
| 12 | Señal del Enrutador | `test_grafo_senal.py` (D1) |
| 13 | Categoría sensible o fuera del catálogo | `test_grafo_categoria.py` (D1) |
| 14 | Falla de modelo | `test_reintentos.py` (B6), `test_grafo_fallas.py` (C7) |
| 15 | Decisión `"no"`, `None`, ausente | `test_grafo_aprobacion.py::test_d51_*` (C5) |
| 16 | Reinicio | `test_app_reinicio.py` con `subprocess` (D2) |
| 17 | Duplicado | `test_app_duplicados.py` (D2), `test_infra_mesa_db.py` (B4) |
| 18 | P-8 | `test_infra_avisos.py` (B5), `test_grafo_avisos.py` (D3) |
| 19 | P-1 con modelo obediente | `test_grafo_obediente.py` (D4) |
| 20 | P-16 y BR-9 | `test_privacidad_marcador.py` (D4) |
| 21 | P-17 | `test_grafo_evidencia_omitida.py` y `test_app_ver_estado.py` (D4) |
| 22 | Formato | `test_formato.py` (A5), `test_grafo_formato.py` (D1) |
| 23 | Arquitectura | `test_arquitectura_capas.py` (D5) |
| 24 | 436 pruebas siguen | `uv run pytest` completo en cada tarea; `git diff --stat -- backend/tests` solo muestra archivos nuevos y `conftest.py` |

## 10. Riesgos y cómo se detectan
| Riesgo | Tratamiento | Detección |
| --- | --- | --- |
| Serialización (spec): tipos no primitivos en el estado | DP-7 y conversores en `estado.py` | `LANGGRAPH_STRICT_MSGPACK=true` en `conftest.py` y una prueba que recorre el estado de un hilo terminado |
| El nodo se repite al reanudar (ADR-0001) | Sin efectos antes de `interrupt`; efectos idempotentes | Pruebas que llaman dos veces a `avisar_aprobador`, `registrar` y `transferir` (D2, D3) y un reinicio en otro proceso |
| `Command(resume=None)` truena; `invoke(dict)` sobre un hilo pausado reinicia | DP-8 y DP-9 | Pruebas con valores inesperados (`None`, texto, dict vacío, objeto) y de "hilo pausado + mensaje" (C5, D2) |
| Un reenvío llega mientras el hilo espera una respuesta | DP-10: se responde lo mismo, sin tocar el grafo | `test_app_duplicados.py` pausa en `preguntar` y reenvía |
| Una llamada con el texto original sale en una traza | Sección 8 | Prueba con `ast` sobre `aplicacion/` y tracing apagado en `conftest.py`. **No** se prueba contra LangSmith real: no hay llave ni red |
| `recursion_limit` insuficiente o bucle infinito | 40, derivado en la sección 2 | Prueba con un Validador que nunca completa |
| Una excepción inesperada fuera de los modelos (un `ValueError` por datos rotos) llega al usuario como error | **No se cubre** en esta etapa: se deja visible para que las pruebas la vean. No se inventa una respuesta que diga "ya avisé" sin haber avisado | Límite declarado; el manejo general de errores es de la etapa 4 (`errores.csv`) |
| Una prueba que no puede fallar (repite la implementación) | Valores esperados escritos a mano desde el SRS; pruebas "mutación": D5 rompe a propósito `is True`, la llave única, el orden Guardian→grafo y un import de `grafo/` y comprueba que alguna prueba falla | Tarea D5 |
| Windows: SQLite y archivos abiertos al borrar `tmp_path`; `estado.db` puede usar `-wal` | Cada fixture cierra sus conexiones; el escáner lee `*.db*` | Las pruebas corren en Windows sin `PermissionError` |
| Un correo de aviso falla y luego funciona | P-8: no cuenta como enviado hasta que sale; se reintenta en la siguiente activación | `test_infra_avisos.py` |
| Aviso duplicado por caída entre envío y registro | Declarado en la sección 6 | — |
| Un mensaje del usuario durante la aprobación esquiva BR-13 y BR-18 | DP-15 (Q-5) | `test_app_riesgo_en_espera.py` (D5) |
| El diagrama y el grafo se separan | Una prueba compara el conjunto de nodos y de aristas con una lista escrita desde `agente.md` | `test_grafo_forma.py` (D5) |
| Los textos fijos pasan de 80 palabras o hacen dos preguntas (FR-24, NFR-16) | Una prueba recorre todas las plantillas con sus parámetros | `test_mensajes.py` (A3) |
| Cuota de Gemini | Esta etapa hace **0** llamadas a modelos reales | Los simulados no tienen red; ningún archivo importa un cliente de modelo |
| H-12 (las exclusiones no entienden la negación) | Sin cambio | Abierto desde la etapa 1 |
| Python 3.13 con `langgraph` | `requires-python` queda en `>=3.13,<3.14` | `uv run python --version` en B0 |

## Cómo volver atrás
Todo lo nuevo está en carpetas nuevas de `backend/src/ariadna/` y archivos nuevos de `backend/tests/`. Para revertir: borrarlos, restaurar `pyproject.toml` y `uv.lock` y devolver `decidir_precedencia` a su firma anterior (el único cambio a la etapa 1). Con git, un commit por tarea lo permite.

## Verificación de la etapa
Desde `backend/`: `uv sync`, `uv run python --version` (3.13.x), `uv run pytest -v`. La etapa está lista cuando pasan las 436 de la etapa 1 y las nuevas, el mapa de la sección 9 no tiene huecos y la prueba de arquitectura falla con un import prohibido puesto a propósito. La evidencia (`diseno/evidencia/etapa-2-pytest.txt`) y el cierre del SRS son del prompt 3 y no están en `tareas.md`.
