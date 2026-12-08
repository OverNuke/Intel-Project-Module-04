# Inventario de pantallas — frontend de Ariadna
**Fecha:** 2026-12-06 · **Cambio:** `odd/tasks/frontend-v1.md` (T1) · **Estado:** completo: 32 tableros (11 de A y 21 de B). La primera versión de este inventario (solo B, desde un bundle) se completó cuando Keff entregó la carpeta del canvas (L6).

## 1. Fuentes y su estado
| Fuente que pide el encargo | Estado | Evidencia |
| --- | --- | --- |
| `design/canvas/*.dc.html` | Está en `banco-contexto/Ariadna-Aprobación-mesa-y-estados-chat-project/` (32 `.dc.html`, `Main.dc.html` incluido). Es la fuente de los tableros | `README.md` de esa carpeta |
| `design/canvas/canvas.json` | Existe: 32 artboards (con página, posición y tamaño), 12 notas de título y 2 páginas: «aprobacion» y «estados-chat» | `canvas.json` |
| `ds/ticketguia/` | Existe (`tokens.css`, `tokens.json`, `components/bundle.css`, `bundle.js`, `index.d.ts`, 8 fuentes). Idéntico a `banco-contexto/diseno-ui/ticketguia/` salvo los finales de línea (la copia del repo está en CRLF por `autocrlf`; el índice de git guarda LF) | comparación normalizada el 2026-12-06 |
| `ds/ticketguia-ext/oscuro.css` | Existe (extensión propuesta, sin aprobar) | encabezado del archivo |
| `OverNuke/Intel-GenAI`, rama `Design-system-M02-project` | **No consultado:** repositorio remoto sin autorización de lectura. Se usó la copia local | `banco-contexto/diseno-ui/README.md` |
| `_runtime/` (React, `support.js`) | Es el motor que abre los tableros dentro del canvas. No se usa en el producto ni se versiona | `README.md` de la carpeta |

Cada tablero es un `.dc.html`: `<x-dc>` con un `<helmet>` (CSS propio del tablero), el marcado y un `<script type="text/x-dc">` con `data-props`. Ese script no trae lógica (`renderVals() { return {}; }`): los tableros son estáticos. El bundle de la primera entrega (`frontend-v1.html`) dejó de ser fuente: la carpeta lo reemplaza, y los 21 tableros de B de ambos orígenes tienen **el mismo texto**.

## 2. Cobertura frente al encargo
| Página del canvas | El encargo espera | Hay |
| --- | --- | --- |
| «Aprobación de la mesa» (A) | A1 (con datos, vacía, cargando, error, 1024, compacta), A2-Detalle, A2-Compacto, A2-Rechazar, A3-Resultados, A2-Usuario | **11 tableros**, todos |
| «Estados del chat tras enviar» (B) | 17 situaciones + 2 compactas + B-Composer + B-ProcesandoOscuro | **21 tableros**, todos |

## 3. Mesa (A)
Rutas del encargo (§4). Los tableros usan `data-theme="azul"`, llevan el chip «Datos de ejemplo» (solo diseño) y, salvo A1-Cargando y A1-Error, el encabezado «Solicitudes por aprobar» con la bajada «Borradores de formulario que Ariadna preparó y que necesitan tu decisión.».

