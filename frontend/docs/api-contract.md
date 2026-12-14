# Contrato del frontend con el backend (`Api`)

**Fuente de verdad:** las specs 006-api-http (rutas, JSON, códigos de error), 007-sesiones-y-roles (cuentas, sesión por cookie, roles, lista de mis solicitudes) y 008-cerrar-ticket (tickets registrados y su cierre), conservadas fuera del repo. **Si este documento y la spec difieren, manda la spec.** Aquí solo queda cómo la usa el frontend.

**Estado (2026-12-07):** el cliente real (`src/api/http-api.ts`) está **implementado** y **probado con respuestas simuladas** (`page.route` y `fetch` falso), incluidas las rutas de sesión y `GET /api/hilos`. El cierre de tickets (spec 008) se probó además en un navegador contra el servidor real local con agentes simulados (`diseno/evidencia/cierre-recorrido.txt`). **No se ha probado la cookie `Secure` detrás de Cloud Run.** Las reglas de aprobación, vencimiento y folio (BR-6, BR-7, BR-11, FR-25, D-03) son del backend y de el SRS (conservado fuera del repo).

**Qué cliente se usa:**

| Entorno | Cliente |
| --- | --- |
| Producción (`npm run build`) | **Real.** El simulado y sus datos no entran al paquete (hay una prueba) |
| Desarrollo (`npm run dev`) y pruebas | Simulado, con `?escenario=...` |
| Desarrollo con `?api=real` | Real, con proxy de `/api/` a `http://localhost:8080` |

El cliente simulado **ya no es el cliente por omisión** de la aplicación. La fuente de verdad de los tipos es `src/domain/`; la interfaz es `src/api/api.ts`.

## Cómo lo usa el cliente real

| Operación | Ruta | Errores |
| --- | --- | --- |
| `listarPorAprobar` | `GET /api/mesa/solicitudes` | Cualquiera → estado de error de la lista con «Reintentar» |
| `leerBorrador` | `GET /api/mesa/solicitudes/{id}` | 404 → `null` (vuelve a la lista y la recarga); otro → estado de error de la lista |
| `aprobar` / `rechazar` | `POST …/aprobar`, `…/rechazar` | Cualquiera → «No pudimos registrar tu decisión.», la ventana sigue abierta. `aprobar` lleva cuerpo `{ impacto, urgencia, categoria?, subcategoria? }` solo en un borrador manual; `422 requiere_impacto_y_urgencia`, `categoria_invalida`, `faltan_datos_de_la_categoria` o `ajuste_no_permitido` |
| `leerCatalogo` | `GET /api/catalogo` | Cualquiera → error con «Reintentar» |
| `enviarFormulario` | `POST /api/hilos/{id nuevo}/formulario` con `{ id_mensaje, hilo_origen, categoria, subcategoria, valores }` | `422 faltan_datos`, `demasiado_largo` o `campo_no_permitido` con `campos`; `409 formulario_no_disponible` o `hilo_en_uso`; `404` si el hilo no es de la cuenta. Reintentar lo mismo repite los dos ids |
| `leerResultado` | Respuesta guardada del `POST`; si no, `GET …/resultado` | 404 → `null`; otro → error con «Reintentar» |
| `leerHilo` | `GET /api/hilos/{id}` | Cualquiera → error con «Reintentar» |
| `enviarMensaje` | `POST /api/hilos/{id}/mensajes` | `409 hilo_interrumpido` → aviso propio que manda a recargar; otro → «No pudimos enviar tu mensaje. Inténtalo de nuevo.». En ambos se conserva el texto. Más de 4000 caracteres (se cuentan caracteres) ni siquiera se envía: «Enviar» queda deshabilitado con su motivo |
| `detener`, `adjuntar` | No existen | Controles desactivados (`capacidades`) |
| `listarTickets` | `GET /api/mesa/tickets` | Cualquiera → estado de error con «Reintentar» |
| `leerMetricas` | `GET /api/supervisor/metricas` (solo rol `supervisor`) | Cualquiera → «No pudimos cargar las cifras.» y «Reintentar» |
| `leerTicket(folio)` | `GET /api/mesa/tickets/{folio}` | 404 → `null` (vuelve a `/ti`); otro → estado de error de la lista |
| `cerrarTicket(folio, solucion)` | `POST /api/mesa/tickets/{folio}/cerrar` con `{ solucion }` | 409 → `ya_cerrado`; 422 → `solucion_invalida`; otro → «No pudimos cerrar el ticket.», se conserva lo escrito |

