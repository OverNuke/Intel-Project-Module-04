# frontend-prototipo
**Estado:** propuesta (solo diseño; sin código; falta el OK de Keff) · **Fecha:** 2026-12-05
Objetivo: especificar la primera versión (v1) del frontend de Ariadna. Entrada: `banco-contexto/diseno-ui/` (sistema de diseño v1.5.2 y prototipo v1.5, copiados el 2026-12-05). Manda el SRS: donde el diseño choca con él se avisa y no se resuelve en silencio (`banco-contexto/diseno-ui/README.md`).
Rama: `feat/frontend-diseno` · Marco: ODD · Ejecutor de pruebas: ninguno todavía (no hay stack elegido).
Calendario: el frontend no aparece entre los cambios ordenados del registro de decisiones v1.3 (§4); no se asume parte de la entrega del 7-dic.

## Estado de cada pieza (a la fecha)
| Pieza | Estado | Evidencia |
| --- | --- | --- |
| Sistema de diseño y prototipo | **Diseñado** (copia de referencia, no es código de producto) | `banco-contexto/diseno-ui/README.md` |
| Casos de uso del backend (`enviar_mensaje`, `decidir_aprobacion`, `ver_estado`, `expirar_pendientes`) | **Implementado** | `backend/src/ariadna/aplicacion/` |
| Entrada HTTP del backend | **No existe**: no hay `backend/src/ariadna/entradas/` y `backend/pyproject.toml` solo declara `fastmcp` (sin FastAPI) | `ls` y `grep` del 2026-12-05 |
| Regla de separación | **Documentado**: `frontend/` habla con el backend solo por HTTP; no importa Python ni abre la base | `diseno/adr/ADR-0002-estructura.md`, regla 4 |

## Specs
Cada spec cita su fuente. Lo que no tiene fuente va marcado «supuesto».

- **S1 Alcance de la v1 (supuesto, a confirmar con Keff).** Rol **Usuario**, más la pantalla de aprobación del agente de la mesa (S13), con datos de ejemplo: Landing, Inicia sesión, Sesión cerrada, Inicio, Mis tickets, Detalle del ticket, ¿Qué necesitas?, Mi equipo, Conversación con Ariadna y Solicitud enviada. Fuera de la v1: «Elige tu cuenta» y «Sin acceso» (exigen roles), TI (seguimiento, registro, cierre, correo de aviso) y Supervisor (seguimiento del agente). Fuente: Mapa de páginas (`prototipo/Mapa.dc.html`, P1, A1, U1–U7 «Construido») y `Paginas.dc.html`.
- **S2 Sistema de diseño tal cual.** «Follow literally. Use token names only.» (`ticketguia/README.md`). Tokens de `tokens.css`, fuentes locales (Figtree, LT Remark, IBM Plex Mono), solo tema claro con `data-theme="grayscale | azul | verde"`. Sin fotos ni ilustraciones en el shell, el chat ni el acceso; la Landing puede llevar marcadores de imagen rotulados «pendiente» (DESIGN decisión 8). `bundle.css` v1.2 mapea `--text-metric-family` a display: se sobrescribe con `font-ui` (DESIGN §3).
- **S3 Una sola acción primaria por vista.** «Nuevo ticket» en el shell, «Enviar solicitud» en el chat, «Ver mis tickets» en el estado enviado (DESIGN §4). El estado nunca va solo con color: icono más texto (decisión 10).
- **S4 Tres entradas al chat.** Solo `new` («Nuevo ticket»), `ticket` (icono de ayuda en una tarjeta, fila o registro) y `catalog` (un elemento del catálogo), marcadas `data-chat-trigger`. Ninguna otra (decisión 2). Con el chat abierto, las secciones del shell pasan a islas y «Volver» siempre es visible (decisiones 3 y 4).
- **S5 Cada mensaje cuenta igual.** Un mensaje escrito y una pastilla de opción se envían por el mismo camino, porque BR-13 y BR-18 se evalúan en **cada** mensaje del hilo (SRS BR-18; `enviar_mensaje.py`). Una pastilla no es un atajo que se salte esa evaluación. Una pregunta por mensaje y máximo 80 palabras (SRS FR-24); el tope de preguntas lo fija la configuración (`sdd/cambios/005-preguntas-configurables/`), no el frontend.
- **S6 Los seis resultados tienen pantalla.** El prototipo solo modela el resultado 1 (SRS §1.1). La v1 muestra además emergencia, escalamiento, transferencia, fuera de alcance, área distinta de TI y bloqueo del Guardian, **con el texto fijo del SRS, literal** (§2.3, §2.4 y los mensajes de §3.2). Ejemplos literales:
  - Emergencia: «Esto parece una emergencia. Si hay alguien en peligro, llama ahora al 911 y a la ext. {numero_interno}. Ariadna no atiende emergencias; ya avisé a una persona.»
  - Escalamiento: «Tu caso describe {tipo}, así que lo pasé de inmediato a {contacto}. Una persona te contactará. Por favor no compartas datos personales ni confidenciales por este canal.»
  - Espera de aprobación (`mensajes.espera_aprobacion`): «Tu solicitud está completa. Un agente de TI la revisará y te aviso el resultado.»
  - Rechazada, sin respuesta en 24 h, preguntas agotadas, falla del modelo, prioridad crítica, información confidencial: SRS §2.3 y §2.4.
  Emergencia y escalamiento no se pueden ocultar, acortar ni quitar (SRS BR-15; regla 5 de `CLAUDE.md`).
