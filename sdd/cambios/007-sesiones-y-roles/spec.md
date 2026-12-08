# Spec: Cuentas, sesiones y roles de la web de Ariadna (007)

**Estado:** **aprobada** por Keff el 2026-12-07 (compuerta 1 de SDD), junto con todas las recomendaciones O-1 a O-7. El plan (`plan.md`) y las tareas (`tareas.md`) también están aprobados.
**Categoría de todo lo de aquí:** **diseñado**. Nada está implementado ni probado.
**Fecha:** 2026-12-07 · **Base:** `main` en `ade888e` · **Antecede a:** el cambio ODD `frontend-prototipo-completo` (pantallas del prototipo v1.5 que faltan), que no se empieza hasta cerrar este contrato.
**Fuentes leídas completas:** `sdd/cambios/006-api-http/spec.md`, `banco-contexto/TicketGuía AI/screens-and-access.md` (carpeta nueva, aún sin commit; no está en `diseno-ui/ticketguia/`), `backend/src/ariadna/api/acceso.py`, `banco-contexto/fuentes/Ariadna U4 · Registro de decisiones-v-1.3.md`. Del SRS se leyeron las filas citadas abajo, no el archivo entero; de `esquema.py` solo las definiciones de tablas (no el archivo entero).

## Problema

La web de Ariadna no sabe quién es nadie. Hoy (spec 006): las rutas del chat están abiertas y quien conozca el id de un hilo lo lee y escribe en él (riesgo residual 2); la mesa se protege con un solo usuario HTTP Basic compartido, así que no se sabe qué persona aprobó (riesgo 5); y el SRS FR-39 pide identificar la empresa «a partir de la cuenta o el canal», cosa que hoy solo cumple una constante de configuración.

El prototipo v1.5 (decisiones 11 y 12 del sistema de diseño) exige inicio de sesión dentro de la aplicación y tres roles (Usuario, TI, Supervisor) con una sección distinta cada uno. Keff decidió (2026-12-05 y 2026-12-07) que el acceso sea real, con sesiones en el servidor, y que la aplicación se despliegue en Cloud Run con acceso solo para su tutor. Sin este contrato, las pantallas de acceso, Mis tickets, TI y Supervisor no se pueden construir sin fingir seguridad.

Toca la aprobación (quién decide, D-52) y la identidad del hilo, por eso es SDD (`CLAUDE.md`, tabla de marcos).

## Requisitos afectados (BR/FR/NFR)

BR-9, BR-11, BR-12, BR-16 · FR-19, FR-20, FR-39 · D-03, D-51, D-52 · P-1, P-2, P-24 · NFR-30. **No se cambia ningún BR.**
Propuestos al SRS (no se edita: manda él), numerados después de los FR-49/50 de la spec 006:
- **FR-51 `[PROPUESTA]`:** El sistema deberá identificar a la persona de cada petición web mediante una sesión iniciada con una cuenta de la empresa, y solo esa persona (o la mesa de TI, para los borradores) podrá leer o escribir en sus hilos.
- **FR-52 `[PROPUESTA]`:** Solo una cuenta con rol TI podrá ver y decidir los borradores de la mesa; la decisión guardará el rol del aprobador y la referencia interna de su cuenta, nunca su correo (ver O-3).

## Comportamiento esperado

### 1. Cuentas
- Tabla `cuentas` en el almacén de la API: `id` (UUID), `empresa_id`, `correo`, `nombre`, `rol` (`usuario` | `ti` | `supervisor`), `clave_hash`, `creada_en`.
- **Solo datos sintéticos (BR-12):** tres cuentas de ejemplo con los nombres del prototipo: Ana Ruiz · Usuario, Luis Herrera · TI, Sara Molina · Supervisor, correos `@alfa.example`, empresa `ALFA`.
- Las crea un script de sembrado (mismo patrón que `scripts/generar_secretos.py`): claves aleatorias que **no se imprimen** (CLAUDE.md: nunca un valor secreto en pantalla); se escriben donde Keff las pueda leer sin que entren a git ni a trazas. Volver a correrlo no duplica cuentas ni cambia claves existentes.
- Contraseña: mínimo 12 caracteres; hash con `hashlib.scrypt` de la biblioteca estándar (sin dependencia nueva), sal propia por cuenta, comparación con `hmac.compare_digest`.
- **Fuera de la v1:** registrarse, restablecer contraseña, administrar cuentas o roles, los sub-roles de TI (Líder, Consultor, Operador, Administrador).

