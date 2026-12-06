# frontend-v1
**Estado:** T1 a T9 hechas; pendiente la revisión de Keff (implementación autorizada de corrido, ver L6) · **Fecha:** 2026-12-06
Objetivo: construir el frontend web de Ariadna (aprobación de la mesa y estados del chat) a partir de los tableros del canvas, con datos simulados. Rama: `odd/frontend-v1` (parte de `main`, sin commits ajenos) · Marco: ODD · Entrega: `ask-on-risk`, sin push · Ejecutor de pruebas: Playwright (`npx playwright test` desde `frontend/`; también corre la lógica pura y axe-core).
Relacionado: `odd/tasks/frontend-prototipo.md` (especificación previa; ver L3). Los documentos del frontend viven en `frontend/docs/` (ver L2).

## Specs
Las citas son literales del encargo (L1). El número entre paréntesis es la sección del encargo. Lo que no tiene cita va marcado «supuesto».

- **S1 Alcance (§1).** «Construye el frontend web de Ariadna ("Tu guía para solicitudes de TI"), el compañero de mesa de ayuda de TI sobre BMC Remedy, a partir de las pantallas diseñadas en el canvas.» · «No inventes pantallas, textos ni colores. Si algo no está en el canvas, déjalo anotado en docs/preguntas-abiertas.md y sigue con lo demás.»
- **S2 Inventario primero (§2).** «Primer paso obligatorio: lee todos los tableros y el índice, y escribe docs/inventario.md con una fila por pantalla (archivo, ruta propuesta, estados, componentes que usa). No programes antes de terminar el inventario.»
- **S3 Stack (§3).** «Vite + TypeScript, sin librería de UI. CSS plano con los tokens del sistema, sin Tailwind.» · «Pruebas: Playwright para flujos y axe-core para accesibilidad.» · «Iconos: Lucide en contorno, como sprite SVG en línea (<use href="#i-nombre">).» · «Capa de datos con interfaces TypeScript y un cliente simulado (fixtures/) detrás de una interfaz Api. Cuando exista Spring Boot, solo cambia la implementación.»
- **S4 Pantallas y rutas (§4).** `/mesa/solicitudes` (A1), `/mesa/solicitudes/:id` (A2, ventana modal sobre la lista, con la confirmación de rechazo dentro de la misma ventana), `/mesa/solicitudes/:id/resultado` (A3, cuatro estados: «Aprobada, Rechazada, Llegó tarde, Ya decidida»), `/chat/:hilo` («17 situaciones» más «dos compactas»), A2-Usuario («el usuario pulsa el texto "Abrir borrador" y ve la misma ventana del borrador, solo lectura, con "Esperando a la mesa de TI" y un único botón "Cerrar"»), B-Composer («6 estados», claro y oscuro) y B-ProcesandoOscuro.
- **S5 Componentes (§5).** «Cada componente: un módulo, sus estados documentados y una prueba de accesibilidad. Usa las clases de bundle.css tal cual; no dupliques estilos del sistema.»
- **S6 Sistema de diseño (§6).** «Solo tokens: --space-*, --radius-*, --color-*, --status-*, --size-*. Cero colores, tamaños o sombras escritos a mano.» · «Diseño plano: --shadow-e1 solo en superposiciones (modal, tooltip, menú). El campo de mensaje no lleva sombra.» · «Todo objetivo interactivo mide al menos 44 px (--size-control). Texto mínimo 14 px.» · «Un solo botón primario por vista. Una sola tarjeta invertida por vista.» · «El estado nunca va solo en color: siempre icono + texto.» · «Un control deshabilitado usa aria-disabled="true" y muestra el motivo en un tooltip visible.» · «Evita ventanas modales anidadas: la confirmación de rechazo va dentro de la misma ventana.» · «Tema claro por defecto (data-theme="azul"). El oscuro se implementa con oscuro.css, pero déjalo detrás de un interruptor y márcalo como pendiente de aprobación.»
- **S7 Reglas de la mesa (§7).** «La lista se ordena por quién vence antes.» · «Regla de color del SLA: error si queda menos de 1 h o ya venció; advertencia si queda menos de 4 h; neutro en el resto.» · «Aprobar y Rechazar son las únicas decisiones. No hay campo de motivo de rechazo. Cerrar la ventana no decide nada.» · «¿Rechazar esta solicitud?» con «Volver al borrador» y «Rechazar solicitud». · «Tu decisión llegó tarde» · «Esta solicitud ya tiene una decisión» · «Nadie decide dos veces.» · «No muestres indicador de "otra persona está viendo esto".» · «El folio nace solo al aprobar (formato ALFA-TI-2026-000123). Mientras está en revisión se muestra "Referencia provisional" (PROV-0039).»
- **S8 Reglas del chat (§7).** «Copia los textos de cada situación literalmente desde los tableros. No los reescribas.» · «Emergencia y escalamiento usan un aviso fijo (sticky), role="alert", que el usuario no puede ocultar. La emergencia muestra siempre el 911 y la extensión 5100.» · «Los mensajes de Ariadna tienen un máximo de 80 palabras y una sola pregunta.» · «Una pastilla de opción, al pulsarla, se envía igual que un mensaje escrito.» · «No existe el estado "Reasignada a otra área".» · «Cuando el hilo está cerrado, el campo queda deshabilitado y dice "Esta solicitud está cerrada."»
- **S9 Campo de mensaje (§7).** «Enter envía; Mayús + Enter agrega una línea. No se muestra pista de teclado.» · «El botón de enviar está deshabilitado (con motivo) si el campo está vacío. Mientras Ariadna trabaja pasa a "Detener" (Esc).» · «"Adjuntar captura": PNG o JPG, hasta 5 MB.» · «"Ocultar chat" / "Mostrar chat": pliega el hilo para ver solo el formulario. Este comportamiento es una suposición: confírmalo antes de implementarlo a fondo.» · «A ≤767 px las pastillas pasan a solo icono con tooltip.»
- **S10 Accesibilidad (§8).** «WCAG 2.2 AA como mínimo.» · «La ventana modal atrapa el foco, cierra con Esc sin decidir, devuelve el foco al elemento que la abrió y marca el fondo como inerte.» · «Debe funcionar con zoom del navegador hasta 400 % y a 1920 px con zoom de 175 %: sin scroll horizontal, sin texto cortado, con el layout responsivo del sistema.» · «Contraste: texto 4.5:1, bordes de control y foco 3:1, en claro y en oscuro.»
- **S11 Datos y contrato (§9).** «Define en src/domain/ los tipos: Solicitud, Borrador (con marcas), Decisión, Hilo, Mensaje, EstadoDeHilo, Resultado.» · «Escribe docs/api-contract.md con los endpoints que el frontend necesita (...). El backend probable es Spring Boot; no lo implementes ni asumas su forma, solo documenta lo que el frontend espera.» · «El chip "Datos de ejemplo" es solo del diseño: no va en producción.»
- **S12 Aceptación (§11).** «Cada pantalla y estado del canvas existe y coincide con su tablero en 1440, 1100, 1024 y 390 px.» · «No queda ningún valor de estilo fuera de los tokens (verifícalo con una búsqueda automática).» · «axe-core sin violaciones graves; el recorrido completo de A y de B se puede hacer solo con teclado.» · «Los textos del chat coinciden carácter por carácter con los tableros.»
- **S13 Prohibido (§12).** «No agregues campos, estados, pantallas ni textos que no estén en el canvas.» · «No añadas campo de motivo de rechazo, indicador de presencia ni estado "Reasignada".» · «No edites ds/ticketguia/. Si falta algo, anótalo.» · «No ocultes el aviso de emergencia ni el de escalamiento.»
- **S14 Reglas del repo (CLAUDE.md, no del encargo).** El modelo propone, nunca asigna prioridad ni modo de registro (BR-3, BR-5); sin aprobación no hay folio (BR-11, D-03); solo datos sintéticos (BR-12); el texto del usuario no va a `localStorage` ni a trazas (frontend-prototipo S9). Prueba que falla primero. Sin dependencias fuera de las que autoriza la tarea.

