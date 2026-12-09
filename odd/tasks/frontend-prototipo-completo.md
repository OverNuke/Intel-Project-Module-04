# Frontend completo del prototipo v1.5 con acceso real
**Estado:** implementado y probado con respuestas simuladas (E0–E5 cerradas); los conflictos de `api-real.spec.ts` se resolvieron con la decisión de Keff del 2026-12-07 (Q-36 y Q-37 en `frontend/docs/preguntas-abiertas.md`) · **Aprobado por Keff el 2026-12-07** (diseño, 404 y D-1 opción A; «no te detengas hasta que hayas acabado») · **Fecha:** 2026-12-07 · **Rama:** por definir (propuesta: `odd/frontend-prototipo-completo`, desde el cierre de `sdd/sesiones-y-roles`) · **Pruebas:** Playwright + axe, desde `frontend/`

## Objetivo y límite
Dejar en el frontend todas las pantallas del prototipo v1.5 (sistema de diseño v1.5.2) que aún no existen, con **acceso real**: cuentas, sesión y roles del SDD 007. Las pantallas ya hechas (`chat`, `mesa`, `mesa-resultado`) se conservan y se montan dentro del nuevo armazón.

Límite: `frontend/`, este documento y `diseno/evidencia/frontend-completo-*.txt`. Sin dependencias nuevas. Sin commit ni push salvo que Keff lo pida. **Un solo punto toca `backend/`** (D-1, abajo) y no se hace sin su respuesta.

Pedidos de Keff que fijan comportamiento (registro de la conversación):
- «necesito todo el frontend de mi sistema listo, salvo las pantallas que se encuentran ya desarrolladas»
- «Real con sesiones y roles»
- «debemos crear una nueva pantalla 404» (diseño en `banco-contexto/diseno-ui/prototipo/404.html`)
- Las pantallas de TI, Supervisor y las que el SRS no cubre se rotulan «Fuera de V1 · Datos de ejemplo».

## Requisitos que cubre (BR/FR/NFR)
BR-9, BR-10, BR-11, BR-12, BR-13, BR-15, BR-18 (se conservan; no se cambia ninguno) · SDD 007 (cuentas, sesión, roles) · NFR de accesibilidad: WCAG 2.2 AA, reflow a 400 %, `prefers-reduced-motion`.

- **S1** Armazón (riel + barra superior + menú de perfil) con secciones según el rol de `GET /api/sesion`.
- **S2** Acceso: Landing pública, «Inicia sesión», «Sesión cerrada», «Sesión expirada», «Sin acceso».
- **S3** Cuadro de sesión: aviso 2 min antes de `expiraEn`, con «Seguir conectado» (`POST /api/sesion/renovar`) y «Cerrar sesión».
- **S4** Manejo de errores de acceso en todo el cliente: 401 → «Sesión expirada»; 403 → «Sin acceso»; 429 → mensaje con `Retry-After`; nunca se guarda texto del usuario en el navegador.
- **S5** Vistas del Usuario con datos reales de `GET /api/hilos`: Inicio, Mis tickets, Detalle.
- **S6** Vistas sin respaldo en el SRS, con rótulo «Fuera de V1 · Datos de ejemplo»: ¿Qué necesitas?, Mi equipo, TI (seguimiento y registro), Supervisor (seguimiento del agente).
- **S7** Pantalla 404 (diseño más abajo) para cualquier ruta que el enrutador no resuelva.
- **S8** Protección de rutas por rol en el cliente (la autoridad sigue siendo el backend: 401/403).
- **S9** `frontend/docs/api-contract.md` deja de decir «HTTP Basic» y describe sesión por cookie; se actualizan `inventario.md` y `preguntas-abiertas.md`.