### 2. Sesión
- Inicio: `POST /api/sesion` con `{"correo", "clave"}`. Éxito: `200` con la cuenta (`{"nombre", "correo", "rol", "expiraEn"}`; nunca el hash ni el id interno) y la cookie de sesión.
- La sesión vive en el servidor (tabla `sesiones`: id aleatorio de 256 bits, `cuenta_id`, `creada_en`, `ultima_actividad`). La cookie guarda solo ese id. `HttpOnly`, `SameSite=Strict`, `Path=/`, y `Secure` cuando la petición llega por HTTPS (Cloud Run). Sin datos de la persona dentro de la cookie.
- `GET /api/sesion`: la cuenta actual, o `401 sin_sesion`. `POST /api/sesion/renovar`: el «Seguir conectado» del aviso de expiración. `DELETE /api/sesion`: cierra la sesión (se borra la fila y la cookie) → `204`.
- Expiración: por inactividad y con un tope absoluto. Valores propuestos en O-4.
- Credenciales malas, correo inexistente o cuenta bloqueada responden **lo mismo** al cliente (`401 credenciales_invalidas`); nunca se dice cuál falló. Se hace una verificación de hash también cuando el correo no existe, para no delatarlo por tiempo.
- Bloqueo: 5 fallos seguidos de una cuenta la bloquean 15 minutos, también con la clave buena (`429 demasiados_intentos` con `Retry-After`); se conserva además el límite por IP de la spec 006 (5 en 60 s). El contador vive en memoria y se reinicia con el proceso (riesgo conocido, igual que en 006).

### 3. Quién puede qué

| Ruta | Usuario | TI | Supervisor |
| --- | --- | --- | --- |
| `GET/POST /api/hilos/…` (el chat; cada rol levanta sus propios tickets) | sus hilos | sus hilos | sus hilos |
| `GET /api/hilos` (lista de mis solicitudes, ver §5) | las suyas | las suyas | las suyas |
| `/api/mesa/*` (lista, detalle, aprobar, rechazar, resultado) | `403 sin_acceso` | permitido | `403 sin_acceso` |
| `GET/POST/DELETE /api/sesion…` | todos | todos | todos |

- Sin sesión, todo lo anterior (salvo el inicio de sesión y `GET /api/salud`) responde `401 sin_sesion`.
- Con sesión pero sin el rol: `403 sin_acceso` (cuerpo `{"error": "sin_acceso"}`). El frontend, que conoce su propia tabla de rutas, es quien pinta «Sin acceso».
- El rol y la cuenta salen **siempre de la sesión del servidor**, nunca del cuerpo de la petición ni de una cabecera que mande el cliente.
- Supervisor no gestiona tickets de otros ni ve la mesa (decisión 11 del sistema de diseño). Sus métricas («Seguimiento del agente») no tienen API: la pantalla es de ejemplo (ver «Fuera de alcance»).

### 4. Hilos con dueño (identidad del chat)
- Tabla `hilos (empresa_id, id_hilo, cuenta_id, creado_en)`. El primer `POST` a un UUID nuevo asigna el hilo a la cuenta de la sesión, de forma atómica.
- `POST` o `GET` de un hilo que existe y es de **otra** cuenta: `404 no_existe` (no se revela que existe), sin tocar el grafo ni el estado.
- `GET` de un UUID que nunca se usó sigue devolviendo el hilo vacío (spec 006 §2.2) y **no** crea dueño: el dueño nace con el primer mensaje.
- Dos cuentas que envían a la vez al mismo UUID nuevo: gana una; la otra recibe `404 no_existe` y su mensaje no se procesa.
- `empresa_id` sale de la cuenta (FR-39). Si no coincide con la empresa configurada del servidor, se responde `403 sin_acceso` antes de tocar el grafo, las tablas o el Guardian (conserva P-24; con una sola empresa sembrada es una guarda, no un cambio de comportamiento).
- Los hilos que ya existen en `mesa.db` sin dueño: nadie los puede leer por la web (siguen en la consola). No se les asigna dueño por suposición.

