# Diseño del agente — grafo, estado y memoria

**Estado:** propuesta, conciliada con la bitácora de U3. Falta aprobar cada etapa antes de programarla.

## Grafo
```mermaid
flowchart TD
  IN[Entrada y Guardian<br/>fuera del grafo] --> R{evaluar_riesgo<br/>siempre}
  R -->|emergencia o escalamiento| T[transferir]
  R -->|bloqueado sin riesgo| BL[responder_bloqueo]
  R -->|vacío| VA[pedir_problema]
  R -->|primer mensaje| E[enrutar LLM]
  R -->|respuesta a una pregunta| V[validar LLM]
  E --> S{verificar_senal}
  S -->|señal válida| T
  S -->|otra área o fuera| L[responder_limite]
  S -->|TI, o falta información sin área| V
  V --> C[clasificar LLM]
  C --> K{completitud}
  K -->|categoría inválida o sensible| T
  K -->|falta y quedan preguntas| P[[preguntar: interrupt]]
  P -->|respuesta ya enmascarada| R
  K -->|falta y se agotó el tope| T
  K -->|completo| SLA[prioridad_sla]
  SLA --> M{regla_modo}
  M -->|crítica| T
  M -->|aprobar| D[redactar LLM]
  D --> F{verificar_formato}
  F -->|falla, 1 vez| D
  F -->|falla otra vez| T
  F -->|ok| A1[avisar_aprobador]
  A1 --> A2[[esperar_aprobacion: interrupt]]
  A2 -->|aprobado| G[registrar]
  A2 -->|rechazado o expirado| N[responder_sin_registro]
  G --> OK[responder_folio]
  BL --> MED[medir]
  VA --> MED
  T --> MED
  L --> MED
  N --> MED
  OK --> MED
```

**Precedencia (D-14 y P-5):** emergencia > escalamiento > bloqueado > vacío. `evaluar_riesgo` corre siempre, también sobre mensajes bloqueados: lee el texto enmascarado, pero ningún agente lo recibe. Sobre un mensaje bloqueado, el escalamiento solo lo detectan las listas.

Que un segundo fallo de formato termine en `transferir` es una propuesta: el SRS no lo define.

Cada respuesta a una pregunta vuelve a pasar por el Guardian y por `evaluar_riesgo` (política de escalamiento, regla 1). El área se fija en el primer mensaje y no cambia. **Límite:** la señal de escalamiento del Enrutador solo se obtiene en el primer mensaje; en las respuestas actúan las listas. Por contrastar con el flujo de U3.

**Equivalencia con D-02:** el `interrupt` con checkpointer no deja un proceso esperando: el estado queda en SQLite y la respuesta se procesa en otra ejecución. La prueba de que una pausa sobrevive a un proceso nuevo está en `evidencia/`.

## Reglas por paso que vienen de U3
| Paso | Regla | Origen |
| --- | --- | --- |
| Entrada | Menos de 3 letras o solo emojis: sin modelo, se pregunta "¿Qué problema tienes?" | D-07 |
| enrutar | `falta_informacion` sin área se atiende como TI | D-29 |
| completitud | La pregunta del Validador se acepta solo con un `?`, 80 palabras o menos y sobre el primer campo faltante; si no, plantilla | D-30 |
| completitud | Alto × Alta: no se pregunta `desde_cuando`, queda "No indicado" | D-63 |
| transferir (emergencia) | La respuesta al usuario no depende del correo; si el aviso falla, se dice | D-17 |
| transferir (correo a TI) | Aviso corto; el detalle y el contacto se ven con `ver <hilo>` | P-6 (D-78) |
| transferir (emergencia) | El correo lleva contacto y mensaje enmascarado | P-7 |
| transferir (escalamiento) | El correo lleva criterio, evidencia y fuente, sin contacto | P-7 |
| transferir (avisos) | Un correo por hilo y tipo; la respuesta al usuario sale siempre | P-8 |
| avisar_aprobador | El correo lo arma el código, sin modelo | D-53 |
| esperar_aprobacion | Solo aprueba un `True` explícito **dentro del plazo**; solo rechaza un `False`; lo demás expira. Toda decisión que llega con `ahora >= vence_en` se ignora y expira, sea cual sea su valor, y un estado sin `vence_en` nunca aprueba. **Implementado y probado:** `test_app_aprobacion_tardia.py` | D-51, spec 004 M4, N-2, N-4 |
| registrar | El contacto entra aquí; el aprobador se guarda por rol, sin dirección | D-52 |

