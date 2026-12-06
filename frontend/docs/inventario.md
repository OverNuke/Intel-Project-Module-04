# Inventario de pantallas — frontend de Ariadna (etapa 1)
**Fecha:** 2026-12-06 · **Cambio:** `odd/tasks/frontend-v1.md` (T1) · **Estado:** parcial: solo está la página B (chat). Faltan los tableros de la Mesa (A).

## 1. Fuentes y su estado
| Fuente que pide el encargo | Estado | Evidencia |
| --- | --- | --- |
| `design/canvas/*.dc.html` | **No existe.** La entrada real es `banco-contexto/artefactos/frontend-v1.html`, un bundle exportado (2,7 MB, sin versionar) con 21 páginas comprimidas | SHA-256 `eaeb30a3f683bbd082b2dc158217d17edc63ef481adaaee75516ab2a7bb2b891`; 21 entradas en su manifiesto |
| `design/canvas/canvas.json` | **No existe** en el bundle ni en el repo. El índice se reconstruyó del orden de páginas del bundle y de los títulos | `page_order` del bundle |
| `ds/ticketguia/` (tokens, bundle.css, fuentes) | No hay carpeta `ds/`. Cada tablero lleva `tokens.css` y `bundle.css` embebidos, **idénticos** (normalizando espacios) a `banco-contexto/diseno-ui/ticketguia/tokens.css` y `components/bundle.css`, en las 21 páginas. Las fuentes no vienen en el bundle; están en `banco-contexto/diseno-ui/ticketguia/fonts/` (8 `.woff2`) | comparación hecha el 2026-12-06 |
| `ds/ticketguia-ext/oscuro.css` | **Solo existe embebido** en los tableros 19 y 20. Se extrajo de allí (1 583 bytes; encabezado: «EXTENSIÓN PROPUESTA ... requiere aprobación del sistema de diseño») | pendiente copiarlo al proyecto en la etapa 7 |
| `OverNuke/Intel-GenAI`, rama `Design-system-M02-project` | **No consultado:** es un repositorio remoto y no se autorizó leerlo. Se usó la copia local v1.5.2 | `banco-contexto/diseno-ui/README.md` |

Qué es cada tablero: cada página del bundle lleva, en el cuerpo, la etiqueta `<x-dc>` con un `<helmet>` (CSS propio del tablero) y el marcado. El `data-props` solo trae el tamaño de la vista previa (`$preview`). El bundle trae los títulos de los tableros pero no los códigos del encargo (`B-Procesando`, ...): la correspondencia de la columna «Código» sale del título y es una inferencia, salvo donde coincide palabra por palabra.

## 2. Cobertura frente al encargo
| Página del canvas | El encargo espera | Hay en el bundle |
| --- | --- | --- |
| «Aprobación de la mesa» (A) | A1 (con 6 estados), A2-Detalle, A2-Compacto, A2-Rechazar, A3-Resultados (4 estados) | **0 tableros** |
| «Estados del chat tras enviar» (B) | 17 situaciones + 2 compactas + B-Composer + B-ProcesandoOscuro = 21 | **21 tableros** |
| Borrador en el chat, vista del usuario (A2-Usuario) | 1 tablero | **0**; además ningún tablero B trae el texto «Abrir borrador», ni siquiera B-EnRevision |

## 3. Chat (B): un tablero por fila
Todos son estados de la ruta `/chat/:hilo` (no hay ruta propia por situación; el estado sale de la máquina de estados del hilo, etapa 5). Vista previa: 1440 × 720, salvo donde se indica. Todos usan `data-theme="azul"`, llevan el chip «Datos de ejemplo» en el encabezado, el botón fantasma «Volver», el campo de mensaje (`ai-card`) con «Ocultar chat» y «Adjuntar captura», y un `<output aria-live="polite">` bajo la tarjeta. Esas piezas comunes no se repiten en la columna «Componentes propios».