### 5. Lista de mis solicitudes (solo lectura)
- `GET /api/hilos`: los hilos de la cuenta, el más reciente primero: `{"id", "estado", "referencia"?, "folio"?, "resumen"?, "actualizadoEn"}`. El `estado` es el mismo de los 17 de `estado_de_hilo` (spec 006 §4); `referencia` y `folio` siguen las mismas reglas de 006 (el folio solo si el ticket se registró, BR-11); `resumen` es el del borrador, ya enmascarado, o nulo si aún no hay borrador.
- Nunca devuelve el texto de los mensajes, el contacto ni datos de otra cuenta.
- **No es un ciclo de vida de Remedy:** los estados Nuevo, Asignado, En curso, Pendiente, Resuelto y Cerrado, las etapas y la línea de tiempo del «Detalle del ticket» del prototipo no existen en el SRS (conflicto C3 de `odd/tasks/frontend-prototipo.md`) y no se inventan aquí.

### 6. Aprobación con sesión
- Aprobar y rechazar exigen sesión con rol `ti`. El rol del aprobador sale de la sesión y se guarda por rol (D-52); además se guarda la referencia interna de la cuenta en `aprobaciones` (O-3), nunca el correo ni el nombre, y nada de eso entra al ticket, al estado del grafo ni a las trazas (BR-9, P-2).
- Se mantiene todo lo de la spec 006 §2.6 y §7: una sola decisión por solicitud, `ya_decidida` para la segunda, `llego_tarde` pasadas las 24 h, candado por hilo. «Nadie decide dos veces» no cambia.
- Se retira HTTP Basic y las variables `MESA_APROBADOR_USUARIO` y `MESA_APROBADOR_CLAVE` (O-5). Las páginas `/mesa/*` ya no piden Basic: el servidor entrega `index.html` y el frontend decide con `GET /api/sesion`. Lo que protege los datos es la API.

### 7. Peticiones de otro origen
Con la cookie viajando sola, el control de origen de la spec 006 §3 (`Sec-Fetch-Site`; si falta, `Origin` contra `Host`) pasa de aplicarse solo a aprobar/rechazar a **todas** las peticiones que cambian algo (`POST`, `DELETE`): `403 origen_no_permitido`. `SameSite=Strict` es la primera defensa; este control, la segunda.

### 8. Privacidad (BR-9, P-2, BR-12)
- Nombre y correo de la cuenta son sintéticos y se devuelven **solo** a su dueño por `/api/sesion`.
- No llegan a ningún modelo, al estado guardado ni a las trazas. Los hilos, la lista de la mesa y la lista de mis solicitudes no los incluyen.
- Ni la clave, ni el hash, ni la cookie, ni el cuerpo de `POST /api/sesion` se escriben en registros, errores ni trazas. El correo de la cuenta tampoco se escribe en el registro de acceso (con `--no-access-log` de 006 §10 los ids de hilo ya no quedan; el id de hilo deja de ser una llave que abre el hilo).
- Errores: siempre `{"error": "<codigo>"}`, igual que 006.

## Criterios de aceptación (Dado / cuando / entonces)