| Tablero (artboard) | Tamaño | Ruta | Estado que muestra | Componentes (clases del sistema) | Iconos | ARIA |
| --- | --- | --- | --- | --- | --- | --- |
| `Main` A1 Lista (con datos) | 1920 × 1080 | `/mesa/solicitudes` | 6 filas «Por aprobar (6)», «Primero los que vencen antes», nota «Abre un borrador con clic, Enter o Alt + clic.» | `card`, `table`, `th-sort`, `id-link`, `td-fill`, `pill tone-*`, `sla`, `note`, `sec-head`, `t-id` | arrow-up, arrow-up-down, chevron-up/chevrons-up, chevron-right, clock, file-text, info, octagon-alert | `aria-sort` («Prioridad» none, «Vence en» ascending), caption `sr`, columna «Abrir» solo para lector |
| `A1-Medio` | 1024 × 768 | igual | Igual que Main sin la columna Categoría (`.col-cat` se oculta a ≤1100) | igual | igual | igual |
| `A1-Compacto` | 390 × 1250 | igual | Tarjetas en vez de tabla (≤767) | `card`, `pill`, `sla`, `t-id` | los de Main | — |
| `A1-Vacia` | 1440 × 640 | igual | «Por aprobar (0)» y estado vacío «No hay solicitudes por aprobar.» | `empty` (icono grande) | inbox | — |
| `A1-Cargando` | 1440 × 640 | igual | Nota «Cargando solicitudes por aprobar…» y una tarjeta de filas esqueleto | `note`, `card` | rotate-cw | `role="status"`, `aria-busy="true"` |
| `A1-Error` | 1440 × 640 | igual | «No pudimos cargar las solicitudes por aprobar.», «Revisa tu conexión e inténtalo de nuevo.», botón «Reintentar» | `alert`, `btn` | octagon-alert, rotate-cw | `role="alert"` |
| `A2-Detalle` | 1920 × 1080 | `/mesa/solicitudes/:id` | Ventana modal «Revisar borrador» sobre la lista; filas: Categoría, Subcategoría, Impacto, Urgencia, Prioridad («Calculada por reglas»), Fecha límite; campos de solo lectura Resumen y Descripción («Lo llenó el asistente»); marcas `[EXT]`, `[NOMBRE]`; pie con «Rechazar» (secundario) y «Aprobar» (primario) | `rail-rows`, `pill`, `sla`, `chip`, `assist-tag`, `field-head`, `field-label`, `input`, `note`, `icon-btn`, `btn` | x, layout-grid, tag, users, signal-high, gauge, calendar-clock, sparkles, eye-off, info, circle-x, check | `role="dialog"` `aria-modal="true"`, `role="group"` en la descripción, botón «Cerrar sin decidir» |
| `A2-Compacto` | 390 × 844 | igual | Igual que A2-Detalle a ancho compacto | igual | igual | igual |
| `A2-Rechazar` | 1440 × 900 | igual (misma ventana) | El pie cambia a la confirmación: aviso `tone-warning` «¿Rechazar esta solicitud?» / «El ticket no se registrará y avisaremos al usuario.», botones «Volver al borrador» y «Rechazar solicitud» | `alert tone-warning`, `btn` | triangle-alert, circle-x | `role="group"` `aria-labelledby="conf-t"` |
| `A2-Usuario` | 1440 × 900 | `/chat/:hilo` (ventana de solo lectura) | El chat con la tarjeta «Borrador de tu solicitud» (PROV-0039, «Esperando a la mesa de TI», enlace «Abrir borrador») y la ventana «Tu borrador», sin «Aprobar» ni «Rechazar»; pie «Te avisaremos cuando la mesa decida.» y botón «Cerrar» | los del chat y de A2-Detalle | los de A2-Detalle y paperclip | `role="dialog"`, `aria-live` |
| `A3-Resultados` | 1440 × 900 | `/mesa/solicitudes/:id/resultado` | Las cuatro situaciones en un solo tablero: «Solicitud aprobada» («Registrada con el folio ALFA-TI-2026-000123. El usuario ya recibió el aviso de aprobado.»), «Solicitud rechazada» («El usuario ya recibió el aviso.»), «Tu decisión llegó tarde» y «Esta solicitud ya tiene una decisión» (con «Decisión», «Folio», «Cuándo»: «Hoy · 10:42, por otra persona de la mesa»); cada una con «Volver a la lista» | `card`, `pill`, `rail-rows`, `btn` | circle-check, circle-x, clock-alert, ticket, user-check | `role="alert"` y `role="status"` |

## 4. Chat (B): un tablero por fila
Todos son estados de la ruta `/chat/:hilo`; el estado sale de la máquina de estados del hilo. Vista previa: 1440 × 720, salvo donde se indica. Todos usan `data-theme="azul"` y llevan el chip «Datos de ejemplo», el botón fantasma «Volver», el campo de mensaje (`ai-card`) con «Ocultar chat» y «Adjuntar captura», y un `<output aria-live="polite">` bajo la tarjeta. Esas piezas comunes no se repiten en «Componentes propios».