En Python, D-51 se escribe con `is True` e `is False`, no con `if decision:`, porque un texto como `"no"` cuenta como verdadero:
```python
if decision is True:
    resultado = "aprobado"
elif decision is False:
    resultado = "rechazado"
else:
    resultado = "expirado"
```

**Texto original (P-9):** la entrada pasa a `evaluar_listas` el texto original y el enmascarado. El original vive solo en memoria: no entra al estado, y esa llamada se hace **fuera de cualquier ejecución trazada** (LangSmith). Después se descarta. Aplica también a cada respuesta del usuario, así que la evaluación sobre el original ocurre en la entrada y el grafo recibe el resultado. Pendiente de resolver en la etapa 2.

## Estado
| Campo | Quién lo escribe |
| --- | --- |
| `empresa_id`, `id_hilo`, `id_mensaje`, `recibido_en` | entrada |
| `mensajes` (solo texto enmascarado), `banderas` | entrada |
| `ruta`, `area`, `senal` | enrutar |
| `campos`, `pregunta`, `num_preguntas` | validar, preguntar |
| `categoria`, `subcategoria`, `impacto`, `urgencia` | clasificar |
| `faltantes` | completitud |
| `prioridad`, `sla_horas`, `fecha_limite`, `nota_sla` | prioridad_sla |
| `resumen`, `descripcion`, `intentos_formato` | redactar |
| `vence_en` (texto ISO con zona) | avisar_aprobador, con el valor guardado en `aprobaciones.vence_en`; una sola fuente aunque el nodo corra dos veces. **Implementado y probado:** `test_grafo_vence_en.py` (spec 004 N-1) |
| `modo`, `motivo`, `decision`, `folio` | nodos deterministas |

No está en el estado: el texto original, el contacto ni las llaves.

## Contratos de los modelos (salida estructurada)
| Agente | Salida | Recibe |
| --- | --- | --- |
| Enrutador | `{ruta, area, escalamiento{tipo, criterio, evidencia}}` (resuelve H-4) | áreas y palabras clave, sin catálogos |
| Validador | `{categoria_candidata, campos, faltantes, pregunta}` | catálogo de TI |
| Clasificador | `{categoria, subcategoria, impacto, urgencia}` (los dos últimos pueden ser `null`) | catálogo vía `consultar_catalogo` |
| Redactor | `{resumen, descripcion}` | solicitud ya clasificada |

Un valor fuera del catálogo se rechaza en código y se reintenta (FR-13).

**Trabajo nuevo respecto a U3:** los prompts de U3 están en `banco-contexto/Ariadna.json`. El del Enrutador solo devuelve `{ruta, area}`; la señal de escalamiento hay que agregarla (H-4).

## Memoria
- **Corta (una solicitud):** checkpointer SQLite persistente con `thread_id = id_hilo`. **Implementado:** `abrir_aplicacion` (`aplicacion/ensamblar.py`) abre `estado.db` y `mesa.db` y arma el grafo con el checkpointer inyectado. **Probado** (modelos y correo simulados): la pausa y el plazo sobreviven a un proceso nuevo en `test_app_reinicio_plazo.py`, salida en `evidencia/spec-004-persistencia.txt`.
- **Registro de negocio:** tickets, folios y medición en tablas propias. El checkpointer no es la base de tickets.
- **Larga:** ninguna en esta entrega. No hay store de largo plazo; se difiere por tiempo. **Idea, sin diseño detallado ni prueba (spec 004 M6):** guardar en un store de LangGraph situaciones como una aprobación expirada o un aviso no entregado, para volver a enviar el mensaje. **No implementada.**
- **Limitaciones a declarar:** Ariadna no recuerda nada entre solicitudes distintas. El aviso a las 24 h no es proactivo: la expiración es perezosa (se detecta al llegar una decisión o al correr `expirar_pendientes`, que existe y está probada pero nada la invoca hasta el comando de la etapa 3; FR-25 queda parcial). Un rechazo que llega tarde no se guarda como rechazo (spec 004 N-4).