## Qué sale del prototipo y qué no (conflictos con el SRS)
| Prototipo | Decisión propuesta | Por qué |
| --- | --- | --- |
| Botón SSO corporativo (primario) | Se muestra **desactivado** (`aria-disabled`) con motivo visible «No disponible en este entorno»; el botón primario pasa a «Entrar» (correo + clave) | No hay SSO en el SDD 007 |
| «Elige tu cuenta» y credenciales de demostración | **No se implementan** | Hay cuentas reales; mostrar claves sería exponer secretos |
| «Usar datos de ejemplo» en el acceso | No se implementa | Mezcla datos reales y simulados |
| Folio `INC…` y ciclo de vida de Remedy (Asignado, En curso, Pendiente…) | No se inventan. Estados reales de `/api/hilos`; el resto solo en vistas «Fuera de V1» | BR-11: sin aprobación no hay folio; no hay integración con Remedy en V1 |
| Correo de notificación C6 | No se implementa | Es un envío externo: sería SDD |
| Adjuntos (D5) | Siguen desactivados como en `frontend-conectar` | Sin decisión |
| «¿Olvidaste tu clave?» | Texto informativo, sin función | No hay recuperación de clave en el SDD 007 |
| Tema oscuro | Fuera de este ODD (sigue pendiente de aprobación del sistema de diseño) | v1.5.2 dice «solo claro» |

## Mapa de pantallas, rutas y datos
| Pantalla | Ruta propuesta | Quién entra | Datos |
| --- | --- | --- | --- |
| Landing | `/` | Público; con sesión redirige a `/inicio` | Texto estático; marcadores de imagen «pendiente» (v1.5 §10) |
| Inicia sesión | `/acceso` | Público | `POST /api/sesion` |
| Sesión cerrada | `/sesion-cerrada` | Público | Ninguno |
| Sesión expirada / Sin acceso | tarjetas de estado (sin ruta propia salvo 403 de rol: `/sin-acceso`) | Según error | Ninguno |
| Inicio | `/inicio` | Cualquier rol | `GET /api/hilos` (resumen y pendientes) |
| Mis tickets | `/tickets` | Cualquier rol | `GET /api/hilos` |
| Detalle | `/tickets/:id` | Dueño del hilo (ajeno = 404) | `GET /api/hilos/{id}` (y resultado ya existente) |
| Chat (ya hecho) | `/chat/...` | Cualquier rol | Sin cambios |
| ¿Qué necesitas? | `/necesitas` | Cualquier rol | Ejemplo |
| Mi equipo | `/equipo` | Supervisor | Ejemplo |
| TI: seguimiento y registro | `/ti` | Rol `ti` | Mesa real (`mesa`, ya hecho) + vistas de ejemplo rotuladas |
| Supervisor: seguimiento del agente | `/supervisor` | Rol `supervisor` | Ejemplo |
| 404 | cualquier otra | Todos | Ninguno |

Las rutas `/mesa/*` y `/chat/*` ya existen; el riel enlaza a ellas en vez de duplicarlas.

## Pantalla 404 (diseño para aprobación)
Fuente: `banco-contexto/diseno-ui/prototipo/404.html` (decodificado; solo tokens).
- Fondo `canvas`, barra superior fina (`--space-2`, `--color-inverted`), contenido centrado con ancho `--size-chat-max`.
- Fila decorativa (`aria-hidden`): círculo invertido, hilo punteado, anillo. Sin información.
- Texto: etiqueta «Error 404»; número «404» decorativo (`aria-hidden`); `h1` «Perdimos el hilo de esta página.»; párrafo «La dirección que buscas ya no existe o cambió de lugar. Vuelve al inicio para seguir con tus solicitudes.»
- Acciones: **«Ir al inicio»** (único botón primario, ícono `house`) y «Volver» (secundario, `arrow-left`). Nota con ícono `info`: «Si llegaste desde un enlace de Ariadna, avisa a la mesa de TI.»
- Compacto (≤767 px): número más pequeño y botones a ancho completo. Objetivos táctiles de 44 px.
- «Ir al inicio» lleva a `/inicio` con sesión y a `/` sin ella. El `h1` recibe el foco al montar y cambia `document.title`.
- El ícono `house` ya está en el sprite del sistema: no se agregó ningún símbolo nuevo.
- Variante oscura del archivo: **no** se implementa (ver tabla).