- **S7 Referencia provisional; el folio nace solo al aprobar (decisión de Keff, 2026-12-05, L2).** La persona envía el borrador **a aprobación**. Mientras la mesa decide, la vista muestra una «Referencia provisional» y dice que la solicitud está en revisión; no la llama folio ni «Número». Si la mesa rechaza o el plazo vence, la referencia se libera. El folio aparece solo al aprobar, con el mensaje de aprobado del SRS §2.3 y el formato de BR-6 (`{EMPRESA}-{MESA}-{AAAA}-{NNNNNN}`). Fuente: SRS BR-6, BR-11, D-03; regla 4 de `CLAUDE.md`. Ver conflicto C1.
- **S8 El asistente no envía.** Los campos que llena el asistente llevan «Lo llenó el asistente» y se pueden editar; los vacíos, «Por completar». «Enviar solicitud» queda `aria-disabled` con la razón «Completa Resumen, Descripción, Impacto y Urgencia» hasta que estén llenos (DESIGN §6). La prioridad no la propone el modelo ni el usuario: sale de reglas (SRS BR-3); en la v1 solo se muestra como «Prioridad estimada» (DESIGN §6) y a quién corresponde mostrarla antes de la aprobación es la decisión D4.
- **S9 Privacidad del frontend.** El texto del usuario no va a telemetría, analítica ni consola del navegador, y no se guarda en `localStorage` ni `sessionStorage`; los datos de contacto viajan por separado del texto (SRS FR-19, BR-9; regla 2 de `CLAUDE.md`). El borrador no se guarda («Prototipo: el borrador no se guarda», `Ticket.dc.html`).
- **S10 Solo datos sintéticos.** Todo dato visible es de ejemplo, rotulado «Datos de ejemplo», con aviso «Simulación: no se envió a ningún sistema real» (SRS BR-12; DESIGN §8). Los correos usan el dominio `alfa.example`; no se escribe ninguna dirección real (`CLAUDE.md`).
- **S11 Accesibilidad y reflow.** Criterios de aceptación de DESIGN §9: sin desplazamiento horizontal a 1920, 1440 y 1366 px; a 200 % y 400 % de zoom no se pierde nada y solo las tablas se desplazan, dentro de su contenedor; foco visible en todo el recorrido de teclado; «Esc» cierra islas y tooltips; el foco pasa al título de cada vista; `prefers-reduced-motion` honrado (DESIGN §7).
- **S12 Estructura.** El frontend vive en `frontend/` en la raíz y habla con el backend solo por HTTP (ADR-0002, regla 4). No se crea hasta que Keff apruebe esta especificación y elija el stack (D2).
- **S13 Pantallas nuevas (decisión de Keff, 2026-12-05, L2).** Se diseñan con Claude Design a partir de `diseno/pantallas-v1.md`: **A)** aprobación del agente de la mesa (lista, detalle, resultado) y **B)** estados del chat después de enviar, con los textos del SRS literales. Diseñarlas es ODD; conectarlas al backend (`decidir_aprobacion` por HTTP) sigue siendo SDD.