## Tareas
Ruta de todas: inline (cadena dependiente, sin razón de escritor delegado). Tamaño: grande (no se reanuda desde `git diff` y depende de tableros que faltan). Regla del repo: una etapa a la vez; al cerrar cada una se detiene y se espera el OK de Keff.

- [x] T1 · S1, S2 · Etapa 1: inventario (`frontend/docs/inventario.md`, 32 tableros) y preguntas abiertas (`frontend/docs/preguntas-abiertas.md`). Evidencia: commits `docs(frontend): inventario de tableros y preguntas abiertas (etapa 1)` y el que lo completa con A (ver `git log`).
- [x] T2 · S3, S6, S10 · Etapa 2: proyecto base (`frontend/`), tokens, fuentes, sprite de iconos (reconstruido, ver Q-07), utilidades de accesibilidad. Evidencia: commits `chore(frontend): andamiaje…`, `feat(frontend): dominio…`, `feat(frontend): interfaz Api…` y `feat(frontend): nucleo…`.
- [x] T3 · S5 · Etapa 3: componentes del punto 5, cada uno con su prueba. Evidencia: los 20 componentes de `frontend/src/components/` se muestran en cada uno de sus estados en la galería `/dev/galeria` (solo desarrollo) y cada sección pasa axe en claro y en oscuro (`e2e/flujos/galeria.spec.ts`); además se ejercen en los flujos. Commits `c35b055` y `7886d74`.
- [x] T4 · S4, S7 · Etapa 4: A1, A2 (con rechazo) y A3. Evidencia: `e2e/flujos/mesa.spec.ts`; commit `8050cad`.
- [x] T5 · S8, S9 · Etapa 5: chat, 17 situaciones como máquina de estados del hilo (Q-02: se usan los datos del canvas y se avisa). Evidencia: `e2e/flujos/chat.spec.ts`, `textos-literales.spec.ts` (32/32 tableros); commits `8050cad`, `2484617`.
- [x] T6 · S4 · Etapa 6: vista del usuario del borrador («Abrir borrador», tablero A2-Usuario). Evidencia: prueba «Abrir borrador» en `chat.spec.ts` y comparación visual de A2-Usuario (1,46 %).
- [x] T7 · S6 · Etapa 7: tema oscuro tras el interruptor (sin interfaz nueva: `?modo=oscuro`, Q-17). Evidencia: axe en oscuro en todas las pantallas y comparación con `B-ProcesandoOscuro` (1,32 %).
- [x] T8 · S12 · Etapa 8: Playwright, axe-core, capturas comparadas. Evidencia: 279 pruebas verdes (`npx playwright test`), `tsc` limpio y `npm run build` correcto; commits `2484617` y siguientes.
- [x] T9 · S1 · Etapa 9: `preguntas-abiertas.md` completo (Q-01 a Q-30) y `frontend/docs/api-contract.md`. Commit `5e1583c`.