| # | Archivo (página del bundle) | Título del tablero | Código (inferido) | Estado que muestra | Componentes propios | Iconos | Notas |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 00 | `b4d91d71` | Procesando la solicitud | B-Procesando | Ariadna trabaja: el botón de enviar pasa a «Detener» (tooltip «Detener (Esc)») | Banda de tareas abierta: «Evaluando el riesgo…», «4 s», «3 tareas»; salida «Ariadna está evaluando el riesgo» | circle, circle-check, circle-dot, chevron-down, square | El texto del hilo es un único mensaje del usuario |
| 01 | `a1fec2eb` | Pregunta de seguimiento | B-Seguimiento | Ariadna pregunta una cosa | Opciones de respuesta (`role="group"`, «Opciones de respuesta»): «Desde hoy», «Desde ayer», «Hace varios días» | arrow-up | Enviar con `aria-disabled` y motivo «Escribe un mensaje para enviar» |
| 02 | `d89ad71d` | Solicitud en revisión | B-EnRevision | En revisión | Tarjeta de estado (`card sc` + `rail-rows`): «Referencia provisional» PROV-0039, «Estado» «En revisión» (pastilla `tone-info`); nota «Todavía no es un folio. La mesa responde en un máximo de 24 h.» | ticket, clock | Sin «Abrir borrador» |
| 03 | `4a20dc2b` | Solicitud aprobada | B-Aprobada | Aprobada con folio | Tarjeta de estado: «Folio» ALFA-TI-2026-000123, «Prioridad» «Crítica» (`tone-error`), «Fecha límite de atención» «Dom 6 dic 2026 · 10:00», «Estado» «Registrada» (`tone-success`) | ticket, gauge, calendar-clock, circle-check, octagon-alert | **Conflicto con el SRS:** folio con prioridad Crítica (Q-02) |
| 04 | `014db37a` | Solicitud rechazada | B-Rechazada | Rechazada | Tarjeta: PROV-0039, «Estado» «No registrada» (`tone-neutral`); nota «La referencia se liberó.» | ticket, circle-x | |
| 05 | `5c8592bb` | Sin respuesta en 24 horas | B-Sin24h | La mesa no decidió en 24 h | Tarjeta: PROV-0039, «Estado» «Sigue en revisión» (`tone-warning`); nota «Todavía no tiene folio.» | ticket, clock-alert | |
| 06 | `c4b4f5ec` | Emergencia | B-Emergencia | Emergencia | Aviso fijo `role="alert"`, `position: sticky`, tono error, título «Emergencia»; 911 y 5100 como enlaces `tel:` | octagon-alert | El aviso va **encima** del hilo |
| 07 | `da77d398` | Escalamiento | B-Escalamiento | Escalamiento por riesgo mayor | Aviso fijo `role="alert"`, sticky, título «Escalamiento» | triangle-alert | |
| 08 | `f07d5aba` | Prioridad crítica | B-Critica | Transferida a una persona | Solo mensajes | — | Coherente con SRS D-05 |
| 09 | `5da8e58e` | Preguntas agotadas | B-Agotadas | Transferida | Solo mensajes | — | |
| 10 | `c0b566ff` | Pidió hablar con una persona | B-Persona | Transferida | Solo mensajes | — | |
| 11 | `0f116e4f` | Información confidencial | B-Confidencial | Transferida por dato confidencial | Marca de dato enmascarado (`chip`) «[CLAVE]» dentro del mensaje del usuario | — | Única marca de datos que aparece en B |
| 12 | `747f555c` | Falla del modelo | B-FallaModelo | Transferida por falla técnica | Pastilla `tone-warning` «Problema técnico» | triangle-alert | |
| 13 | `6d1e55dd` | Área distinta de TI | B-AreaDistinta | Fuera del área de TI | Solo mensajes | — | |
| 14 | `0f851525` | Fuera de alcance | B-FueraAlcance | Fuera de alcance | Solo mensajes | — | |
| 15 | `73e004a0` | Mensaje bloqueado | B-Bloqueado | El Guardián bloqueó el mensaje | Pastilla `tone-neutral` «No se procesó» bajo el mensaje del usuario | triangle-alert | |
| 16 | `4948652c` | Hilo cerrado | B-HiloCerrado | Hilo cerrado | Línea «Esta solicitud está cerrada.» con candado sobre el campo; el textarea lleva `disabled`, y «Enviar» y «Adjuntar captura» llevan `aria-disabled="true"` | lock | «Enviar» explica el motivo («Hilo cerrado»); «Adjuntar captura» conserva su tooltip normal («PNG o JPG · hasta 5 MB») y no da el motivo (Q-09) |
| 17 | `e431d4be` | Emergencia, compacto | B-EmergenciaCompacto | Igual que 06 | Igual que 06 | octagon-alert | Vista previa 390 × 844 |
| 18 | `98d6596f` | Solicitud aprobada, compacto | B-AprobadaCompacto | Igual que 03 | Igual que 03 | los de 03 | 390 × 844 |
| 19 | `bb5b1fc3` | Campo de mensaje, estados | B-Composer | Seis estados, cada uno en claro y en oscuro (propuesta): «En reposo», «Con texto y adjunto» (chip `captura-vpn.png`, botón «Quitar»), «Ariadna trabajando», «Listo», «Hilo cerrado», «Chat oculto» («Mostrar chat») | Campo de mensaje, banda de tareas («Evaluando el riesgo…» → «Listo», «6 s»), chip de adjunto, `icon-btn` | arrow-up, chevron-down, circle, circle-check, circle-dot, eye, eye-off, lock, paperclip, square, x | 1440 × 2200; usa `data-mode="oscuro"` en 6 contenedores |
| 20 | `4fa24d41` | Procesando, tema oscuro | B-ProcesandoOscuro | Igual que 00 con `data-mode="oscuro"` | Igual que 00 | los de 00 | Pantalla completa en oscuro |