| # | Tablero | Código | Estado que muestra | Componentes propios | Iconos | Notas |
| --- | --- | --- | --- | --- | --- | --- |
| 00 | `B-Procesando` | B-Procesando | Ariadna trabaja: «Enviar» pasa a «Detener» (tooltip «Detener (Esc)») | Banda de tareas abierta: «Evaluando el riesgo…», «4 s», «3 tareas»; salida «Ariadna está evaluando el riesgo» | circle, circle-check, circle-dot, chevron-down, square | |
| 01 | `B-Seguimiento` | B-Seguimiento | Ariadna pregunta una cosa | Opciones de respuesta (`role="group"`): «Desde hoy», «Desde ayer», «Hace varios días» | arrow-up | Enviar con `aria-disabled` y motivo «Escribe un mensaje para enviar» |
| 02 | `B-EnRevision` | B-EnRevision | En revisión | Tarjeta de estado (`card sc` + `rail-rows`): «Referencia provisional» PROV-0039, «Estado» «En revisión» (`tone-info`); nota «Todavía no es un folio. La mesa responde en un máximo de 24 h.» | ticket, clock | |
| 03 | `B-Aprobada` | B-Aprobada | Aprobada con folio | Tarjeta: «Folio» ALFA-TI-2026-000123, «Prioridad» «Crítica» (`tone-error`), «Fecha límite de atención» «Dom 6 dic 2026 · 10:00», «Estado» «Registrada» (`tone-success`) | ticket, gauge, calendar-clock, circle-check, octagon-alert | Q-02 |
| 04 | `B-Rechazada` | B-Rechazada | Rechazada | Tarjeta: PROV-0039, «Estado» «No registrada» (`tone-neutral`); nota «La referencia se liberó.» | ticket, circle-x | |
| 05 | `B-Sin24h` | B-Sin24h | La mesa no decidió en 24 h | Tarjeta: PROV-0039, «Estado» «Sigue en revisión» (`tone-warning`); nota «Todavía no tiene folio.» | ticket, clock-alert | |
| 06 | `B-Emergencia` | B-Emergencia | Emergencia | Aviso fijo `role="alert"`, `position: sticky`, tono error, «Emergencia»; 911 y 5100 como enlaces `tel:` | octagon-alert | El aviso va **encima** del hilo y fuera de `#hilo` |
| 07 | `B-Escalamiento` | B-Escalamiento | Escalamiento | Aviso fijo `role="alert"`, sticky, «Escalamiento» | triangle-alert | |
| 08 | `B-Critica` | B-Critica | Transferida: prioridad crítica | Solo mensajes | — | |
| 09 | `B-Agotadas` | B-Agotadas | Transferida: preguntas agotadas | Solo mensajes | — | |
| 10 | `B-Persona` | B-Persona | Transferida: pidió hablar con una persona | Solo mensajes | — | |
| 11 | `B-Confidencial` | B-Confidencial | Transferida: dato confidencial | Marca (`chip`) «[CLAVE]» en el mensaje del usuario | — | Única marca de datos en B |
| 12 | `B-FallaModelo` | B-FallaModelo | Transferida: falla técnica | Pastilla `tone-warning` «Problema técnico» | triangle-alert | |
| 13 | `B-AreaDistinta` | B-AreaDistinta | Fuera del área de TI | Solo mensajes | — | |
| 14 | `B-FueraAlcance` | B-FueraAlcance | Fuera de alcance | Solo mensajes | — | |
| 15 | `B-Bloqueado` | B-Bloqueado | Mensaje bloqueado | Pastilla `tone-neutral` «No se procesó» bajo el mensaje del usuario | triangle-alert | |
| 16 | `B-HiloCerrado` | B-HiloCerrado | Hilo cerrado | Línea «Esta solicitud está cerrada.» con candado sobre el campo; el textarea lleva `disabled`; «Enviar» y «Adjuntar captura» llevan `aria-disabled="true"` | lock | «Enviar» da el motivo («Hilo cerrado»); «Adjuntar captura» conserva su tooltip normal (Q-09) |
| 17 | `B-EmergenciaCompacto` | B-EmergenciaCompacto | Igual que 06 | Igual que 06 | octagon-alert | 390 × 844 |
| 18 | `B-AprobadaCompacto` | B-AprobadaCompacto | Igual que 03 | Igual que 03 | los de 03 | 390 × 844 |
| 19 | `B-Composer` | B-Composer | Seis estados, cada uno en claro y en oscuro (propuesta): «En reposo», «Con texto y adjunto» (chip `captura-vpn.png`, «Quitar»), «Ariadna trabajando», «Listo», «Hilo cerrado», «Chat oculto» («Mostrar chat») | Campo de mensaje, banda de tareas («Evaluando el riesgo…» → «Listo», «6 s»), chip de adjunto, `icon-btn` | arrow-up, chevron-down, circle, circle-check, circle-dot, eye, eye-off, lock, paperclip, square, x | 1440 × 2200; `data-mode="oscuro"` en 6 contenedores |
| 20 | `B-ProcesandoOscuro` | B-ProcesandoOscuro | Igual que 00 con `data-mode="oscuro"` | Igual que 00 | los de 00 | Pantalla completa en oscuro |

