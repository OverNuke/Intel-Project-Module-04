# Catálogo de métricas de Ariadna

**Para qué:** define cada cifra antes de mostrarla en «Seguimiento del agente». Si una cifra no está aquí, no se muestra.

**Estado:** las cifras de `medicion` se calculan y se muestran en «Seguimiento del agente», **probadas con datos sintéticos** (`backend/tests/test_dominio_metricas.py`, `test_app_metricas.py`, `test_api_metricas.py`); no se han visto en el servicio publicado. Lo de LangSmith está **diseñado** y sin comprobar con datos reales. Actualizado el 2026-12-14.

**Aprobado** por Keff el 2026-12-14, con los mínimos propuestos. Las reglas del formulario manual (spec 015) se aprobaron el mismo día.

## Dos fuentes

| Fuente | Responde | Periodo | Unidad |
| --- | --- | --- | --- |
| Tabla `medicion` (FR-30) | Qué pasó con las solicitudes | Desde el último reinicio del servidor (el disco publicado no persiste) | Una conversación terminada |
| LangSmith | Cómo funciona el agente | Últimos 14 días | Un mensaje que llega al agente |

Las dos unidades no se mezclan ni se dividen entre sí.

## Fuente 1: `medicion`

Hay una fila por empresa y conversación (`empresa_id`, `id_hilo`). Se escribe al terminar el flujo; si se escribe otra vez, reemplaza a la anterior.

### Cómo se clasifica una fila

La tabla no guarda el resultado; se deduce. Las reglas se aplican en este orden y los grupos no se solapan.

| Grupo | Regla |
| --- | --- |
| Rechazada | `decision_aprobacion` = `rechazado` |
| Vencida | `decision_aprobacion` = `expirado` |
| Registrada | Tiene hora de registro (`registrado_en`): existe un folio |
| Transferida | `motivo_rechazo_o_transferencia` es `emergencia`, `escalamiento`, `preguntas_agotadas`, `categoria_sensible`, `prioridad_critica`, `falla_modelo` o `formato_invalido` |
| Bloqueada | `motivo_rechazo_o_transferencia` = `bloqueado` |
| Mensaje vacío | `motivo_rechazo_o_transferencia` = `entrada_vacia` |
| Fuera de TI | Sin `registrado_en`, sin `decision_aprobacion` y sin motivo |

**Solicitudes de TI terminadas** = registradas + rechazadas + vencidas + transferidas. Es el denominador habitual.

### Formulario manual (spec 015)

- Sus filas llevan `canal` = `formulario` y **cuentan junto con las del chat**, salvo en «Preguntas por solicitud»: el formulario no hace preguntas.
- Una solicitud crítica o sensible del formulario se aprueba y **aun así se transfiere**, sin folio: cuenta solo como transferida.
- Si de una conversación que falló salió un formulario (`mensajes_recibidos.hilo_origen`), **cuenta una sola vez**: cuando el formulario ya tiene su fila, la de la conversación que falló no se cuenta. Mientras el formulario espera aprobación, o si quedó bloqueado, cuenta la que falló. Costo: esa falla deja de aparecer en «Falla del modelo».

### Métricas

| Métrica | Numerador | Denominador | Periodo | n mínimo propuesto | Columna de origen | Estado |
| --- | --- | --- | --- | --- | --- | --- |
| Solicitudes de TI terminadas | Los cuatro grupos | — | Desde la primera fila | Se muestra siempre | `decision_aprobacion`, `registrado_en`, `motivo_rechazo_o_transferencia`, `mensajes_recibidos.hilo_origen` | Probado |
| Tasa de transferencia | Transferidas | Solicitudes de TI terminadas | Desde la primera fila | 10 | `motivo_rechazo_o_transferencia` | Probado |
| Motivos de transferencia | Transferidas de cada motivo | Transferidas | Desde la primera fila | 10 | `motivo_rechazo_o_transferencia` | Probado |
| Resultado de la aprobación | Registradas, rechazadas y vencidas | Registradas + rechazadas + vencidas | Desde la primera fila | 10 | `decision_aprobacion`, `registrado_en` | Probado |
| Preguntas de seguimiento por solicitud | Suma de preguntas, sin el formulario | Solicitudes de TI terminadas que no son del formulario | Desde la primera fila | 10 | `preguntas_seguimiento`, `canal` | Probado |
| Escalamientos por fuente (`lista` o `enrutador`) | Conversaciones con un riesgo de cada fuente | Conversaciones con algún riesgo | Desde la primera fila | Se muestra como conteo | `activaciones.fuente` | Probado |
| Tiempo hasta el registro (mediana) | Diferencia entre las dos marcas, incluida la espera de aprobación | Registradas | Desde la primera fila | 10 | `recibido_en`, `registrado_en` | Probado |

«Desde la primera fila» es el `recibido_en` más antiguo, que es la fecha que se muestra; en la versión publicada coincide con el último reinicio. Por debajo del n mínimo se muestran los conteos, sin porcentaje ni mediana.

### Qué puede torcer estas cifras