## Tareas (propuestas; ninguna iniciada)
- [ ] T1 · S12 · Keff decide stack y alcance (D1 y D2). Sin esto no se escribe código.
- [ ] T2 · S2, S11 · Estructura `frontend/`, tokens, fuentes y componentes del sistema de diseño.
- [ ] T3 · S3, S4, S11 · Shell y vistas del Usuario (Inicio, Mis tickets, Detalle, ¿Qué necesitas?, Mi equipo) con datos de ejemplo.
- [ ] T4 · S4–S10 · Conversación y panel «Tu solicitud»: seis resultados, estado de aprobación, sin folio antes de aprobar.
- [ ] T5 · S1, S10 · Landing, Inicia sesión y Sesión cerrada.
- [ ] T6 · S11 · Comprobación de accesibilidad y reflow, con evidencia reabrible.

Ruta (propuesta): todas inline; son una cadena dependiente sin razón de escritor delegado. Tamaño: grande (no se reanuda desde el `git diff` y depende de decisiones de Keff).

## Conflictos con el SRS (avisados, no resueltos en silencio)
| ID | El diseño dice | El SRS o una regla dice | Tratamiento en esta especificación |
| --- | --- | --- | --- |
| C1 | Al pulsar «Enviar solicitud» sale el número `INC0001061`, la «Constancia de Ariadna» y el correo de aviso (DESIGN §6; Mapa U7; Flujo paso 2) | «Sin aprobación no hay folio ni ticket» (BR-11, D-03; regla 4); aprueba el agente de la mesa, no el solicitante | Keff decidió (L2): número provisional que se libera si no se aprueba; el folio sigue naciendo al aprobar (S7). D7 resuelta (L3) |
| C2 | ID tipo Remedy `INC00010nn` | Folio `{EMPRESA}-{MESA}-{AAAA}-{NNNNNN}` (BR-6) | La referencia provisional no usa este formato; el folio sí (S7). D7 resuelta (L3) |
| C3 | No hay pantalla donde la mesa apruebe o rechace un borrador. El ciclo de TI (Tomar, Reasignar, Cerrar, pase de salida) es de tipo Remedy | El SRS fija «Una persona decide: aprobar o rechazar» (§1.3); no define Tomar, Cerrar ni pase de salida | La pantalla de aprobación entra en la v1: se diseña con Claude Design (S13). El ciclo de TI sigue fuera (S1) |
| C4 | El panel solo cubre el resultado 1 | Seis resultados (§1.1) con textos fijos | S6 |
| C5 | Conversación guionada con pastillas (turnos 1 a 3) | Una corrida del grafo por mensaje; BR-18 en cada mensaje | S5; el guion es solo para la demo con datos de ejemplo |
| C6 | Correo de aviso con copia a los titulares de Subgerencia y Gerencia, con datos del solicitante (decisión 15) | Todo envío por correo pasa por una persona en el Tema 4.3; Ariadna avisa sin aprobación solo en emergencia, escalamiento y transferencia (H-11, D-03) | Fuera de la v1; sería un envío externo (cambio SDD) |
| C7 | «Adjuntos»: carga de PNG o JPG hasta 5 MB | El SRS no define adjuntos; una imagen puede traer datos personales hacia un modelo (BR-9) | Decisión D5 |
| C8 | Inicio de sesión con SSO y tres roles | FR-39: la empresa sale de la cuenta o del canal; el backend hoy no tiene cuentas ni identidad por llamada | El acceso de la v1 es visual y simulado; identidad real = cambio SDD |