## 5. Componentes del encargo (punto 5) y dónde aparecen
Las clases propias de los tableros (no están en `bundle.css`): `pg`, `col-cat`, `scrim`, `kv`, `ai-card`, `ai-ta`, `ai-pill`, `ai-send`, `sc`, `chev`, `hide-sm`. Las define el `<helmet>` de cada tablero; el proyecto las pasa a CSS propio con tokens.

| Componente | Dónde | Estados |
| --- | --- | --- |
| Botón primary / secondary / ghost | todos los tableros | enabled, `aria-disabled` con motivo |
| `icon-btn` | A2 («Cerrar sin decidir»), B-Composer («Quitar») | |
| Pastilla de estado con tono | A1, A2, A3, B (02–05, 12, 15) | `tone-error/warning/info/success/neutral` |
| SLA (`pill … sla`) | A1, A2 | `tone-error` (< 1 h o vencido), `tone-warning` (< 4 h), `tone-muted` (resto; el encargo dice «neutro» y el tablero usa `tone-muted`) |
| Chip | «Datos de ejemplo» (solo diseño), marcas de datos, adjunto | |
| Etiqueta del asistente (`assist-tag`) | A2: «Lo llenó el asistente» | |
| Tarjeta | A1, A3, B | |
| Tabla ordenable | A1 | `aria-sort` none / ascending / descending |
| Fila de datos (`rail-rows`) | A2, A3, B | |
| Campo con etiqueta | A2 (Resumen, solo lectura) | `readonly` |
| Mensaje de chat | B | usuario, Ariadna |
| Tarjeta de estado (Referencia provisional / Folio) | B (02–05, 18) | |
| Aviso fijo | B (06, 07, 17) | emergencia, escalamiento |
| Opciones de respuesta | B (01) | |
| Campo de mensaje | todos los B, A2-Usuario; especificación en B-Composer | 6 estados |
| Banda de tareas | B (00, 19, 20) | evaluando, listo |
| Ventana modal | A2 (4 tableros) | detalle, confirmación de rechazo, solo lectura |
| Estado vacío | A1-Vacia | |
| Alerta | A1-Error, A2-Rechazar, A3 | `role="alert"` |
| Tooltip | todos | `data-tooltip`, `data-tip` |
| Marcas de datos enmascarados | A2 (`[EXT]`, `[NOMBRE]`), B (`[CLAVE]`) | |