| # | Dado / cuando | Entonces |
| --- | --- | --- |
| A1 | Inicio de sesión con la clave correcta de una cuenta sembrada | `200` con nombre, correo, rol y `expiraEn`; la cookie es `HttpOnly` y `SameSite=Strict` (y `Secure` por HTTPS); el cuerpo no trae hash ni id |
| A2 | Clave mala; y correo que no existe | Misma respuesta `401 credenciales_invalidas` en ambos, mismo cuerpo |
| A3 | 5 fallos de una cuenta y luego la clave buena | `429` con `Retry-After`; pasados 15 minutos vuelve a entrar |
| A4 | Cualquier ruta protegida sin cookie, o con una cookie que no existe | `401 sin_sesion` |
| A5 | Rol Usuario o Supervisor en `/api/mesa/*` | `403 sin_acceso`, sin ticket y sin leer ningún borrador; TI sí entra |
| A6 | La cuenta B pide o escribe un hilo de la cuenta A | `404 no_existe`; el hilo de A no cambia y el grafo no corre |
| A7 | Dos cuentas envían a la vez al mismo UUID nuevo | Un solo dueño, un solo procesamiento; la otra recibe `404 no_existe` |
| A8 | Sin actividad más allá del plazo; y pasado el tope absoluto aunque haya actividad | `401 sin_sesion`; `POST /api/sesion/renovar` antes del plazo extiende la sesión, nunca más allá del tope |
| A9 | Cerrar sesión y volver a usar la cookie anterior | `401 sin_sesion`; la fila de la sesión ya no existe |
| A10 | `POST` o `DELETE` con cookie válida desde otro origen | `403 origen_no_permitido`; no cambia nada |
| A11 | TI aprueba | Un solo ticket y un folio; `aprobaciones` guarda el rol `ti` y la referencia de cuenta, no el correo; la segunda decisión recibe `ya_decidida` |
| A12 | Cuenta con `empresa_id` distinto de la empresa del servidor | `403 sin_acceso` antes de tocar el grafo (FR-39, P-24); caso con dos empresas sintéticas en la prueba (NFR-30) |
| A13 | Cualquier respuesta de la API y los registros de una corrida completa | Sin hash, sin clave, sin cookie, sin el correo ni el nombre de otra cuenta, sin el contacto del solicitante |
| A14 | `GET /api/hilos` con dos cuentas que tienen hilos | Cada una ve solo los suyos, el más reciente primero; ninguno trae texto de mensajes, y solo el hilo aprobado trae folio |
| A15 | Sembrado dos veces | Tres cuentas, sin duplicados ni cambio de claves; ninguna clave en la salida |
| A16 | Arranque con la base de la spec 006 ya creada | Se migra sin perder filas y abrir de nuevo no falla (migración idempotente, como A22 de 006) |
| A17 | Los 1651 casos del backend que ya existen (línea base medida el 2026-12-07; antes se citaban 1478) | Siguen pasando, salvo los que dependen de Basic (ver «Pruebas de la spec 006 que se reemplazan») |

### Pruebas de la spec 006 que se reemplazan (necesitan tu aprobación explícita)
`CLAUDE.md` prohíbe cambiar o borrar una prueba para que pase si contradice la spec. Aquí es la spec la que cambia, así que lo digo antes: al retirar HTTP Basic (O-5) dejan de tener sentido los criterios **A5, A6, A7 y A20** de la spec 006 (`/api/mesa/*` con Basic, límite de intentos por IP con Basic, arranque con `MESA_APROBADOR_*` y aprobar desde otro origen con credenciales Basic). Su reemplazo en esta spec: A5 de 006 → A4 y A5; A6 de 006 → A3; A7 de 006 → se elimina (ya no hay variables de la mesa que validar; el sembrado lo cubre A15); A20 de 006 → A10. Una por una, con la prueba nueva escrita y fallando primero, y la lista exacta de archivos en `plan.md`. Si no lo aprobas, la alternativa es conservar Basic junto a la sesión (más superficie de ataque, dos formas de entrar).