## Decisiones abiertas (de Keff)
- **D1 ¿La v1 se conecta al backend o es el prototipo en código con datos de ejemplo?** Conectar exige una entrada HTTP nueva, FastAPI como dependencia, un contrato que devuelva campos estructurados (hoy `Respuesta` solo trae `respuesta` y `resultado`), la aprobación por HTTP y, con roles, identidad: toca aprobación, contrato del estado y dependencias, es decir, **SDD**. Esta especificación se escribió para seguir en ODD (datos de ejemplo); la conexión sería un cambio SDD aparte.
- **D2 Stack.** El paquete del sistema es JavaScript plano (`window.TicketGuia`, `bundle.js`, `bundle.css`). Cualquier framework o herramienta de compilación es una dependencia que `CLAUDE.md` pide autorizar.
- **D3 (resuelta en parte, 2026-12-05).** La pantalla de aprobación se diseña con Claude Design (S13); `diseno/sistema.md` ya la preveía como relevo del comando local `aprobar <hilo>` / `rechazar <hilo>`. Diseñarla es ODD; conectarla es SDD.
- **D4 Qué muestra la v1 antes de la aprobación** (resumen, prioridad estimada, impacto y urgencia) frente a lo que el SRS llama «borrador».
- **D5 Adjuntos:** dejarlos fuera, o mostrarlos solo como maqueta sin enviar nada.
- **D6 Roles TI y Supervisor:** fuera de la v1 (S1) o incluidos como maqueta.
- **D7 (resuelta, L3): la referencia provisional es una serie aparte del folio.** BR-6 y FR-23 no cambian: el folio sigue siendo consecutivo, sin repetirse y solo al registrar. Queda abierto su formato y su generación en el backend (supuesto: no se define aquí), que será un cambio SDD al conectar.

## Fuentes que faltan (no se completan con suposiciones)
- `ticketguia/README.md` remite a `screens-and-access.md`, `stage-a-brief.md` y `handoff/design-system.html`; ninguno se copió al repo.
- `diseno-ui/README.md` lista `ticketguia/tokens.json` con su huella, pero el archivo no está en la rama (sí `tokens.css`). Por eso hoy no hay forma de comprobar su huella.
- El Mapa de páginas es del 2026-10-05 y puede estar atrasado frente a los tableros (`diseno-ui/README.md`). No se verificó cuántas pantallas de «Acceso» trae `Acceso.dc.html` frente al Mapa.
- Los seis servicios de «¿Qué necesitas?» y sus grupos no se compararon con `backend/datos/catalogo_servicios.csv`: supuesto de que coinciden.

## Log
- **L1 (2026-12-05, Keff, solicitud original, literal):** «Cree una rama feat/frontend-diseno, con las especificaciones para la primera versión del frontend. Haz merge con los cambios»
- **Hallazgo:** `origin/feat/frontend-diseno` ya existía con un commit (`e38d65d`, copias del sistema de diseño y del prototipo). Se trabajó sobre esa rama (`git checkout --track`), sin crear una paralela.
- **Integración:** se fusionó `main` en la rama (`919a27c`) para que parta del trabajo reciente (mcp-mesa-http, sin push). La interpretación de «Haz merge con los cambios» como «traer `main` a la rama» es de Claude; la otra lectura (fusionar la rama en `main`) no se hizo.
- **Diferencia con `odd/README.md`:** este documento sigue el orden del protocolo de gentle-ai (Specs, Tareas, Log al final) y añade las secciones de estado, conflictos y decisiones abiertas antes del Log. Manda la herramienta.
- **Riesgo:** `Risk: none` para este cambio (solo documento). El trabajo posterior de código tocaría los ítems 2 (aprobación e identidad) y 5 (dependencias) si se conecta al backend.
- **L2 (2026-12-05, Keff, literal):** «Con respecto a las contradicciones 1. Es un número provisional, en caso de no ser aprobado se libera la etiqueta. 2. Para las pantallas, vamos a crearlas con Claude Design, dime que necesitas que se muestre o funcionalidades. Un spec sencillo para la pantalla» Efecto: S7 y S13 reescritos, C1 a C3 y D3 actualizados, D7 abierta; brief en `diseno/pantallas-v1.md`.
- **L3 (2026-12-05, Keff, literal):** «Es una serie aparte del folio». Resuelve D7.
- **L4 (2026-12-06, Claude):** el encargo de `odd/tasks/frontend-v1.md` (L1) resuelve D1 (datos de ejemplo, sin conectar al backend) y D2 (stack: Vite + TypeScript, Playwright, axe-core), y cubre la parte S13 (A: aprobación de la mesa; B: estados del chat). **No cubre** T3 (shell del Usuario) ni T5 (Landing y Acceso), que siguen abiertas aquí. Los hallazgos sobre los tableros están en `frontend/docs/inventario.md`.