- `fetch` con `credentials: "same-origin"`. **La sesión es una cookie** (`HttpOnly`, `SameSite=Strict`) que pone el servidor; el frontend nunca la lee ni guarda nada de la sesión en `localStorage` o `sessionStorage`. **Excepciones, solo preferencias que no son datos de nadie:** `ariadna.modo` (`oscuro`, tema; Q-17) y `ariadna.aviso-datos` (la fecha AAAA-MM-DD en que se pulsó «Entendido» en el aviso de datos personales del chat, para mostrarlo una vez al día; Q-50). Si el almacenamiento está bloqueado o el valor no es válido, la app arranca igual y el aviso se muestra. HTTP Basic **ya no existe** (spec 007 §6): la pantalla «Inicia sesión» (`/acceso`) lo reemplaza.
- **Sin tiempo límite de cliente** (spec §8).
- El id del hilo es un UUID: `/chat`, `/chat/nuevo` o un id que no sea UUID abren un hilo nuevo. Cada mensaje lleva `id_mensaje`; reintentar el mismo texto repite el id (solo en memoria: se pierde al recargar).
- Con `datos.avisado = false`, el aviso fijo no dice «ya avisé» (D-17, P-8).

## Sesión y roles (spec 007)

| Operación `Api` | Ruta | Resultado | Errores |
| --- | --- | --- | --- |
| `iniciarSesion(correo, clave)` | `POST /api/sesion` | `Sesion { nombre, correo, rol, expiraEn }` | `ErrorDeAcceso` `credenciales_invalidas` (401) o `demasiados_intentos` (429); la pantalla muestra siempre el mismo texto para credenciales malas |
| `sesionActual()` | `GET /api/sesion` | `Sesion` o `null` (401) | Otro → `ErrorDeApi` |
| `renovarSesion()` | `POST /api/sesion/renovar` | `Sesion` con nuevo `expiraEn` | Es el «Seguir conectado» del aviso de expiración |
| `cerrarSesion()` | `DELETE /api/sesion` | — (204) | — |
| `listarMisSolicitudes()` | `GET /api/hilos` | `SolicitudPropia[]` (`id`, `estado`, `referencia?`, `folio?`, `resumen \| null`, `actualizadoEn`, y `cerradoEn?`, `solucion?` si TI ya cerró el ticket) | Cualquiera → estado de error con «Reintentar» |