- **Faltan conversaciones.** No hay fila si la conversación espera aprobación, se abandonó o se cortó con `servicio_no_disponible` o `limite_de_pasos`. Cuando el modelo agota reintentos y respaldo sí hay fila: es una transferencia por `falla_modelo`. Una conversación cortada que después recibe un mensaje de riesgo sí genera fila, como transferida.
- **Vencidas:** solo aparecen cuando algo ejecuta el vencimiento (al arrancar, al listar y al leer un hilo vencido).
- **Riesgo mientras se espera aprobación:** se atiende aparte y crea la fila antes de la decisión, así que la conversación cuenta como transferida hasta que la fila final la reemplaza. La corrida de riesgo nunca reemplaza una fila existente (probado: `backend/tests/test_app_medicion_riesgo.py`).
- **Emergencia en una conversación que ya tenía fila sin ser solicitud** (fuera de TI, o un reinicio tras un mensaje vacío que aún espera aprobación): como la corrida de riesgo no reemplaza filas, cuenta en «Escalamientos» pero no en «Transferidas». Si es el único caso, la pantalla dice que no hay solicitudes.
- **Emergencia en la conversación que falló, después de registrar su formulario:** cuenta en «Escalamientos» y no en «Transferidas», porque esa conversación se descarta.
- **Escalamientos:** se leen de `activaciones`, que guarda todos los riesgos. Esa tabla no tiene fecha: en la versión publicada comparte el periodo (ambas se borran al reiniciar), en local puede no coincidir.
- En local también cuentan las pruebas de consola (`canal` = `consola`).

## Fuente 2: LangSmith

Ejecuciones principales llamadas `mensaje`, filtradas por `empresa_id`, de los últimos 14 días.

| Métrica | Numerador | Denominador | Periodo | n mínimo | Campo de origen | Estado |
| --- | --- | --- | --- | --- | --- | --- |
| Mensajes atendidos | Ejecuciones `mensaje` | — | Últimos 14 días | Se muestra siempre | `run_count` | Diseñado |
| Tiempo de respuesta (mediana) | La mitad tarda menos | Mensajes atendidos | Últimos 14 días | 1 | `latency_p50` | Diseñado |
| Tiempo de respuesta (percentil 99) | 99 de cada 100 tardan menos | Mensajes atendidos | Últimos 14 días | 100 | `latency_p99` | Diseñado |
| Tokens usados | Suma del periodo | — | Últimos 14 días | Se muestra siempre | `total_tokens` | Diseñado, por comprobar |
| Mensajes con falla técnica | Los cortados con `servicio_no_disponible`, `limite_de_pasos` o un error inesperado | Mensajes atendidos | Últimos 14 días | 1 | `error_rate` | Diseñado |

- Una falla técnica no es una respuesta equivocada.
- **No incluye** las transferencias por `falla_modelo`: el grafo las atrapa y termina bien; se ven en la fuente 1. Las fallas técnicas son justo las conversaciones que no tienen fila allí. Leído en el código; se confirma en la tarea T5.3.
- «Mensajes atendidos» no es todo lo recibido: un duplicado, un mensaje a una conversación cerrada o en espera de aprobación (sin riesgo) se responde sin ejecutar el grafo, y los envíos del formulario manual no se llaman `mensaje`.
- Por comprobar con la primera consulta real: que la ejecución principal traiga los tokens, que Gemini los informe y la unidad del tiempo.
- El plan gratuito admite 5,000 trazas al mes; pasado el tope, las cifras quedan cortas.

## Lo que no se mide

| Qué | Por qué |
| --- | --- |
| Adopción | No se sabe cuántas solicitudes llegan por fuera de Ariadna: no hay denominador |
| Satisfacción | No hay encuesta |
| Tiempo ahorrado | No hay línea base de cuánto tardaba antes |
| Tiempo de la mesa por ticket | No se registra cuánto trabaja una persona en un ticket |
| Aprobadas «con corrección» | En el chat quien aprueba no puede corregir. En el formulario sí, pero la fila guarda solo la categoría ya corregida |
| Acierto de la categoría | `categoria_final` es una copia de `categoria_sugerida` al registrar: compararlas daría siempre 100 % |
| Reasignaciones entre áreas | No están construidas (FR-46): `reasignaciones` queda vacía |
| Veces que alguien pide hablar con una persona | Ningún código lo detecta (`aplicacion/vista_hilo.py`) |
| Conversaciones abandonadas | No generan fila |

## Relación con los objetivos

| Objetivo | Con estas cifras |
| --- | --- |
| G1, mala clasificación (D-65) | **No sale de la operación.** Se mide con casos sintéticos y una clave escrita antes de correr |
| G3, tiempo de la mesa por ticket (D-65) | **No se mide.** «Tiempo hasta el registro» es otra cosa: incluye la espera |
| NFR-13, categoría correcta ≥ 80 % de 10 casos | Igual que G1: prueba con clave, no esta pantalla |
| NFR-25, paso a modo autónomo | **No alcanza:** no queda guardado si hubo corrección, así que «aprobado sin cambios» no distingue nada |