## Pasos
Una etapa a la vez; cada una termina con prueba en rojo primero, verde después, evidencia y alto para Keff.
- [x] E0 Aprobación del diseño y de D-1 por Keff · sin código
- [x] E1 Cimientos (S1, S4, S8): interfaz `Api` con `iniciarSesion`, `sesionActual`, `renovarSesion`, `cerrarSesion`, `listarHilos`; mapeo 401/403/429 en `http-api.ts`; simulado equivalente; armazón y guardas de ruta. Pruebas: guardas por rol, errores, foco.
- [x] E2 Acceso (S2, S3): Landing, Inicia sesión, Sesión cerrada, tarjetas de estado, cuadro de sesión con temporizador falso en las pruebas.
- [x] E3 Usuario real (S5): Inicio, Mis tickets, Detalle sobre `/api/hilos`; estados vacío, cargando, error.
- [x] E4 Fuera de V1 (S6): ¿Qué necesitas?, Mi equipo, TI y Supervisor con rótulo y datos de ejemplo.
- [x] E5 404 y cierre (S7, S9): pantalla 404, documentos, reflow a 1440/1100/1024/390, búsqueda de colores y medidas literales, evidencia final.

## Cómo se comprueba
`npm run build` (incluye `tsc --noEmit`) y `npx playwright test` desde `frontend/` (línea base: 331 pruebas); axe en cada pantalla nueva; revisión de reflow y de `prefers-reduced-motion`; búsqueda de colores literales fuera de `ds/`. Backend: `uv run pytest -q` desde `backend/` solo si D-1 se aprueba (línea base 1797 pasan, 2 excluidas). **Todo con respuestas simuladas (`page.route`).** Nada contra navegador real ni Cloud Run: se declara como no probado.

## Decisiones y hallazgos mientras se hacía
- **Hallazgo H-1:** `backend/src/ariadna/api/estaticos.py` solo entrega `index.html` para `/` y los prefijos `/chat` y `/mesa` (`PAGINAS`). Cualquier otra ruta del navegador (`/acceso`, `/inicio`, `/tickets`…) recibe 404 del **servidor**, y la pantalla 404 del frontend nunca se vería para una dirección desconocida.
- **D-1 (necesita a Keff), opciones:**
  - **A (recomendada):** cambio mínimo en `estaticos.buscar`: toda ruta GET que no sea `/api/*` ni un archivo listado devuelve `index.html`; el enrutador decide y muestra el 404. Toca `backend/` (un archivo y sus pruebas), no toca BR, estado, grafo, aprobación, registro ni envíos: encaja en ODD. Si alguna prueba actual afirma 404 del servidor para rutas desconocidas, **me detengo y te digo cuál** antes de tocarla.
  - **B:** ampliar la tupla `PAGINAS` con cada ruta nueva. Funciona, pero el 404 de la pantalla solo aparece bajo `/chat/...` y `/mesa/...`.
  - **C:** sin cambio en backend: meter todo bajo `/chat` y `/mesa`. Rompe el mapa del prototipo.
- **Supuesto A-1:** «Mis tickets/Inicio/Detalle» muestran solo lo que existe en `GET /api/hilos` (estado, referencia, folio, resumen, fecha). No hay prioridad, grupo ni SLA reales: no se inventan (BR-3).
- **Supuesto A-2:** el rol viene siempre de `GET /api/sesion`; el cliente no lo guarda en `localStorage` ni `sessionStorage`.
- **Supuesto A-3:** la cuenta regresiva usa `expiraEn` del servidor y se corrige con cada `GET /api/sesion`; consultar la sesión no cuenta como actividad (SDD 007), renovar sí.
- **Supuesto A-4:** `/` redirigía a `/mesa/solicitudes`; pasa a ser la Landing. La entrada de la mesa queda en el riel para el rol `ti`.
- **Riesgo:** sin prueba contra navegador real, la cookie `Secure` detrás de proxy y el temporizador real quedan sin probar (ya declarado en el SDD 007).
- **Diferencia con `odd/README.md`:** el protocolo ODD de gentle-ai pide `Specs`, `Tasks` y `Log`; se sigue `odd/PLANTILLA.md`, como en ODD anteriores. Pendiente de confirmar contra la herramienta al iniciar E1.
- **Pendiente heredado del SDD 007** (no bloquea): redacción 429 vs 401 entre spec y plan; recomendación de no fusionar el backend a `main` hasta que el inicio de sesión funcione en el frontend; archivos sin seguimiento y `.git/stale-index-lock-*` que Keff puede borrar.