## 4. Mesa (A): lo que el encargo describe y no tiene tablero
Ninguna fila de esta tabla sale de un tablero. Rutas y estados son los del encargo (§4 y §7). Hasta recibir los tableros no se inventa nada más (marcado, componentes, textos).

| Código | Ruta propuesta (del encargo) | Estados (del encargo) | Tablero |
| --- | --- | --- | --- |
| A1 «Solicitudes por aprobar» (Main) | `/mesa/solicitudes` | con datos, vacía, cargando, error al cargar, ancho medio (1024), compacta (≤767, tarjetas) | **falta** |
| A2-Detalle | `/mesa/solicitudes/:id` (modal sobre la lista, enlazable) | detalle del borrador | **falta** |
| A2-Compacto | igual | compacto | **falta** |
| A2-Rechazar | igual (dentro de la misma ventana) | «¿Rechazar esta solicitud?», «Volver al borrador», «Rechazar solicitud» | **falta** |
| A3-Resultados | `/mesa/solicitudes/:id/resultado` | Aprobada, Rechazada, «Tu decisión llegó tarde», «Esta solicitud ya tiene una decisión» | **falta** |
| A2-Usuario | `/chat/:hilo` (ventana de solo lectura) | «Esperando a la mesa de TI», botón «Cerrar» | **falta**; el disparador «Abrir borrador» no está en ningún tablero B |

## 5. Componentes del encargo (punto 5) frente a lo que muestran los tableros B
Clases del sistema que usan los tableros: `btn`, `btn-primary`, `btn-secondary`, `btn-ghost`, `chip`, `pill` con `tone-*`, `card`, `rail-rows` / `rail-row`, `msg` / `msg--user`, `note`, `t-id`, `t-title`, `t-section`, `t-body`, `t-label`, `t-meta`, `icon`, `icon-16`. Las clases `ai-card`, `ai-ta`, `ai-pill`, `ai-send`, `sc`, `pg`, `chev`, `hide-sm` no son del sistema: las define el `<helmet>` de cada tablero (hay que revisar si caben en el sistema o se crean como CSS propio del proyecto con tokens).