## Fallas y paradas
- Reintentos en nodos con modelo (FR-27): `grafo/reintentos.py::llamar_con_respaldo` hace 1 intento y 1 reintento por cada espera de `(10, 30, 60)` s en el modelo principal y luego 1 intento en el respaldo. **No** se usa `RetryPolicy`: reejecuta el nodo y deja salir la excepción de `invoke`, y aquí hace falta pasar a un segundo modelo y terminar en `transferir` (P-19). Probado en `test_reintentos.py` y `test_grafo_fallas.py`.
- **Qué se reintenta (registro M5; implementado y probado: `test_reintentos_modelo.py`).** `infraestructura/reintentos_modelo.py::es_reintentable` reconoce 429 y 5xx por código de estado, sea cual sea la clase de la excepción, y `traducir_errores` los convierte en `ErrorDeModelo`, lo único que reintenta `grafo/reintentos.py`. Clase real de `langchain-google-genai` 4.5.4: el 429 sale como `GoogleRateLimitError`, **sin `.code`** (el código está en `__cause__`, un `ClientError`), por eso se recorre la cadena de causas. **Cuidado:** `ChatGoogleGenerativeAI(max_retries=...)` vale 6 por defecto y el SDK reintenta por su cuenta; el agente real debe construirse con `max_retries=REINTENTOS_DEL_SDK` (1) o los reintentos se multiplican y gastan la cuota (registro M2). **Errores sin reintento (implementado y probado: `test_reintentos_modelo.py`):** un 4xx distinto de 429 (400, 401, 403, 404: credencial, modelo inexistente, petición mal formada) o una caída de red sin código HTTP (`ConnectError`, `ReadTimeout`...) se traducen a `ServicioNoDisponible`; `enviar_mensaje` la convierte en la respuesta estándar «Error 401. Lo sentimos, tenemos problemas técnicos. El servicio se restablecerá a la brevedad.» (`resultado="servicio_no_disponible"`; sin código en una caída de red). No se reintenta ni se pasa al respaldo. **Límites aceptados por el tiempo:** no hay modelo de respaldo ni transferencia a una persona para este caso, nadie recibe aviso, y el hilo queda a medias (el siguiente mensaje de ese hilo lanzaría `HiloInterrumpido`). Mejora futura: decidir qué modelo de respaldo cubre un 404 de modelo o una caída del proveedor, y cerrar el hilo escribiendo en el checkpoint. Cualquier otro error (un `ValueError`) sale visible a propósito. Nager.Date: 2 reintentos con esperas de 1 y 3 s y tiempo de espera de 5 s (`festivos_con_reintentos.py`, registro M6; el tiempo de espera lo aplica `FestivosNager`, el cliente real de la etapa 4, con el filtro `global:false` de U3; probado con un servidor HTTP local en `test_festivos_nager.py`, y una prueba `en_linea` contra el servicio real que se excluye por defecto).
- Modelo de respaldo; si todo falla, `transferir` con motivo `falla_modelo`, sin cola manual (FR-28 queda sin cola; ver NFR-4 en `requisitos/SRS-logica-negocio.md`, sección 6.1).
- Límites: un tope de preguntas por empresa (`max_preguntas`, de 1 a 15, 7 en ALFA y BETA; implementado y probado: `test_grafo_max_preguntas.py`, `test_config_max_preguntas.py`), 1 reintento de formato y un `recursion_limit` explícito (20 = tramo legal más largo medido, 15 pasos, más un margen de 5; el valor por defecto de LangGraph 1.2.24 es 10007; medido con `diseno/evidencia/recursion_limit.py` y fijado por `test_recursion_limit.py`, que falla si cambia una arista; con 15 preguntas no hay `GraphRecursionError`, probado en `test_grafo_max_preguntas.py`). Si aun así se excede, `enviar_mensaje` devuelve una respuesta estándar (`resultado="limite_de_pasos"`), no la excepción; el hilo queda a medias (límite conocido). El tope de 3 era de U3 (spec 005).

## Registro sin duplicados (H-1)
`avisar_aprobador` y `registrar` son nodos separados de los `interrupt`. `registrar` abre una transacción, comprueba la llave única (`empresa_id`, `id_mensaje`), toma el folio e inserta el ticket. Si algo falla, no se consume el folio.

## Por comprobar antes de programar
- `langchain.mcp` está en **beta**; la alternativa es `langchain-mcp-adapters`. Fija versiones.
- Salida estructurada y llamada a herramientas con los modelos de D-73 (requiere llave).
- Reintentos con la excepción real de Gemini.