## Resultado (2026-12-07)
**Implementado** (E1–E5): armazón con riel y menú de perfil por rol; acceso (Landing, Inicia sesión, Sesión cerrada, «Tu sesión expiró», «Sin acceso», aviso de vencimiento con «Seguir conectado»); Inicio, Mis tickets y Detalle sobre `GET /api/hilos`; ¿Qué necesitas?, Mi equipo, TI y Supervisor con datos de ejemplo y el rótulo «Fuera de V1 · Datos de ejemplo»; pantalla 404; D-1 opción A en el backend; documentos `api-contract.md`, `inventario.md` y `preguntas-abiertas.md`.

**Probado** (con respuestas simuladas, Chrome en contenedor; evidencia abajo):
- Frontend, 454 pruebas en verde (las 406 de la primera pasada más `api-real`, «Volver» y los casos de 4000 caracteres, 409 y espera): lógica y tokens, accesibilidad (incluye reflujo de las pantallas nuevas a 320, 390, 1024 y 1440 px), axe en claro y oscuro (94 combinaciones), acceso, armazón, chat, mesa, tickets, Fuera de V1, 404, galería y humo. `tsc --noEmit` sin errores.
- Backend, 1805 pruebas en verde y 2 excluidas (`en_linea`); línea base 1797.
- `api-real.spec.ts`: 38 en verde, tras resolver los conflictos de abajo.

**No probado:** navegador real contra el servidor real; la cookie `Secure` detrás de Cloud Run; temporizadores con reloj real (se usó reloj falso); `visual.spec.ts` y `textos-literales.spec.ts` (necesitan un entorno que aquí no corre; las pantallas nuevas no tienen tablero en el canvas, así que no tienen comparación de píxeles); la compilación `vite build` solo se ejercitó dentro de la prueba de producción de `api-real` (que está en rojo por otra causa, ver abajo).

## Decisiones y hallazgos de la ejecución
- **D-1 resuelta (opción A).** `backend/src/ariadna/api/estaticos.py`: toda ruta GET de página desconocida entrega `index.html`; solo `assets/*` o un último segmento con punto dan 404 del servidor; `/api/*` sin sesión sigue siendo 401. **Cambié una expectativa de prueba del backend** (`test_api_arranque.py`: «lo que no existe es 404» afirmaba 404 para `/otra`; ahora afirma que las páginas desconocidas entregan el índice y que los recursos inexistentes dan 404). Contradecía D-1 aprobada; queda aquí declarado. También cambia el comportamiento descrito en la spec 006 (servicio de `frontend/dist`); dejé una nota en `sdd/cambios/006-api-http/spec.md`. **No actualicé `diseno/sistema.md`** en este punto.
- **A-4 resuelto:** tras iniciar sesión, y con `/` o `/acceso` teniendo sesión, se va a `/inicio` (no a la mesa). **Cambié una aserción de `mesa.spec.ts:150`** (primera aserción: `/` con sesión → `/inicio`); el resto de esa prueba no cambió.
- **A-5 (supuesto nuevo):** agrupación de los 17 estados en cuatro situaciones solo para mostrarlos (ver Q-38).
- **«Mi equipo»** se muestra a todos los roles con datos de ejemplo (el mapa decía solo Supervisor). **Detalle:** solo busca dentro de las 50 más recientes de `GET /api/hilos`; si no está, 404.
- **Hallazgo real (corregido):** `core/vigilancia.ts` armaba `setTimeout` con esperas mayores a 2^31-1 ms; con un vencimiento lejano el aviso y el cierre se disparaban al instante. Prueba primero («Sesión con vencimiento muy lejano»), corrección después (esperas partidas en tramos).
- **Hallazgo de reflujo (corregido):** a 320 px, el panel de Supervisor, el botón SSO desactivado del acceso y el menú de perfil de un nombre largo ensanchaban la página; se corrigió con CSS de `app.css` (tokens, sin literales).
- **Cambios en `api-real.spec.ts` (fixtures, sin tocar aserciones):** la sesión por omisión (`GET /api/sesion` devuelve la cuenta de TI) y la exclusión de esa consulta de las listas de peticiones. Sin eso todas las pruebas fallaban porque el armazón ahora consulta la sesión al arrancar.
- **Conflictos de `api-real.spec.ts`, resueltos por Keff el 2026-12-07 («Opción A»).** Antes había 6 pruebas en rojo (salida en `frontend-completo-verde.txt`, sección «antes de la decisión»):
  1. `:131`, `:164` (×2), `:181` y `:216` esperaban que un 401 o 403 fuera un error genérico y que el chat conservara el texto. Contradecían S4. **Las reescribí** al comportamiento de S4: 401 en la lista, al aprobar, al leer el resultado y al enviar → «Tu sesión expiró» en `/acceso`; 403 en la lista y al aprobar → «Sin acceso»; 401 al enviar comprueba además que `localStorage` y `sessionStorage` queden vacíos (BR-9). Conservé las pruebas de los demás códigos (404, 409, 422, 429, 500, red) y agregué «500 al leer el resultado: error con Reintentar». Interpreté «Opción A» como aplicable a toda mi pregunta (reescribir las cinco y relajar la guarda); si solo querías lo segundo, avísame y las revierto.
  2. `:302`: la guarda de producción ya no prohíbe «Datos de ejemplo» a secas; solo puede aparecer dentro de «Fuera de V1 · Datos de ejemplo». Los datos del simulado (`PROV-0039`, `ALFA-TI-2026-`, etc.) siguen prohibidos.