## Condiciones de parada (L6: «no pares hasta encontrar una excepción»)
Se trabaja de corrido por las etapas T2 a T9. Se detiene y se pregunta a Keff solo ante:
1. Un caso SDD: `api-contract.md` o el cliente simulado empiezan a definir semántica de aprobación, vencimiento o folio.
2. Una dependencia fuera de las cuatro autorizadas (Vite, TypeScript, Playwright, axe-core; ver L2). `@playwright/test` cuenta como Playwright; `@axe-core/playwright` no cuenta como `axe-core`.
3. Una prueba que contradice la spec, el SRS o una decisión (regla del repo: no se cambia la prueba para que pase).
4. Cualquier aviso de consentimiento o revisión nativa (se relaya sin cambios).
Fuera de estos casos, un conflicto del diseño con el SRS se registra en `preguntas-abiertas.md` y se sigue con el supuesto escrito.

## Log
- **L1 (2026-12-06, Keff, encargo original, literal; el pegado venía con la referencia `@banco-contexto/artefactos/frontend-v1.html`):**

````text
Pega este documento completo como primer mensaje en Claude Code, con el repo abierto y los archivos del canvas exportados dentro de design/canvas/.
1. Rol y objetivo
Actúa como ingeniero frontend sénior, especializado en sistemas escalables y accesibles. Construye el frontend web de Ariadna ("Tu guía para solicitudes de TI"), el compañero de mesa de ayuda de TI sobre BMC Remedy, a partir de las pantallas diseñadas en el canvas. El resultado debe verse y comportarse como el diseño, usar solo los tokens del sistema de diseño TicketGuía AI v1.5.2 y funcionar con datos simulados hasta que exista el backend.
No inventes pantallas, textos ni colores. Si algo no está en el canvas, déjalo anotado en docs/preguntas-abiertas.md y sigue con lo demás.
2. Entradas
• design/canvas/*.dc.html: un archivo por pantalla (artboard). Cada uno envuelve su contenido en <x-dc>, <helmet> y un script data-props: ignora ese envoltorio y extrae el marcado interno y los estilos de <helmet>.
• design/canvas/canvas.json: lista de pantallas, páginas y notas. Úsalo como índice.
• design/canvas/ds/ticketguia/: tokens.css, components/bundle.css y las fuentes (Figtree, IBM Plex Mono, LT Remark). Es la fuente de verdad del estilo. No lo edites.
• design/canvas/ds/ticketguia-ext/oscuro.css: extensión propuesta de tema oscuro, aún sin aprobar. Se activa con data-mode="oscuro" junto a data-theme="azul".
• Repo del sistema de diseño: OverNuke/Intel-GenAI, rama Design-system-M02-project (DESIGN.md, tokens, tablero vivo). Si lo tienes disponible, léelo antes de empezar.
Primer paso obligatorio: lee todos los tableros y el índice, y escribe docs/inventario.md con una fila por pantalla (archivo, ruta propuesta, estados, componentes que usa). No programes antes de terminar el inventario.
3. Stack (cámbialo aquí si prefieres otro)
• Vite + TypeScript, sin librería de UI. CSS plano con los tokens del sistema, sin Tailwind.
• Componentes como módulos pequeños que devuelven HTML (o Web Components), con el marcado de los tableros como punto de partida.
• Enrutado en el cliente, un módulo por pantalla.
• Capa de datos con interfaces TypeScript y un cliente simulado (fixtures/) detrás de una interfaz Api. Cuando exista Spring Boot, solo cambia la implementación.
• Pruebas: Playwright para flujos y axe-core para accesibilidad.
• Iconos: Lucide en contorno, como sprite SVG en línea (<use href="#i-nombre">). Los iconos que no estaban en el sprite del sistema (arrow-up, paperclip, eye, eye-off, square, circle-x, check, chevron-right, rotate-cw, info, file-text, tag, calendar-clock) necesitan aprobación del equipo del sistema: márcalos en el inventario.
4. Pantallas y rutas
Mesa de TI (página "Aprobación de la mesa")
• /mesa/solicitudes: A1 Lista "Solicitudes por aprobar" (Main). Estados: con datos, vacía, cargando, error al cargar, ancho medio (1024) y compacta (≤767, tarjetas en vez de tabla).
• /mesa/solicitudes/:id: A2 Detalle del borrador, como ventana modal sobre la lista (A2-Detalle, A2-Compacto). Enlazable por URL. Incluye la confirmación de rechazo dentro de la misma ventana (A2-Rechazar).
• /mesa/solicitudes/:id/resultado: A3 Resultado de la decisión (A3-Resultados). Cuatro estados: Aprobada, Rechazada, Llegó tarde, Ya decidida.
Usuario (página "Estados del chat tras enviar")
• /chat/:hilo: el chat y todos sus estados tras enviar. Son 17 situaciones (B-Procesando, B-Seguimiento, B-EnRevision, B-Aprobada, B-Rechazada, B-Sin24h, B-Emergencia, B-Escalamiento, B-Critica, B-Agotadas, B-Persona, B-Confidencial, B-FallaModelo, B-AreaDistinta, B-FueraAlcance, B-Bloqueado, B-HiloCerrado) más dos compactas (B-EmergenciaCompacto, B-AprobadaCompacto).
• Borrador en el chat, vista del usuario (A2-Usuario): el usuario pulsa el texto "Abrir borrador" y ve la misma ventana del borrador, solo lectura, con "Esperando a la mesa de TI" y un único botón "Cerrar".
• B-Composer: especificación del campo de mensaje, claro y oscuro, con 6 estados.
• B-ProcesandoOscuro: ejemplo de pantalla completa en tema oscuro.
5. Componentes a extraer (una sola vez, reutilizados)
Botón (primary, secondary, ghost, icon-btn), pastilla de estado con tono, SLA, chip, etiqueta del asistente, tarjeta, tabla ordenable, fila de datos (rail-rows), campo con etiqueta, mensaje de chat (usuario y Ariadna), tarjeta de estado (Referencia provisional / Folio), aviso fijo (emergencia y escalamiento), opciones de respuesta (pastillas), campo de mensaje (composer), banda de tareas, ventana modal, estado vacío, alerta, tooltip, marcas de datos enmascarados.
Cada componente: un módulo, sus estados documentados y una prueba de accesibilidad. Usa las clases de bundle.css tal cual; no dupliques estilos del sistema.
6. Reglas del sistema de diseño (innegociables)
• Solo tokens: --space-*, --radius-*, --color-*, --status-*, --size-*. Cero colores, tamaños o sombras escritos a mano. Se exceptúan 0, %, fr, multiplicadores sin unidad y los breakpoints dentro de @media (1440, 1100, 767, escritos literales).
• Diseño plano: --shadow-e1 solo en superposiciones (modal, tooltip, menú). El campo de mensaje no lleva sombra.
• Todo objetivo interactivo mide al menos 44 px (--size-control). Texto mínimo 14 px.
• Un solo botón primario por vista. Una sola tarjeta invertida por vista.
• El estado nunca va solo en color: siempre icono + texto.
• Un control deshabilitado usa aria-disabled="true" y muestra el motivo en un tooltip visible.
• Evita ventanas modales anidadas: la confirmación de rechazo va dentro de la misma ventana.
• Tema claro por defecto (data-theme="azul"). El oscuro se implementa con oscuro.css, pero déjalo detrás de un interruptor y márcalo como pendiente de aprobación.
7. Reglas de producto
Mesa (A)
• La lista se ordena por quién vence antes. Columnas: Referencia, Resumen, Categoría (se oculta a ≤1100), Prioridad (ordenable), Vence en.
• Regla de color del SLA: error si queda menos de 1 h o ya venció; advertencia si queda menos de 4 h; neutro en el resto.
• Aprobar y Rechazar son las únicas decisiones. No hay campo de motivo de rechazo. Cerrar la ventana no decide nada.
• Al rechazar aparece, dentro de la ventana, "¿Rechazar esta solicitud?" con "Volver al borrador" y "Rechazar solicitud".
• Si el plazo de 24 h venció antes de decidir, el resultado es "Tu decisión llegó tarde". Si otra persona ya decidió, "Esta solicitud ya tiene una decisión", con quién y cuándo. Nadie decide dos veces.
• Los datos personales aparecen como marcas (chips): [NOMBRE], [CORREO], [TEL], [EXT], [EMPLEADO], [RFC], [CURP], [NSS], [CLABE], [TARJETA], [CLAVE]. El borrador nunca lleva los datos reales. Las etiquetas legibles de cada marca son una inferencia mía: confírmalas.
• No muestres indicador de "otra persona está viendo esto".
• El folio nace solo al aprobar (formato ALFA-TI-2026-000123). Mientras está en revisión se muestra "Referencia provisional" (PROV-0039).
Chat (B)
• Copia los textos de cada situación literalmente desde los tableros. No los reescribas.
• Emergencia y escalamiento usan un aviso fijo (sticky), role="alert", que el usuario no puede ocultar. La emergencia muestra siempre el 911 y la extensión 5100.
• Los mensajes de Ariadna tienen un máximo de 80 palabras y una sola pregunta.
• Una pastilla de opción, al pulsarla, se envía igual que un mensaje escrito.
• No existe el estado "Reasignada a otra área".
• Cuando el hilo está cerrado, el campo queda deshabilitado y dice "Esta solicitud está cerrada."
Campo de mensaje
• Enter envía; Mayús + Enter agrega una línea. No se muestra pista de teclado.
• El botón de enviar está deshabilitado (con motivo) si el campo está vacío. Mientras Ariadna trabaja pasa a "Detener" (Esc).
• "Adjuntar captura": PNG o JPG, hasta 5 MB. La captura aparece como chip con botón para quitarla.
• "Ocultar chat" / "Mostrar chat": pliega el hilo para ver solo el formulario. Este comportamiento es una suposición: confírmalo antes de implementarlo a fondo.
• Debajo de la tarjeta va la banda de tareas plegable ("Evaluando el riesgo…" → "Listo") con un <output aria-live="polite">.
• A ≤767 px las pastillas pasan a solo icono con tooltip.
8. Accesibilidad y zoom
• WCAG 2.2 AA como mínimo. Navegación completa con teclado, foco visible (--border-focus), orden de tabulación lógico.
• La ventana modal atrapa el foco, cierra con Esc sin decidir, devuelve el foco al elemento que la abrió y marca el fondo como inerte.
• Debe funcionar con zoom del navegador hasta 400 % y a 1920 px con zoom de 175 %: sin scroll horizontal, sin texto cortado, con el layout responsivo del sistema. El prototipo anterior se rompía con zoom y el nuevo no puede.
• Respeta prefers-reduced-motion (solo desvanecer) y los tokens de duración.
• Los anuncios importantes van por regiones aria-live; las alertas de emergencia por role="alert".
• Contraste: texto 4.5:1, bordes de control y foco 3:1, en claro y en oscuro.
9. Datos y contrato con el backend
• Define en src/domain/ los tipos: Solicitud, Borrador (con marcas), Decisión, Hilo, Mensaje, EstadoDeHilo, Resultado.
• Escribe docs/api-contract.md con los endpoints que el frontend necesita (listar por aprobar, leer borrador, aprobar, rechazar, leer hilo, enviar mensaje, detener, adjuntar). El backend probable es Spring Boot; no lo implementes ni asumas su forma, solo documenta lo que el frontend espera.
• fixtures/ con los datos de ejemplo del canvas (PROV-0039, ALFA-TI-2026-000123, categorías, prioridades, tiempos de SLA). El chip "Datos de ejemplo" es solo del diseño: no va en producción.
10. Orden de trabajo y entregables
1.  docs/inventario.md (paso 2).
2.  Proyecto base, tokens, fuentes, sprite de iconos, utilidades de accesibilidad.
3.  Componentes del punto 5, cada uno con su prueba.
4.  A1 con todos sus estados, luego A2 (con rechazo) y A3.
5.  Chat: mensajes, tarjetas de estado, avisos, campo de mensaje, y las 17 situaciones como estados de una máquina de estados del hilo.
6.  Vista del usuario del borrador ("Abrir borrador").
7.  Tema oscuro tras el interruptor.
8.  Pruebas de flujo (Playwright), axe-core en cada pantalla, capturas comparadas con los tableros.
9.  docs/preguntas-abiertas.md con todo lo inferido.
Trabaja por etapas y haz commits pequeños con mensajes claros. Después de cada pantalla compara la captura con su tablero y corrige las diferencias antes de seguir.
11. Criterios de aceptación
• Cada pantalla y estado del canvas existe y coincide con su tablero en 1440, 1100, 1024 y 390 px.
• No queda ningún valor de estilo fuera de los tokens (verifícalo con una búsqueda automática).
• axe-core sin violaciones graves; el recorrido completo de A y de B se puede hacer solo con teclado.
• Zoom al 400 % sin pérdida de contenido ni de función.
• Los textos del chat coinciden carácter por carácter con los tableros.
• Todo lo supuesto está en docs/preguntas-abiertas.md.
12. Lo que no debes hacer
• No agregues campos, estados, pantallas ni textos que no estén en el canvas.
• No añadas campo de motivo de rechazo, indicador de presencia ni estado "Reasignada".
• No uses sombras, colores o tamaños propios.
• No edites ds/ticketguia/. Si falta algo, anótalo.
• No ocultes el aviso de emergencia ni el de escalamiento.
````

- **L2 (2026-12-06, Claude): hallazgos de la exploración (etapa 1).**
  - **Entrada real:** `design/canvas/` no existe. Lo que hay es `banco-contexto/artefactos/frontend-v1.html` (2,7 MB, SHA-256 `eaeb30a3f683bbd082b2dc158217d17edc63ef481adaaee75516ab2a7bb2b891`, sin versionar), un bundle exportado que lleva 21 páginas comprimidas; cada una trae un tablero. Se desempaquetó en el scratchpad, sin ejecutar su código.
  - **Los 21 tableros son todos de la página B (chat).** No hay ninguno de la Mesa (A1, A2-Detalle, A2-Compacto, A2-Rechazar, A3-Resultados) ni A2-Usuario, aunque el título del bundle dice «Aprobación de la mesa y estados del chat». Tampoco hay `canvas.json`. Se inventarió lo que existe y las filas A se marcaron «sin tablero» (S1: «déjalo anotado ... y sigue con lo demás»).
  - **Ubicación de los documentos:** el encargo dice `docs/`; el repo (ADR-0002, regla 4) reserva `frontend/` para el frontend y deja la documentación general en la raíz. Se usó `frontend/docs/` (supuesto: `docs/` del encargo es relativo al proyecto frontend). Si Keff prefiere otra ruta, se mueve.
  - **Dependencias:** el encargo nombra Vite, TypeScript, Playwright y axe-core. Se toma como autorización para esas cuatro (supuesto). Cualquier otra se pregunta, como pide `CLAUDE.md`.
  - **Commits:** el encargo pide «commits pequeños». Se toma como el pedido de commits que exige `CLAUDE.md`, en esta rama y sin push. Sin líneas de coautoría (regla global de Keff).
  - **No se consultó** `OverNuke/Intel-GenAI`: es un repositorio remoto y no se autorizó la lectura. Se usó la copia local `banco-contexto/diseno-ui/ticketguia/` (v1.5.2). Se comprobó que los tokens y `bundle.css` embebidos en las 21 páginas son idénticos (normalizando espacios) a `tokens.css` y `components/bundle.css` de esa copia.
- **L3 (2026-12-06, Claude): relación con `odd/tasks/frontend-prototipo.md`.** Este encargo resuelve su D1 («datos de ejemplo», sin conexión al backend) y su D2 (stack Vite + TypeScript, Playwright, axe-core). Cubre la parte S13 de ese documento (A: aprobación de la mesa; B: estados del chat). **No cubre** el shell del Usuario (Inicio, Mis tickets, Detalle, ¿Qué necesitas?, Mi equipo), Landing ni Acceso (sus T3 y T5): siguen abiertos allí. Ese documento recibe una entrada L4 que remite a este.
- **L4 (2026-12-06, Claude): marco ODD, no SDD.** Esto es ODD porque el cliente es simulado, igual que S13 de `frontend-prototipo` («Diseñarlas es ODD; conectarlas ... sigue siendo SDD»). `api-contract.md` solo describe lo que el frontend espera; si empieza a definir semántica de aprobación, vencimiento o folio, eso pasa a SDD. La fixture que simula «nadie decide dos veces» y el vencimiento de 24 h es un doble de prueba del frontend, no una implementación de BR-11 ni de FR-25.
- **L5 (2026-12-06, Claude): diferencia con el protocolo de la herramienta.** Este documento sigue el orden de gentle-ai (cabecera, Specs, Tareas, Log al final) y no el de `odd/PLANTILLA.md` (Objetivo, Requisitos, Pasos, Cómo se comprueba, Decisiones, Evidencia), igual que `frontend-prototipo`. Manda la herramienta (`CLAUDE.md`). Las secciones de la plantilla que no caben aquí: «cómo se comprueba» está en S12 y la evidencia irá en cada tarea.
- **L6 (2026-12-06, Keff, literal):** «Voy a exportar el folder completo analiza, luego implementa no pares hasta encontrar una excepcion @banco-contexto/Ariadna-Aprobación-mesa-y-estados-chat-project\» Efecto: Q-01 resuelta (32 tableros, `canvas.json`, `ds/`); la regla «una etapa a la vez, al cerrar espera» de `CLAUDE.md` se sustituye, para este cambio, por las condiciones de parada de arriba. El bundle `frontend-v1.html` deja de ser fuente.
- **L7 (2026-12-06, Claude): Q-02 con la matriz.** La matriz de prioridad (SRS FR-14) da Alto × Alta = Crítica, así que PROV-0039 es coherente; lo que choca con el SRS es que una Crítica llegue a aprobación (FR-32, D-05). Cambiar solo la prioridad dejaría un trío incoherente: se conservan los datos del canvas, aislados en una fixture, y se avisa (Q-02).
- **Riesgo (etapa 1):** `Risk: none` (solo documentos). Etapas posteriores: dependencias (ítem 5) en T2; contrato `api-contract.md` (ítem 3) si se publica como contrato consumido por otro equipo.
- **L8 (2026-12-06, Claude): T2 a T9 ejecutadas sin parar (L6).** Ninguna condición de parada se activó: no hubo caso SDD (el simulado no implementa BR-11 ni FR-25), las dependencias son solo las cuatro autorizadas (`@types/node` se instaló por error y se desinstaló), ninguna prueba se cambió para que pasara una spec, y la evaluación nativa no pidió consentimiento (ver «Revisión nativa»). Las pruebas encontraron errores míos que se corrigieron con su prueba: una expresión regular de marcas rota por una plantilla de texto («Primera» salía «[]rimera», `mensaje.spec.ts`), `aria-sort` con valores en español (axe), `role="alert"` ignorado en alertas sin acción, el foco que no volvía al enlace al cerrar el borrador, el texto de la nota de marcas colocado dentro de la caja de Descripción, una clase `.chat` que chocaba con la del sistema de diseño y ids duplicados en la galería. Dos aserciones propias estaban mal y se corrigieron porque contradecían el estándar y no una spec: `aria-sort` y la duración con «reducir movimiento» (el sistema usa 100 ms, no 0).
- **Verificación (documentado → probado):** `npx playwright test` 279 pruebas verdes, `tsc --noEmit` limpio y `npm run build` correcto. Cubren: lógica; flujos de la mesa y del chat; axe en claro y oscuro por pantalla y estado y por componente; búsqueda automática de valores fuera de los tokens (incluye `galeria.css`); textos de **página completa** contra 32 tableros (incluye `B-Composer` y `A3-Resultados` por su sección de la galería; solo se excluyen `.sr`, lo oculto por CSS, el chip «Datos de ejemplo» y el contador de segundos, y se descuenta el «Volver» ausente de A2-Usuario, Q-30); reflujo a 320 px; teclado; compacto y los cortes de 767/768 y 1024/1100/1101 px; que la galería no entre al paquete de producción (con control negativo: forzando `DEV` sí aparece); y pruebas directas de `core/html.ts` con una mutación que se detecta. Comparación visual desde `file://` al tamaño de cada artboard: 0,00–0,02 % en 24 de 30 y como máximo 1,92 %; límite 2 %. **Límites declarados (Q-25):** el comparador ignora diferencias por canal de 40/255 o menos (no ve bajo contraste); `B-Composer` y `A3-Resultados` se comparan por texto, no por píxeles; no se probó con un lector de pantalla real ni con el zoom 400 % de un navegador real (se prueba el reflujo a 320 px, su equivalente).
- **Risk (por unidad):** T2 `bc772cc`: **item 5** (dependencias): cuatro `devDependencies` autorizadas por Keff en L2, sin dependencias de ejecución (`package.json` lo muestra). `core/html.ts` (c35b055): **item 2** por naturaleza (es la protección de BR-10); es código nuevo, con pruebas directas y de punta a punta y una mutación detectada. Las demás unidades: `Risk: none` (código nuevo y aislado, sin datos persistentes ni contratos consumidos). **No se lanzó un verificador independiente** para esos dos ítems: la herramienta de agentes solo se usa si Keff lo pide; en su lugar se comprobó la lista de dependencias y se probó la protección con mutación. Queda a decisión de Keff pedir esa verificación.
- **Revisión nativa (RDD activado, global):** `gentle-ai review assess` sobre la rama completa (base `main`, solo lo commiteado, sin la carpeta `.vscode/` ajena) dio **riesgo alto** por una señal `process_boundary` en `e2e/node-min.d.ts`: una declaración de `execSync` que añadí para compilar producción desde una prueba. La cambié por la API de Vite en proceso y la señal desapareció; con eso la evaluación da **riesgo medio y `review_due: false` (`under_budget`)** para la rama completa y para cada frontera de commit probada. No se inició ningún ciclo de revisión ni hubo envoltura de consentimiento. Nota de proceso: debí evaluar cada unidad al cerrarla; la herramienta mide de la base a HEAD, por eso se evaluaron fronteras sucesivas. Una revisión que Keff quiera pedir aparte queda abierta.
- **Pendiente para Keff:** decidir Q-02 (Crítica en aprobación), Q-03 (chip «Datos de ejemplo»), Q-04 (backend), Q-07/Q-08/Q-12 (aprobación de iconos, tamaños y `oscuro.css` por el equipo del sistema de diseño), Q-15 (versionar o no el bundle), Q-29 (destino de «Volver») y Q-30 (A2-Usuario sin «Volver»). Los commits están en `odd/frontend-v1`, sin push.
- **Siguiente paso:** revisión de Keff.
