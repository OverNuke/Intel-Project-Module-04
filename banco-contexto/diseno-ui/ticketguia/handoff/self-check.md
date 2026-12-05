# Self-check v1.3 (final) + v1.4 addendum

Automated run (Playwright, Chromium) against `handoff/design-system.html`, build-time scans of the authored CSS and templates, and the contrast script on `tokens.json`. 16 of 16 pass.

| Check | Result | Evidence |
|---|---|---|
| Contraste de cada par en cada tema (AA) | PASS | 99 pares en 3 temas; 0 fallan. |
| Ruta de teclado: shell, disparadores, chat, islas, Esc, Volver | PASS | Tab hasta «Nuevo ticket»: sí · Enter abre el chat y enfoca su título: sí · Shift+Tab llega a «Volver»: sí · Foco en la última isla la expande: sí · Pasar a otra isla pliega la anterior y abre la nueva: sí · Esc pliega y deja el foco en la isla: sí · Escribir y Enter avanza el guion (turno 1 con opciones): sí · Opciones con teclado completan el turno 3: sí · «Volver» restaura el shell y devuelve el foco al disparador: sí · Ícono de ayuda abre el chat con «Veo el ticket INC0001038…»: sí · Catálogo abre el chat con «Elegiste «Red e internet»»: sí · Foco visible: sí |
| Sin scroll horizontal a 1920, 1440 y 1366 | PASS | Docs y composiciones a–f sin scroll lateral a 1920, 1440 y 1366. |
| Zoom 200 % y 400 % sin pérdida ni scroll lateral (1.4.10) | PASS | A 200 % (640 px) y 400 % (320 px): sin scroll lateral en docs ni en a–f; las tablas se desplazan dentro de su contenedor; las islas se ocultan bajo 768 px y el chat toma todo el ancho. |
| Ningún ícono mayor de 24 px | PASS | Docs y a–f: ningún icono visible supera 24 px; todos con geometría Lucide. |
| Sin valores crudos fuera de los tokens | PASS | 0 hex, rgb() o px fuera del bloque de tokens (CSS y estilos en línea); exentos: literales de breakpoint en @media y geometría calculada en tiempo de ejecución. |
| Sin entrada al chat fuera de los tres disparadores | PASS | Solo data-chat-trigger new/ticket/catalog abren el chat; riel, mosaicos, barra superior, carpeta Mi equipo y pestañas no lo abren; sin botón flotante ni panel fijo. Conteos: {'a': {'new': 1, 'ticket': 3, 'catalog': 6}, 'b': {'new': 1, 'ticket': 8}, 'c': {'new': 1}, 'd1': {'ticket': 1}, 'd2': {'ticket': 1}} |
| Máximo una tarjeta invertida por vista | PASS | Docs, a–f: como máximo una tarjeta invertida visible por vista (Ahorro estimado en c y en docs; ninguna en las demás). |
| Sin fotos ni ilustraciones | PASS | 0 imágenes, fotos o fondos con url(); solo fuentes embebidas. |
| Movimiento dentro de presupuesto; reducido respetado | PASS | Micro 120–200 ms; chat 320 / 280 ms; escalonado 40 ms; reducido 100 ms solo fundido. Medido: abrir chat ≤ 320 ms, Volver ≤ 280 ms, isla ≤ 180 ms; con movimiento reducido 3 animaciones, todas fundidos ≤ 100 ms sin transformación. |
| El stepper nunca depende solo del color | PASS | 40 pasos con ícono y texto (visible o para lector de pantalla). |
| Estados con ícono + texto | PASS | 35 píldoras de estado con ícono + texto. |
| Cada campo llenado por el chat lleva etiqueta y es editable | PASS | Resumen y Descripción llevan «Lo llenó el asistente» y se editan; Descripción = «No puedo imprimir / Desde: hoy / Sin mensaje en pantalla»; Impacto, Urgencia, Activo y Adjuntos muestran «Por completar» (11). Stepper tras el turno 3: ['done', 'current']. |
| El asistente nunca envía; solo el usuario | PASS | Tras el guion completo el asistente no envía («Enviar solicitud» sigue deshabilitado). Al elegir Impacto y Urgencia el usuario puede enviar ( Prioridad estimada: Alta; pasos ['done', 'done', 'skipped', 'current', 'upcoming']); al pulsarlo: paso 5 completado, panel de solo lectura y confirmación. |
| El seguimiento no contiene lista de tickets | PASS | Sección de seguimiento: las cinco métricas, ningún ID de ticket ni tabla de tickets; visible solo con rol Supervisor. |
| Panel de isla alineado, superpuesto, sin tooltip | PASS | Borde superior del panel = borde de su isla (Δ 0.0 px); el chat conserva su ancho (676 px); aria-expanded/aria-controls y región etiquetada; sin tooltip; velo visible; hover abre tras la intención (80 ms: false, 330 ms: true) y se pliega al salir (false). |