- **El rol sale de la sesión del servidor.** El frontend solo lo usa para decidir qué pantalla pintar (`src/rutas.ts`): `usuario`, `ti` y `supervisor`. Esa tabla es comodidad, **no seguridad**: lo que protege los datos es la API (`401 sin_sesion`, `403 sin_acceso`).
- **Sin sesión** en una ruta privada: se recuerda el destino en memoria y se va a `/acceso`. Tras iniciar sesión se vuelve al destino o, si no había, a `/inicio`. Con sesión, `/` y `/acceso` llevan a `/inicio`.
- **Rol equivocado** (p. ej. un Usuario en `/mesa/solicitudes`): tarjeta «Sin acceso» dentro del armazón. Una ruta desconocida muestra la pantalla 404.
- **Vencimiento:** el cliente calcula el aviso 2 minutos antes de `expiraEn` y el cierre en `expiraEn` (`core/vigilancia.ts`; los temporizadores se parten en tramos porque `setTimeout` desborda a 2^31-1 ms). Al vencer se muestra «Tu sesión expiró» en `/acceso`.
- **Una respuesta 401 o 403 a mitad de una operación** avisa a la aplicación (`alSinSesion`, `alSinAcceso`) y se lanza `ErrorDeAcceso`; no se reintenta. Como no se guarda texto del usuario en ningún almacenamiento, **un mensaje del chat escrito y no enviado se pierde si la sesión vence** (supuesto S4; ver el registro de la tarea frontend-prototipo-completo, fuera del repo).
- **Lista «Mis tickets»:** agrupa los 17 estados en cuatro situaciones (conversación, en revisión, registrada, no registrada) solo para mostrarlos; no es un ciclo de vida de Remedy y el frontend no calcula nada de negocio. `GET /api/hilos` trae las 50 más recientes; «Detalle del ticket» solo encuentra un ticket dentro de ese conjunto (si no está, es 404).
- **Ticket cerrado (spec 008):** el hilo sigue llegando como `aprobada`; la pastilla «Ticket cerrado» sale de `cerradoEn`. Cuenta como «registrada».
- **Tickets de TI (spec 008):** `/ti` y `/ti/:folio`, solo rol `ti`. `estado` es `nuevo` o `cerrado`. La lista trae hasta 50 en el orden del servidor: primero los `nuevo` y, en cada grupo, los más recientes. Cerrar es definitivo: la pantalla pide confirmación nombrando el folio. La solución (hasta 1000 caracteres) llega de vuelta ya enmascarada. La lista trae los 50 más recientes.
- **Mock (solo desarrollo y pruebas):** `?rol=usuario|ti|supervisor|ninguno` (por omisión `ti`) fija la sesión simulada; `?vida=<segundos>` fija cuánto dura. Con `?api=real` se usa el cliente real.

## Operaciones de la interfaz `Api`

| Operación | Entrada | Salida | Errores |
| --- | --- | --- | --- |
| `listarPorAprobar()` | — | `Solicitud[]`, el que vence antes primero | `ErrorDeApi` → la lista muestra «No pudimos cargar las solicitudes por aprobar.» y «Reintentar» |
| `leerBorrador(id)` | id del borrador | `Borrador` o `null` si no existe | `null` → se vuelve a la lista |
| `aprobar(id, ajuste?)` / `rechazar(id)` | id; `ajuste` solo en un borrador manual | `Resultado` | `ErrorDeApi` → la ventana sigue abierta, no se decide nada y se avisa |
| `leerResultado(id)` | id | `Resultado` o `null` si aún no hay decisión | `null` → se vuelve a la lista |
| `leerHilo(hilo)` | id del hilo | `Hilo` | — |
| `enviarMensaje(hilo, texto, { adjuntos?, signal? })` | texto del usuario | `Hilo` completo, ya con la respuesta | `AbortError` si se detuvo; `ErrorDeApi` → se conserva el texto y se avisa |
| `leerMetricas()` | — | `Metricas` (`src/domain/metricas.ts`): solo agregados de la empresa; sin solicitudes, textos, folios ni identificadores | `ErrorDeApi` → la pantalla avisa y ofrece «Reintentar» |
| `detener(hilo)` | id del hilo | `Hilo` en su estado anterior | — |
| `adjuntar(hilo, archivo)` | `{ name, type, size }` | `{ nombre }` | — |

## Lo que el frontend espera de los datos

