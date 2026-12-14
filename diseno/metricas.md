# Catálogo de métricas de Ariadna

**Para qué:** define cada cifra antes de mostrarla en «Seguimiento del agente». Si una cifra no está aquí, no se muestra.

**Estado:** los datos de `medicion` **se escriben hoy** (implementado). Ninguna métrica se calcula ni se muestra todavía: los cálculos están **diseñados**. Lo de LangSmith está **diseñado** y sin comprobar con datos reales. Leído en el código el 2026-12-14.

**Aprobado** por Keff el 2026-12-14, con los mínimos propuestos.

## Dos fuentes

| Fuente | Responde | Periodo | Unidad |
| --- | --- | --- | --- |
| Tabla `medicion` (FR-30) | Qué pasó con las solicitudes | Desde el último reinicio del servidor (el disco publicado no persiste) | Una conversación terminada |
| LangSmith | Cómo funciona el agente | Últimos 14 días | Un mensaje que llega al agente |

Las dos unidades no se mezclan ni se dividen entre sí.

## Fuente 1: `medicion`

Hay una fila por empresa y conversación (`empresa_id`, `id_hilo`). Se escribe al terminar el flujo; si se escribe otra vez, reemplaza a la anterior.

### Cómo se clasifica una fila

La tabla no guarda el resultado; se deduce. Los grupos no se solapan.

| Grupo | Regla |
| --- | --- |
| Registrada | `decision_aprobacion` = `aprobado` |
| Rechazada | `decision_aprobacion` = `rechazado` |
| Vencida | `decision_aprobacion` = `expirado` |
| Transferida | `motivo_rechazo_o_transferencia` es `emergencia`, `escalamiento`, `preguntas_agotadas`, `categoria_sensible`, `prioridad_critica`, `falla_modelo` o `formato_invalido` |
| Bloqueada | `motivo_rechazo_o_transferencia` = `bloqueado` |
| Mensaje vacío | `motivo_rechazo_o_transferencia` = `entrada_vacia` |
| Fuera de TI | `motivo_rechazo_o_transferencia` vacío y `decision_aprobacion` vacía |

**Solicitudes de TI terminadas** = registradas + rechazadas + vencidas + transferidas. Es el denominador habitual.

### Métricas

| Métrica | Numerador | Denominador | Periodo | n mínimo propuesto | Columna de origen | Estado |
| --- | --- | --- | --- | --- | --- | --- |
| Solicitudes de TI terminadas | Los cuatro grupos | — | Desde la primera fila | Se muestra siempre | `decision_aprobacion`, `motivo_rechazo_o_transferencia` | Diseñado |
| Tasa de transferencia | Transferidas | Solicitudes de TI terminadas | Desde la primera fila | 10 | `motivo_rechazo_o_transferencia` | Diseñado |
| Motivos de transferencia | Transferidas de cada motivo | Transferidas | Desde la primera fila | 10 | `motivo_rechazo_o_transferencia` | Diseñado |
| Resultado de la aprobación | Registradas, rechazadas y vencidas | Filas con decisión | Desde la primera fila | 10 | `decision_aprobacion` | Diseñado |
| Preguntas de seguimiento por solicitud | Suma de preguntas | Solicitudes de TI terminadas | Desde la primera fila | 10 | `preguntas_seguimiento` | Diseñado |
| Escalamientos por fuente (`lista` o `enrutador`) | Conversaciones con un riesgo de cada fuente | Conversaciones con algún riesgo | Desde la primera fila | Se muestra como conteo | `activaciones.fuente` | Diseñado |
| Tiempo hasta el registro (mediana) | Diferencia entre las dos marcas, incluida la espera de aprobación | Registradas | Desde la primera fila | 10 | `recibido_en`, `registrado_en` | Diseñado |

«Desde la primera fila» es el `recibido_en` más antiguo, que es la fecha que se muestra; en la versión publicada coincide con el último reinicio. Por debajo del n mínimo se muestran los conteos, sin porcentaje ni mediana.

### Qué puede torcer estas cifras

- **Faltan conversaciones.** No hay fila si la conversación espera aprobación, se abandonó o se cortó con `servicio_no_disponible` o `limite_de_pasos`. Cuando el modelo agota reintentos y respaldo sí hay fila: es una transferencia por `falla_modelo`.
- **Vencidas:** solo aparecen cuando algo ejecuta el vencimiento (al arrancar, al listar y al leer un hilo vencido).
- **Riesgo mientras se espera aprobación:** se atiende aparte y crea la fila antes de la decisión, así que la conversación cuenta como transferida hasta que la fila final la reemplaza. La corrida de riesgo nunca reemplaza una fila existente (diseñado; se prueba en la etapa 4).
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
- «Mensajes atendidos» no es todo lo recibido: un duplicado, un mensaje a una conversación cerrada o en espera de aprobación (sin riesgo) se responde sin ejecutar el grafo.
- Por comprobar con la primera consulta real: que la ejecución principal traiga los tokens, que Gemini los informe y la unidad del tiempo.
- El plan gratuito admite 5,000 trazas al mes; pasado el tope, las cifras quedan cortas.

## Lo que no se mide

| Qué | Por qué |
| --- | --- |
| Adopción | No se sabe cuántas solicitudes llegan por fuera de Ariadna: no hay denominador |
| Satisfacción | No hay encuesta |
| Tiempo ahorrado | No hay línea base de cuánto tardaba antes |
| Tiempo de la mesa por ticket | No se registra cuánto trabaja una persona en un ticket |
| Aprobadas «con corrección» | Quien aprueba no puede corregir la categoría |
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
| NFR-25, paso a modo autónomo | **No alcanza:** sin poder corregir, «aprobado sin cambios» no distingue nada |

## Pendiente

La spec 015 (formulario manual) todavía no está en `main`. En su rama, esas solicitudes llevan `canal` = `formulario` y una aprobada puede terminar transferida, con lo que una fila tendría decisión y motivo a la vez. Al integrarla hay que revisar la clasificación y decidir si se cuentan aparte (tarea T4.0).