- **Cierre de preguntas abiertas (Keff, 2026-12-07):** Q-02 se deja y se documenta; Q-15 el bundle queda fuera del repositorio; Q-29 «Volver» del chat regresa a la pantalla anterior o, sin historial interno, a `/inicio`; Q-03 a Q-28 y Q-30 (salvo las anteriores) aceptadas como vigentes; Q-34 y Q-35 siguen «se resolverá a futuro». **Hallazgo y corrección de Q-29:** «Volver» iba siempre a `/mesa/solicitudes`, ruta que ya es solo de TI, así que un Usuario o Supervisor caía en «Sin acceso». Prueba primero (4 en rojo: tres roles sin historial y una con historial), código después (`screens/chat.ts`); 43 pasan en chat, mesa, humo y 404.
- **Segunda ronda de preguntas (Keff, 2026-12-07):** Q-34 mensajes de más de 4000 caracteres y 409; Q-35 texto escrito durante la espera; Q-38 a Q-42 aceptadas como vigentes. Implementado con prueba primero (4 en rojo, 4 de borde ya en verde): «Enviar» se deshabilita con «Tu mensaje supera los 4000 caracteres. Acórtalo para enviarlo.» y se muestra el aviso (se cuentan caracteres, no unidades UTF-16); el 409 muestra «Esta conversación se interrumpió. Recarga la página para ver cómo quedó.»; lo escrito durante la espera no se reemplaza si el envío falla (el mensaje fallido se antepone en una línea aparte). Para ello `ErrorDeApi` ahora lleva `codigoServidor` (solo el código corto `error` del cuerpo, nunca otro texto). Q-35 (1) navegador que corta y (2) recarga durante la espera quedan para P16.
- **Fuera de alcance, no implementado:** cerrar un ticket y el correo C6 (acción irreversible y envío externo: serían SDD).
- **Diferencia con `odd/README.md`:** se siguió `odd/PLANTILLA.md`, como en los ODD anteriores; no se confirmó el protocolo ODD de gentle-ai contra la herramienta (pendiente).
- **Estado del repositorio:** sin commit ni push. Hay archivos de SDD 007 sin seguimiento y un `.git/stale-index-lock-*` que Keff puede borrar. Algunos archivos del árbol de trabajo tienen CRLF (el índice guarda LF); no se tocaron salvo `app.css`, que se normalizó a LF.

## Evidencia (prueba, traza o salida)
- `diseno/evidencia/frontend-completo-rojo.txt`: salidas en rojo de las pruebas escritas antes del código (Fuera de V1, 404, `mesa.spec.ts:150`). Esto es lo que se conservó; no tengo archivos con las salidas rojas de E1–E3 ni del desbordamiento del temporizador (**para ese rojo no hay evidencia reabrible**; el verde sí está en los archivos de abajo).
- `diseno/evidencia/frontend-completo-verde.txt`: regresión del frontend, axe y resultado de `api-real` (30 verdes, 6 rojos listados).
- `diseno/evidencia/frontend-completo-backend.txt`: suite del backend en cuatro tandas (1805 pasan).