## Contrast, every pair in every theme

| Theme | Foreground | Background | Ratio | Needed | Result |
|---|---|---|---|---|---|
| grayscale | `color-ink` | `color-canvas` | 16.12:1 | 4.5:1 | PASS |
| grayscale | `color-ink` | `color-surface` | 17.72:1 | 4.5:1 | PASS |
| grayscale | `color-ink` | `color-container` | 14.88:1 | 4.5:1 | PASS |
| grayscale | `color-ink` | `color-field` | 16.12:1 | 4.5:1 | PASS |
| grayscale | `color-muted` | `color-surface` | 7.37:1 | 4.5:1 | PASS |
| grayscale | `color-muted` | `color-canvas` | 6.70:1 | 4.5:1 | PASS |
| grayscale | `color-muted` | `color-container` | 6.19:1 | 4.5:1 | PASS |
| grayscale | `color-muted` | `color-field` | 6.70:1 | 4.5:1 | PASS |
| grayscale | `color-on-accent` | `color-accent` | 16.97:1 | 4.5:1 | PASS |
| grayscale | `color-on-accent` | `color-accent-hover` | 10.44:1 | 4.5:1 | PASS |
| grayscale | `color-accent-text` | `color-surface` | 16.97:1 | 4.5:1 | PASS |
| grayscale | `color-accent-text` | `color-canvas` | 15.44:1 | 4.5:1 | PASS |
| grayscale | `color-accent-text` | `color-accent-tint` | 14.51:1 | 4.5:1 | PASS |
| grayscale | `color-accent-text` | `color-field` | 15.44:1 | 4.5:1 | PASS |
| grayscale | `color-ink` | `color-accent-tint` | 15.15:1 | 4.5:1 | PASS |
| grayscale | `color-accent` | `color-surface` | 16.97:1 | 3:1 | PASS |
| grayscale | `color-accent` | `color-container` | 14.25:1 | 3:1 | PASS |
| grayscale | `color-on-inverted` | `color-inverted` | 16.97:1 | 4.5:1 | PASS |
| grayscale | `color-on-inverted-muted` | `color-inverted` | 8.25:1 | 4.5:1 | PASS |
| grayscale | `color-border-control` | `color-surface` | 3.37:1 | 3:1 | PASS |
| grayscale | `color-border-control` | `color-field` | 3.07:1 | 3:1 | PASS |
| grayscale | `color-chart-muted` | `color-surface` | 3.37:1 | 3:1 | PASS |
| grayscale | `status-error-text` | `status-error-tint` | 5.75:1 | 4.5:1 | PASS |
| grayscale | `status-error-text` | `color-surface` | 6.57:1 | 4.5:1 | PASS |
| grayscale | `status-warning-text` | `status-warning-tint` | 5.79:1 | 4.5:1 | PASS |
| grayscale | `status-warning-text` | `color-surface` | 6.33:1 | 4.5:1 | PASS |
| grayscale | `status-info-text` | `status-info-tint` | 6.07:1 | 4.5:1 | PASS |
| grayscale | `status-info-text` | `color-surface` | 6.85:1 | 4.5:1 | PASS |
| grayscale | `status-success-text` | `status-success-tint` | 5.28:1 | 4.5:1 | PASS |
| grayscale | `status-success-text` | `color-surface` | 5.87:1 | 4.5:1 | PASS |
| grayscale | `status-neutral-text` | `status-neutral-tint` | 7.16:1 | 4.5:1 | PASS |
| grayscale | `status-neutral-text` | `color-surface` | 8.22:1 | 4.5:1 | PASS |
| grayscale | `color-muted` | `status-neutral-tint` | 6.41:1 | 4.5:1 | PASS |
| azul | `color-ink` | `color-canvas` | 16.12:1 | 4.5:1 | PASS |
| azul | `color-ink` | `color-surface` | 17.72:1 | 4.5:1 | PASS |
| azul | `color-ink` | `color-container` | 14.88:1 | 4.5:1 | PASS |
| azul | `color-ink` | `color-field` | 16.12:1 | 4.5:1 | PASS |
| azul | `color-muted` | `color-surface` | 7.37:1 | 4.5:1 | PASS |
| azul | `color-muted` | `color-canvas` | 6.70:1 | 4.5:1 | PASS |
| azul | `color-muted` | `color-container` | 6.19:1 | 4.5:1 | PASS |
| azul | `color-muted` | `color-field` | 6.70:1 | 4.5:1 | PASS |
| azul | `color-on-accent` | `color-accent` | 7.17:1 | 4.5:1 | PASS |
| azul | `color-on-accent` | `color-accent-hover` | 8.84:1 | 4.5:1 | PASS |
| azul | `color-accent-text` | `color-surface` | 8.84:1 | 4.5:1 | PASS |
| azul | `color-accent-text` | `color-canvas` | 8.04:1 | 4.5:1 | PASS |
| azul | `color-accent-text` | `color-accent-tint` | 7.73:1 | 4.5:1 | PASS |
| azul | `color-accent-text` | `color-field` | 8.04:1 | 4.5:1 | PASS |
| azul | `color-ink` | `color-accent-tint` | 15.49:1 | 4.5:1 | PASS |
| azul | `color-accent` | `color-surface` | 7.17:1 | 3:1 | PASS |
| azul | `color-accent` | `color-container` | 6.02:1 | 3:1 | PASS |
| azul | `color-on-inverted` | `color-inverted` | 16.97:1 | 4.5:1 | PASS |
| azul | `color-on-inverted-muted` | `color-inverted` | 8.25:1 | 4.5:1 | PASS |
| azul | `color-border-control` | `color-surface` | 3.37:1 | 3:1 | PASS |
| azul | `color-border-control` | `color-field` | 3.07:1 | 3:1 | PASS |
| azul | `color-chart-muted` | `color-surface` | 3.37:1 | 3:1 | PASS |
| azul | `status-error-text` | `status-error-tint` | 5.75:1 | 4.5:1 | PASS |
| azul | `status-error-text` | `color-surface` | 6.57:1 | 4.5:1 | PASS |
| azul | `status-warning-text` | `status-warning-tint` | 5.79:1 | 4.5:1 | PASS |
| azul | `status-warning-text` | `color-surface` | 6.33:1 | 4.5:1 | PASS |
| azul | `status-info-text` | `status-info-tint` | 6.07:1 | 4.5:1 | PASS |
| azul | `status-info-text` | `color-surface` | 6.85:1 | 4.5:1 | PASS |
| azul | `status-success-text` | `status-success-tint` | 5.28:1 | 4.5:1 | PASS |
| azul | `status-success-text` | `color-surface` | 5.87:1 | 4.5:1 | PASS |
| azul | `status-neutral-text` | `status-neutral-tint` | 7.16:1 | 4.5:1 | PASS |
| azul | `status-neutral-text` | `color-surface` | 8.22:1 | 4.5:1 | PASS |
| azul | `color-muted` | `status-neutral-tint` | 6.41:1 | 4.5:1 | PASS |
| verde | `color-ink` | `color-canvas` | 16.12:1 | 4.5:1 | PASS |
| verde | `color-ink` | `color-surface` | 17.72:1 | 4.5:1 | PASS |
| verde | `color-ink` | `color-container` | 14.88:1 | 4.5:1 | PASS |
| verde | `color-ink` | `color-field` | 16.12:1 | 4.5:1 | PASS |
| verde | `color-muted` | `color-surface` | 7.37:1 | 4.5:1 | PASS |
| verde | `color-muted` | `color-canvas` | 6.70:1 | 4.5:1 | PASS |
| verde | `color-muted` | `color-container` | 6.19:1 | 4.5:1 | PASS |
| verde | `color-muted` | `color-field` | 6.70:1 | 4.5:1 | PASS |
| verde | `color-on-accent` | `color-accent` | 6.65:1 | 4.5:1 | PASS |
| verde | `color-on-accent` | `color-accent-hover` | 8.20:1 | 4.5:1 | PASS |
| verde | `color-accent-text` | `color-surface` | 8.20:1 | 4.5:1 | PASS |
| verde | `color-accent-text` | `color-canvas` | 7.46:1 | 4.5:1 | PASS |
| verde | `color-accent-text` | `color-accent-tint` | 7.22:1 | 4.5:1 | PASS |
| verde | `color-accent-text` | `color-field` | 7.46:1 | 4.5:1 | PASS |
| verde | `color-ink` | `color-accent-tint` | 15.60:1 | 4.5:1 | PASS |
| verde | `color-accent` | `color-surface` | 6.65:1 | 3:1 | PASS |
| verde | `color-accent` | `color-container` | 5.59:1 | 3:1 | PASS |
| verde | `color-on-inverted` | `color-inverted` | 16.97:1 | 4.5:1 | PASS |
| verde | `color-on-inverted-muted` | `color-inverted` | 8.25:1 | 4.5:1 | PASS |
| verde | `color-border-control` | `color-surface` | 3.37:1 | 3:1 | PASS |
| verde | `color-border-control` | `color-field` | 3.07:1 | 3:1 | PASS |
| verde | `color-chart-muted` | `color-surface` | 3.37:1 | 3:1 | PASS |
| verde | `status-error-text` | `status-error-tint` | 5.75:1 | 4.5:1 | PASS |
| verde | `status-error-text` | `color-surface` | 6.57:1 | 4.5:1 | PASS |
| verde | `status-warning-text` | `status-warning-tint` | 5.79:1 | 4.5:1 | PASS |
| verde | `status-warning-text` | `color-surface` | 6.33:1 | 4.5:1 | PASS |
| verde | `status-info-text` | `status-info-tint` | 6.07:1 | 4.5:1 | PASS |
| verde | `status-info-text` | `color-surface` | 6.85:1 | 4.5:1 | PASS |
| verde | `status-success-text` | `status-success-tint` | 5.28:1 | 4.5:1 | PASS |
| verde | `status-success-text` | `color-surface` | 5.87:1 | 4.5:1 | PASS |
| verde | `status-neutral-text` | `status-neutral-tint` | 7.16:1 | 4.5:1 | PASS |
| verde | `status-neutral-text` | `color-surface` | 8.22:1 | 4.5:1 | PASS |
| verde | `color-muted` | `status-neutral-tint` | 6.41:1 | 4.5:1 | PASS |

## v1.4 addendum (access and TI ticket tracker)

Local render of the seven new component previews (Chromium, v1.3 tokens + v1.4 bundle.css) at 960 and 400 px wide.

| Check | Result | Evidence |
|---|---|---|
| No horizontal scroll | PASS | All 7 previews at 960 and 400 px; the ticket table scrolls inside its container |
| No icon larger than 24 px | PASS | Largest 24 px (AccessState, SessionDialog) |
| Targets at least 44 px | PASS | Every button, link and input in the previews |
| Contrast | PASS | New components reuse existing pairs only (status text on tint, ink on surface, on-inverted on inverted); no new tokens |
| Status as icon + text | PASS | Alerts and pills carry an icon and text |
| Not run | — | The canvas mockup screens (Entrar, SSO, Restablecer, states, Seguimiento de tickets, Seguimiento del agente) were not run through Playwright; check them with Play on the canvas |