- **El frontend no decide nada de negocio.** Muestra lo que recibe: la prioridad, la fecha límite, el folio y el estado del hilo vienen calculados (BR-3, BR-5). Que el modelo proponga y las reglas decidan es del backend.
- **Formulario manual (spec 015):** se ofrece solo si el hilo trae `datos.formularioDisponible`. Cada conversación fallida admite un solo envío: después desaparece el dato y un segundo envío es `409 formulario_no_disponible`. El borrador manual llega con `manual: true`, `prioridad`, `impacto`, `urgencia` y `fechaLimite` en `null`, las `opciones` (cada par de impacto y urgencia con su `prioridad` y si `transfiere`) y las `categorias` permitidas. El cliente no calcula ninguna prioridad. En la lista, `Solicitud.prioridad` es `null`.
- **Una sola decisión por borrador.** Si el backend recibe una segunda, responde `Resultado` de tipo `ya_decidida` (con la decisión, el folio si lo hubo y un texto de «cuándo»). El frontend la muestra tal cual; la pantalla además evita enviar dos veces con un doble clic.
- **Resultados:** `aprobada { folio }`, `rechazada`, `transferida` (sin folio), `llego_tarde`, `ya_decidida { decision, folio?, cuando }`. El folio llega **solo** con `aprobada` o con `ya_decidida` aprobada. Antes de aprobar, el hilo trae una referencia provisional (`datos.referencia`), nunca un folio (BR-11).
- **Fechas** en ISO 8601 con zona. El frontend las muestra en America/Mexico_City.
- **Tiempo restante:** `Solicitud.venceEn` es el instante de vencimiento; el frontend calcula «Vence en …» con su reloj. Si el reloj del equipo difiere del servidor, el texto será impreciso: pendiente de decidir si el backend manda también la hora del servidor.
- **Hilo:** `estado` es uno de los 17 de `ESTADOS_DE_HILO`; `mensajes` trae el contenido ya **enmascarado**; `opciones` son las pastillas de respuesta; `avisoFijo` («emergencia» o «escalamiento») no se quita una vez puesto (BR-15); un hilo `hilo_cerrado` no se reabre.
- **Advertencia de credencial (spec 011):** si se ocultó una contraseña, `mensajes` trae antes de la respuesta otro mensaje de `ariadna` con `id` terminado en `:aviso`. No se añade en una emergencia.
- **Datos personales (BR-9, P-2):** el frontend **no** envía ni espera datos personales sin enmascarar. Las marcas llegan como `[NOMBRE]`, `[TEL]`, `[EXT]`, `[CORREO]`, `[EMPLEADO]`, `[RFC]`, `[CURP]`, `[NSS]`, `[CLABE]`, `[TARJETA]`, `[CLAVE]`; el cliente las convierte en chips y nunca intenta recuperar el valor. No se guarda texto del usuario en `localStorage` ni `sessionStorage` (hay una prueba).
- **El texto del usuario es un dato (BR-10):** siempre se escapa al pintarlo; nunca se interpreta como HTML ni como instrucción.
- **Adjuntos:** desactivados en el cliente real: la API no los recibe y una imagen puede traer datos personales (Q-13). El cliente simulado los conserva para las pantallas del canvas (PNG o JPG, hasta 5 MB).

## Pantallas con datos de ejemplo («Fuera de V1»)

Mi equipo **no tiene API** (spec 007, «Fuera de alcance»). Se pinta con datos sintéticos de `src/ejemplos/fuera-de-v1.ts` y lleva el rótulo «Fuera de V1 · Datos de ejemplo». No lee ni escribe nada. Supervisor · Seguimiento del agente ya no está aquí: muestra cifras reales de `GET /api/supervisor/metricas` (SDD 016), definidas en `diseno/metricas.md`. El cierre de tickets ya es real (spec 008); el correo C6 **no está implementado** (envío externo: sería SDD).

## Lo que este contrato no define

- Cómo se calcula la prioridad, cuándo vence un borrador, cuándo nace el folio ni cuándo se avisa al usuario: es del backend.
- Paginación: la spec no la tiene.

## Cliente simulado (solo pruebas y diseño)

`crearApiSimulada({ escenario })` sirve los datos del canvas. Escenarios por URL: `?escenario=normal | vacia | error | lento | tarde | ya-decidida | sin-sesion | sin-acceso | bloqueada | ticket-cerrado`. **Es un doble de prueba**, no la lógica de Ariadna: no implementa BR-11 ni FR-25; solo lleva un folio consecutivo desde `ALFA-TI-2026-000123` para que las pantallas tengan qué mostrar. Los datos son sintéticos (BR-12).