## Fuera de alcance
- **SSO real y proveedor de identidad.** «Entrar con la cuenta de la organización» no tiene dónde autenticar (O-1).
- Registro de personas, restablecer contraseña, administración de cuentas y roles, 2FA, sub-roles de TI.
- Más de una empresa real (sigue `ALFA`; FR-39 se cumple con la cuenta, pero el catálogo multiempresa es otro cambio).
- TLS (lo pone Cloud Run), despliegue en sí, límite de frecuencia del chat y tiempo límite de llamadas al modelo (riesgos 3 y 7 de 006, siguen abiertos).
- Todo lo que el SRS no define y el prototipo sí dibuja: ciclo de vida Remedy de TI (Tomar, Contactar al usuario, Reasignar, Marcar como resuelto, Cierre con Ariadna, pase de salida), correo de aviso con copia a jefaturas (C6), Seguimiento del agente con métricas, «Detalle del ticket» por etapas, adjuntos. Estas pantallas existirán en el frontend **rotuladas «Fuera de V1 · Datos de ejemplo»**, sin API ni backend (decisión de Keff, 2026-12-05).
- Envío real de correo: sigue simulado.

## Supuestos
- **S-1** Los nombres y roles de las tres cuentas son los del prototipo (Mapa de páginas). Son ficticios; los correos usan `@alfa.example`.
- **S-2** `scrypt` de la biblioteca estándar basta (sin `argon2` ni `bcrypt`): no se agrega dependencia (`CLAUDE.md`: solo las que autoriza la tarea).
- **S-3** El `id_hilo` ya no es secreto de acceso: lo protege la cuenta. Se sigue generando con `crypto.randomUUID()`.
- **S-4** Un usuario TI puede ver los borradores de la mesa pero **no** el chat de otra persona (el borrador solo trae texto enmascarado, 006 §2.5).
- **S-5** La lista de mis solicitudes (§5) se deriva de las tablas de 006 más la tabla `hilos`; no necesita tocar el grafo ni el estado.

## Decisiones (antes preguntas abiertas)
Keff aprobó **todas las recomendaciones** el 2026-12-07 ("Acepto el spec y tus recomendaciones"). Donde dice «Recomiendo» o «Propongo», léase **decidido**.
- **O-1 · SSO y «Elige tu cuenta».** Sin proveedor de identidad, un selector de cuentas sin contraseña sería entrar sin autenticar, en una aplicación que va a estar en internet. *Recomiendo:* la pantalla de inicio conserva el botón «Entrar con la cuenta de la organización» (el sistema de diseño lo pone como el primario) pero con `aria-disabled="true"` y el motivo visible «No disponible en este entorno»; el acceso real es correo y contraseña. «Elige tu cuenta» no se construye. *Alternativa:* un selector que pida la contraseña de la cuenta elegida (es solo una capa visual sobre el mismo inicio de sesión).
- **O-2 · Contacto del solicitante.** Hoy es la constante `ARIADNA_CONTACTO_SOLICITANTE`. *Recomiendo dejarla como está en este cambio* (los correos son simulados, y cambiarlo toca `contactos` y el ticket). Se puede tomar del correo de la cuenta en un cambio posterior.
- **O-3 · Quién aprobó.** D-52 guarda el aprobador solo por rol. *Recomiendo* guardar además el id interno de la cuenta en `aprobaciones` (no en el ticket): resuelve el riesgo 5 de la spec 006 sin guardar ninguna dirección.
- **O-4 · Tiempos.** El sistema de diseño deja abiertos el plazo de la sesión y la política de bloqueo («confirmar con seguridad de TI»). *Propongo:* 30 minutos de inactividad con aviso 2 minutos antes (el diálogo «Tu sesión está por expirar» del sistema), tope absoluto de 8 horas, bloqueo 5 fallos / 15 minutos. Son valores míos, no del SRS.
- **O-5 · Retirar HTTP Basic.** *Recomiendo retirarlo* (ver la sección de pruebas que se reemplazan). Implica que las variables `MESA_APROBADOR_*` desaparecen de `.env.example`.
- **O-6 · «Mis solicitudes» en la API (§5).** *Recomiendo incluirla:* es lo único que hace funcional «Mis tickets» con datos reales sin inventar un ciclo Remedy. Si no, «Mis tickets» y «Detalle» quedarían enteros como ejemplo.
- **O-7 · Quién aprueba.** *Recomiendo solo TI* (el sistema de diseño dice que Supervisor no gestiona tickets de otros; el SRS solo dice «agente de la mesa»). Si quieres que Supervisor también apruebe, cambia la tabla de §3.