## 6. Iconos que necesitan aprobación del equipo del sistema
El sprite del sistema (`bundle.js`, línea 342) tiene 50 símbolos. Los tableros usan 12 que **no están**: `calendar-clock`, `check`, `chevron-right`, `circle-x`, `eye`, `eye-off`, `file-text`, `info`, `paperclip`, `rotate-cw`, `square`, `tag`. Se marcan **pendientes de aprobación**.
La lista del encargo tenía además `arrow-up`; **ya está en el sistema** y no necesita aprobación. Los demás iconos usados ya están en el sprite.

## 7. Defectos de la exportación y valores sin token
1. Los símbolos del sprite embebido en los tableros del bundle traían `sc-camel-view-box` en vez de `viewBox`. Los `.dc.html` de la carpeta no incluyen sprite propio: lo trae el motor. El sprite del proyecto se reconstruye con `viewBox`.
2. Valores escritos a mano en los tableros de A (el marcado de B no tiene): `max-width:960px` (ventana modal, 4 tableros), `.kv{grid-template-columns:140px minmax(0,1fr)}`, `minmax(260px,1fr)` (3 tableros) y `flex:1 1 260px`, `minmax(420px,1fr)` (1 tablero), y anchos `96px`, `120px`, `140px` en las filas esqueleto de A1-Cargando. Tratamiento (T2): `420px` equivale a `--size-island-panel`; `260px` se sustituye por `--size-card-min` (240 px; mismo número de columnas en el ancho del modal); los anchos del esqueleto pasan a porcentajes; los dos valores sin equivalente (modal 960 px y etiqueta `kv` 140 px) van a un archivo de tokens de extensión `src/styles/tokens-ext.css`, marcado «pendiente de aprobación del sistema de diseño», como `oscuro.css`.
3. Los estilos viajan como atributos `style="..."` con tokens. Se pasan a clases del proyecto.
4. Los tableros usan `style="background:var(--tint);color:var(--ink)"` sobre `.alert.tone-warning`: esas variables las define `.tone-*` de `bundle.css`; funciona sin duplicar estilos.

## 8. Pantallas del producto completo (ODD `frontend-prototipo-completo`, 2026-12-07)

Además de los 32 tableros de §3 y §4, la aplicación tiene estas pantallas. Su fuente es el prototipo v1.5 y el sistema de diseño v1.5.2, no un tablero del canvas. Todas se prueban con axe (claro y oscuro) y con reflujo a 320, 390, 1024 y 1440 px.

| Pantalla | Ruta | Acceso | Datos |
| --- | --- | --- | --- |
| Landing | `/` | pública (con sesión va a `/inicio`) | — |
| Inicia sesión | `/acceso` | pública (con sesión va a `/inicio`) | `POST /api/sesion` |
| Sesión cerrada | `/sesion-cerrada` | pública | — |
| Inicio | `/inicio` | cualquier sesión | `GET /api/hilos` (con datos, vacía, cargando, error) |
| Mis tickets | `/tickets` | cualquier sesión | `GET /api/hilos` |
| Detalle del ticket | `/tickets/:id` | cualquier sesión | `GET /api/hilos` (50 más recientes); si no está, 404 |
| ¿Qué necesitas? | `/necesitas` | cualquier sesión | — (enlaces al chat con id nuevo) |
| Mi equipo | `/equipo` | cualquier sesión | **Ejemplo** (sin API) |
| TI · Seguimiento | `/ti` | `ti` | **Ejemplo** (sin API) |
| Supervisor · Seguimiento del agente | `/supervisor` | `supervisor` | **Ejemplo** (sin API) |
| Sin acceso | (dentro del armazón) | rol equivocado o 403 | — |
| Aviso de sesión | (ventana) | 2 min antes del vencimiento | `POST /api/sesion/renovar` |
| 404 | cualquier ruta desconocida | pública | — |

El servidor entrega `index.html` para cualquier ruta de página desconocida (decisión D-1, opción A, en `backend/src/ariadna/api/estaticos.py`); el 404 de la aplicación lo pinta el frontend. Solo `assets/*` o una ruta con punto en el último segmento dan 404 del servidor.

**Iconos:** no se agregaron símbolos nuevos en esta etapa; los pendientes de aprobación siguen siendo los 12 de §6 (`src/icons/simbolos-pendientes.ts`).