| Componente del encargo | ¿Aparece en B? | Dónde |
| --- | --- | --- |
| Botón primary / secondary / ghost | sí | `btn-primary` (enviar), `btn-secondary` (pastillas, adjuntar, ocultar), `btn-ghost` («Volver») |
| `icon-btn` | sí | solo en 19 (botón «Quitar» del adjunto) |
| Pastilla de estado con tono | sí | 02, 03, 04, 05, 12, 15 |
| SLA | no | pertenece a A1 |
| Chip | sí | «Datos de ejemplo» (solo diseño), `[CLAVE]` (11), adjunto (19) |
| Etiqueta del asistente | no se identifica | `msg-who` «Ariadna» es texto, no etiqueta de origen; pendiente confirmar con los tableros A |
| Tarjeta | sí | 02–05 y 18 |
| Tabla ordenable | no | pertenece a A1 |
| Fila de datos (`rail-rows`) | sí | 02–05, 18 |
| Campo con etiqueta | no | pertenece a A2 |
| Mensaje de chat (usuario y Ariadna) | sí | todos |
| Tarjeta de estado (Referencia provisional / Folio) | sí | 02–05, 18 |
| Aviso fijo (emergencia y escalamiento) | sí | 06, 07, 17 |
| Opciones de respuesta (pastillas) | sí | 01 |
| Campo de mensaje (composer) | sí | todos; especificación en 19 |
| Banda de tareas | sí | 00, 19, 20 |
| Ventana modal | no | pertenece a A2 |
| Estado vacío | no | pertenece a A1 |
| Alerta | solo como aviso fijo | 06, 07, 17 |
| Tooltip | sí | `data-tooltip` y `data-tip` (motivo de deshabilitado, «Ocultar chat», «PNG o JPG · hasta 5 MB», «Detener (Esc)», «Quitar», «Hilo cerrado») |
| Marcas de datos enmascarados | una de once | 11: `[CLAVE]` |

## 6. Iconos que necesitan aprobación del equipo del sistema
El sprite real del sistema (`banco-contexto/diseno-ui/ticketguia/components/bundle.js`, línea 342) tiene 50 símbolos.

- **Usados por los tableros B y ausentes del sistema (6):** `calendar-clock`, `circle-x`, `eye`, `eye-off`, `paperclip`, `square`. Se marcan **pendientes de aprobación**.
- **Usados por los tableros B y ya en el sistema (14):** `arrow-left`, `arrow-up`, `chevron-down`, `circle`, `circle-check`, `circle-dot`, `clock`, `clock-alert`, `gauge`, `lock`, `octagon-alert`, `ticket`, `triangle-alert`, `x`. No necesitan aprobación.
- **Lista del encargo que no usa ningún tablero B (6):** `check`, `chevron-right`, `rotate-cw`, `info`, `file-text`, `tag`. Probablemente son de A; no se puede confirmar sin los tableros. Siguen ausentes del sistema.
- Corrección a la lista del encargo: `arrow-up` **sí** está en el sistema; no necesita aprobación.

## 7. Defectos de la exportación (afectan al trabajo)
1. Los símbolos del sprite embebido en los tableros traen `sc-camel-view-box="0 0 24 24"` en vez de `viewBox`. Como atributo no estándar, los iconos no escalan igual: el sprite del proyecto se reconstruye con `viewBox` (etapa 2).
2. El CSS de los 21 tableros define `.kv{grid-template-columns:140px minmax(0,1fr)}`: un tamaño escrito a mano, contra «Cero colores, tamaños o sombras escritos a mano». Ningún tablero B usa `.kv` (es un resto del CSS de A2). No se copia tal cual.
3. En los tableros, los estilos viajan como atributos `style="..."` en línea, con tokens. El encargo pide CSS plano con tokens y clases del sistema: se pasan a clases del proyecto al extraer los componentes. Con la búsqueda automática de valores fuera de token (aceptación §11) no se encontraron otros valores literales de color ni de tamaño en el marcado ni en el `<helmet>` de B.
