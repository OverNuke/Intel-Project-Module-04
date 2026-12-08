# Spec: API HTTP y servidor web de Ariadna (006)

**Estado:** borrador. Keff autorizó (2026-12-07, solo para esta entrega) escribir spec, plan y tareas sin esperar su OK. Lo dudoso va como **supuesto** (sección «Supuestos»).
**Categoría de todo lo de aquí:** **diseñado**. Lo implementado y probado se anota en `tareas.md`.
**Rama:** `sdd/api-http`, creada desde `main` en `d272daf`. **Otra sesión puede leer este archivo sin cambiar de rama:** `git show sdd/api-http:sdd/cambios/006-api-http/spec.md`.

**Nota (SDD 007, 2026-12-07):** la identidad pasó de HTTP Basic a cuentas con sesión. Esa spec reemplaza los criterios A5, A6, A7, A20 y A21 de aquí; el resto sigue vigente. Detalle en `sdd/cambios/007-sesiones-y-roles/spec.md`.

## Problema

Ariadna solo se puede usar desde la consola. El frontend ya existe (`frontend/`, contrato en `frontend/docs/api-contract.md`) pero habla con un cliente simulado. Hace falta una API HTTP que lo conecte, que sirva el frontend compilado desde el mismo proceso y que controle quién aprueba. La API se adapta a lo que el frontend pinta; lo que no se puede queda como diferencia.

## Requisitos afectados (BR/FR/NFR)

BR-5, BR-7, BR-9, BR-10, BR-11, BR-12, BR-13, BR-14, BR-15, BR-16, BR-18 · FR-11, FR-19, FR-20, FR-22, FR-23, FR-24, FR-25, FR-26, FR-27 · NFR-5, NFR-31 · D-03, D-17, D-51, D-52 · P-1, P-2, P-8. **No se cambia ningún BR.**

## Comportamiento esperado

### 1. Reglas generales

- Todo bajo `/api`, entrada y salida JSON en UTF-8. Las claves son **exactamente** las de los tipos de `frontend/src/domain/` (camelCase). Las respuestas de `/api` llevan `Cache-Control: no-store`.
- Todo `{id}` es un UUID `8-4-4-4-12` validado con expresión regular (se acepta en mayúsculas y se pasa a minúsculas). Cualquier otro valor: **404**.
- Errores: el cuerpo es **siempre** `{"error": "<codigo>"}`. Sin textos de excepción, sin trazas, sin datos del usuario.
- **No existen** `registrar`, `detener` ni `adjuntar`. El único camino a `registrar_ticket` es el nodo del grafo tras una aprobación (BR-11, D-03).
- Fechas: ISO 8601 con zona; pueden llevar microsegundos (`2026-12-08T10:38:44.440206-06:00`).

| Código HTTP | `error` | Cuándo |
| --- | --- | --- |
| 401 | `no_autorizado` | Rutas de la mesa sin credenciales o con credenciales malas. Cabecera `WWW-Authenticate: Basic realm="Mesa de TI", charset="UTF-8"` |
| 403 | `origen_no_permitido` | Aprobar o rechazar desde otro origen web |
| 404 | `no_existe` | `{id}` que no es UUID, solicitud inexistente o ya no pendiente, ruta inexistente |
| 404 | `sin_decision` | `GET …/resultado` de una solicitud que sigue pendiente |
| 405 | `metodo_no_permitido` | Método no admitido |
| 409 | `hilo_interrumpido` | Un nodo falló antes y el hilo quedó a medias. Un mensaje de emergencia o escalamiento no lo recibe: se atiende (§6) |
| 409 | `id_mensaje_en_otro_hilo` | Ese `id_mensaje` ya se usó en otro hilo |
| 409 | `no_espera_aprobacion` | La fila está pendiente pero el hilo no espera aprobación (inconsistencia) |
| 422 | `entrada_invalida` | Cuerpo que no es el esperado, `texto` vacío (o solo espacios) o de más de 4000 caracteres, campos extra |
| 429 | `demasiados_intentos` | Demasiadas credenciales fallidas desde esa IP. Cabecera `Retry-After` |
| 500 | `interno` | Cualquier otra falla |

### 2. Rutas

| Método y ruta | Acceso | Responde |
| --- | --- | --- |
| `POST /api/hilos/{id}/mensajes` | abierta | `Hilo` |
| `GET /api/hilos/{id}` | abierta | `Hilo` |
| `GET /api/mesa/solicitudes` | Basic | `Solicitud[]` |
| `GET /api/mesa/solicitudes/{id}` | Basic | `Borrador` |
| `POST /api/mesa/solicitudes/{id}/aprobar` | Basic | `Resultado` |
| `POST /api/mesa/solicitudes/{id}/rechazar` | Basic | `Resultado` |
| `GET /api/mesa/solicitudes/{id}/resultado` | Basic | `Resultado` |
| `GET /api/salud` | abierta | `{"estado":"ok","agentes":"gemini"}` (o `"simulados"`) |

#### 2.1 `POST /api/hilos/{id}/mensajes`

El `{id}` del hilo lo genera el cliente (`crypto.randomUUID()`).

```json
{ "id_mensaje": "6f1c2a9e-3b7d-4c55-9a10-2f0c7e5b8d41", "texto": "No puedo conectarme a la VPN desde casa." }
```

- `id_mensaje`: UUID que genera el cliente, **uno por mensaje**; si reintenta, repite el mismo. Es la idempotencia (BR-7, FR-26): un `id_mensaje` repetido no vuelve a procesarse y responde el hilo tal como está.
- `texto`: 1 a 4000 caracteres.
- La petición queda abierta hasta tener la respuesta (diseño síncrono; ver §8).

Respuesta **200**: el `Hilo` completo, ya con la respuesta.

#### 2.2 `GET /api/hilos/{id}`

Respuesta **200**: el `Hilo`. Un UUID que nunca se ha usado devuelve un hilo vacío (no es 404, porque la pantalla de chat lo lee al abrirse). Si hay un envío en curso en ese hilo, la lectura espera a que termine.

#### 2.3 Forma de `Hilo`

```json
{
  "id": "0b8e6a52-7c1f-4f0e-8f2c-9d3a4b5c6d7e",
  "estado": "en_revision",
  "mensajes": [
    { "id": "6f1c…8d41:usuario", "autor": "usuario", "contenido": ["Soy ", { "marca": "NOMBRE" }, ", no conecta la VPN."] },
    { "id": "6f1c…8d41:ariadna", "autor": "ariadna", "contenido": ["Tu solicitud está completa. Un agente de TI la revisará y te aviso el resultado."] }
  ],
  "opciones": [],
  "datos": {
    "extensionEmergencias": "100",
    "referencia": "PROV-0001",
    "borradorEnChat": false
  }
}
```

- `contenido` ya viene partido en `Fragmento[]`: texto y `{"marca": …}`. Solo texto **enmascarado** (BR-9).
- `avisoFijo` (`"emergencia"` o `"escalamiento"`) aparece **solo** si hubo ese riesgo, y no desaparece nunca (BR-15). Si hubo ambos, manda emergencia.
- `datos.extensionEmergencias`: solo dígitos (el texto del frontend ya escribe «ext.»).
- `datos.escalamiento`: `{"tipo": "un asunto legal", "contacto": "Jurídico"}`; nunca una dirección de correo (P-1).
- `datos.avisado` (campo **extra**, solo con `avisoFijo`): `false` si el aviso a la persona **no** se pudo enviar (D-17, P-8).
- `datos.referencia`: desde que existe una aprobación. `datos.folio`, `datos.prioridad` y `datos.fechaLimite`: **solo** si el ticket se registró (BR-11).
- `opciones` es siempre `[]`.
- El mensaje de la decisión (aprobado, rechazado, sin respuesta en 24 h) llega como un mensaje de Ariadna con `id` `"<id_hilo>:decision"`.

Ejemplo aprobado (fragmento): `"estado": "aprobada", "datos": {"extensionEmergencias": "100", "referencia": "PROV-0001", "folio": "ALFA-TI-2026-000001", "prioridad": "Media", "fechaLimite": "2026-12-10T10:00:00-06:00", "borradorEnChat": false}`.

#### 2.4 `GET /api/mesa/solicitudes`

Antes de listar se ejecuta la expiración (FR-25). Ordena el que vence antes primero. `200`:

```json
[
  {
    "id": "3d2f0c11-5a9b-4e7d-9c62-1f8a0b7e4d23",
    "referencia": "PROV-0001",
    "resumen": "[Red y VPN] No conecta a la VPN — desde casa",
    "categoria": "Red y VPN",
    "prioridad": "Media",
    "venceEn": "2026-12-08T10:00:00-06:00"
  }
]
```

- `id` es un UUID propio de la solicitud, **distinto del id del hilo**: la mesa no conoce la llave del chat del usuario.
- `prioridad`: `"Crítica" | "Alta" | "Media" | "Baja"` (en la práctica no hay críticas: se transfieren, D-05).
- Nunca trae folio ni contacto.

#### 2.5 `GET /api/mesa/solicitudes/{id}`

`200` solo si sigue pendiente; si no existe o ya se decidió o venció, `404 no_existe`.

```json
{
  "id": "3d2f0c11-5a9b-4e7d-9c62-1f8a0b7e4d23",
  "referencia": "PROV-0001",
  "categoria": "Red y VPN",
  "subcategoria": "VPN",
  "impacto": "Medio",
  "urgencia": "Media",
  "prioridad": "Media",
  "fechaLimite": "2026-12-10T10:00:00-06:00",
  "resumen": "[Red y VPN] No conecta a la VPN — desde casa",
  "descripcion": [
    { "etiqueta": "Qué ocurre", "valor": ["no conecta a la VPN"] },
    { "etiqueta": "Dónde", "valor": ["desde casa"] },
    { "etiqueta": "Desde cuándo", "valor": ["desde esta mañana"] },
    { "etiqueta": "Impacto", "valor": ["no puede trabajar"] },
    { "etiqueta": "Ya intentó", "valor": null }
  ],
  "venceEn": "2026-12-08T10:00:00-06:00"
}
```

Siempre las cinco etiquetas, en ese orden; `null` cuando el borrador dice «No indicado». `id` es un campo extra respecto al tipo `Borrador`.

#### 2.6 `POST …/aprobar` y `POST …/rechazar`

Sin cuerpo (si lo hay, se ignora: **el rol del aprobador lo pone el código** desde `config.aprobador_rol`, D-52). `200`, uno de:

```json
{ "tipo": "aprobada", "folio": "ALFA-TI-2026-000001" }
{ "tipo": "rechazada" }
{ "tipo": "llego_tarde" }
{ "tipo": "ya_decidida", "decision": "aprobada", "folio": "ALFA-TI-2026-000001", "cuando": "Hoy · 10:42, desde la mesa de TI" }
{ "tipo": "ya_decidida", "decision": "rechazada", "cuando": "7 dic · 10:42, desde la mesa de TI" }
```

- Una sola decisión por solicitud; la segunda recibe `ya_decidida`.
- Si venció (llegó tarde, o el barrido ya la había expirado): `llego_tarde`, sin ticket ni folio (A27).

#### 2.7 `GET …/resultado`

`200` con `aprobada`, `rechazada` o `llego_tarde`; `404 sin_decision` si sigue pendiente; `404 no_existe` si no existe. **No** devuelve `ya_decidida` (el servidor no sabe quién pregunta).

### 3. Quién aprueba

- HTTP Basic en `/api/mesa/*` y en las páginas `/mesa` y `/mesa/*`. Usuario y clave: `MESA_APROBADOR_USUARIO` y `MESA_APROBADOR_CLAVE`.
- El servidor **no arranca** si falta alguna, si la clave tiene menos de 12 caracteres o si el usuario contiene `:`. El mensaje nombra la variable, nunca el valor.
- Comparación con `hmac.compare_digest`.
- Límite: 5 credenciales fallidas por IP en 60 s; desde ahí, **429** para toda petición con credenciales de esa IP (también las correctas) hasta que la ventana avance. Una petición sin credenciales no cuenta como intento.
- **Origen:** como el navegador manda las credenciales Basic solo, aprobar y rechazar se niegan (403) si la petición viene de otro sitio (`Sec-Fetch-Site` distinto de `same-origin`/`none`; sin esa cabecera, `Origin` distinto de `Host`). Es una decisión añadida a las de partida, contra la falsificación de peticiones entre sitios.
- Las rutas del chat no piden identidad, **no pueden aprobar** y no leen borradores de la mesa.
- El contacto del solicitante es sintético: `ARIADNA_CONTACTO_SOLICITANTE`, por omisión `solicitante@alfa.example`. La API **nunca** lo devuelve.

### 4. Los 17 estados del hilo

Una función pura `estado_de_hilo(...)` en `aplicacion/` decide el estado.

| Estado | Etiqueta | Con qué datos (o por qué no) |
| --- | --- | --- |
| `procesando` | solo del cliente | El `POST` es síncrono y el `GET` espera: el servidor nunca responde a medias |
| `seguimiento` | sale del backend | Pausa de tipo pregunta; o terminó en `entrada_vacia`; o hilo vacío |
| `en_revision` | sale del backend | Pausa de tipo aprobación y `ahora < vence_en` |
| `aprobada` | sale del backend | `resultado=registrado` (folio, prioridad, fecha límite) |
| `rechazada` | sale del backend | `resultado=rechazado` |
| `sin_respuesta_24h` | sale del backend | `resultado=expirado`, o pausa de aprobación con `ahora >= vence_en` |
| `emergencia` | sale del backend | `motivo=emergencia` |
| `escalamiento` | sale del backend | `motivo=escalamiento` |
| `prioridad_critica` | sale del backend | `motivo=prioridad_critica` |
| `preguntas_agotadas` | sale del backend | `motivo=preguntas_agotadas` |
| `pidio_persona` | **el backend no lo puede producir** | Ningún código detecta que el usuario pida una persona (BR-14a) |
| `confidencial` | **el backend no lo puede producir** | Ningún código transfiere por información confidencial (BR-19, FR-45) |
| `falla_modelo` | sale del backend | `motivo=falla_modelo` o `formato_invalido` |
| `area_distinta` | sale del backend | `resultado=limite` y `ruta` distinta de `fuera_de_alcance` |
| `fuera_de_alcance` | sale del backend | `resultado=limite` y `ruta=fuera_de_alcance` |
| `bloqueado` | sale del backend | `resultado=bloqueado` |
| `hilo_cerrado` | sale del backend | Ya se respondió «Esa solicitud ya está cerrada»; o el hilo quedó a medias; o `motivo=categoria_sensible` |

Casos que no tienen estado propio:

- `categoria_sensible` (usa el mismo texto que «pidió una persona», pero el usuario no la pidió) → `hilo_cerrado`, que es lo cierto: ese hilo terminó.
- `servicio_no_disponible` y `limite_de_pasos` dejan el hilo a medias: todo envío posterior daría 409 → `hilo_cerrado` (desactiva el campo de mensaje). El texto de Ariadna sigue en `mensajes`.
- Un hilo cerrado no se reabre. Un aviso de emergencia o escalamiento sale de la tabla `activaciones` y no se quita aunque cambie el estado (BR-15).

### 5. Datos nuevos en `mesa.db`

- `aprobaciones`: `id_solicitud` y `referencia` (se escriben al abrir la aprobación) y `resumen`, `categoria`, `prioridad` (justo después, en el mismo nodo). La lista de la mesa solo muestra filas ya completas.
- `referencias (empresa_id, ultimo)`: consecutivo de `PROV-NNNN` (cuatro dígitos como mínimo, por empresa). **No es un folio.**
- `mensajes_recibidos`: `texto_enmascarado` y `resultado`, para reconstruir la conversación. Solo texto enmascarado.
- **Migración idempotente:** `ALTER TABLE … ADD COLUMN` solo si la columna falta; las bases en disco no se rehacen. Las aprobaciones abiertas antes de la migración no tienen `id_solicitud` y **no aparecen en la web** (se pueden decidir por consola; vencen en 24 h).
- Cambios mínimos fuera de `api/`: el puerto gana `describir_aprobacion(empresa_id, id_hilo, resumen, categoria, prioridad)` y el nodo `avisar_aprobador` lo llama justo después de `abrir_aprobacion` (la firma de esta no cambia, para no romper los dobles de prueba que ya existen); `enviar_mensaje` guarda el texto enmascarado y el resultado; `expirar_pendientes` acepta un candado por hilo. La forma del grafo y el contrato del estado **no** cambian.

### 6. Emergencia y escalamiento en un hilo cerrado o a medias (choque con el SRS)

Hoy un mensaje sobre un hilo terminado responde «Esa solicitud ya está cerrada» **sin evaluar riesgo** (DP-14 de la spec 003), y sobre un hilo a medias lanza error. BR-13, BR-18 y la sección 4.2 del SRS piden evaluar **cada** mensaje del hilo. **Manda el SRS:** si las listas detectan emergencia o escalamiento, se usa la misma corrida auxiliar que DP-15 (`{id_hilo}:riesgo`) y el usuario recibe la respuesta de riesgo. El hilo no se reabre. Sin riesgo, DP-14 sigue igual. Efecto secundario aceptado: la fila de `medicion` de ese hilo queda con la corrida de riesgo.

### 7. Simultaneidad

- Un solo proceso; endpoints síncronos en el grupo de hilos de FastAPI, ampliado a 100.
- Un candado **por hilo de conversación**, compartido por mensajes, lectura, aprobar, rechazar y expirar. Hilos distintos corren a la vez. Además, un candado por `id_mensaje`.
- `MesaDB` comparte una conexión (`check_same_thread=False`) entre hilos: se le pone un candado reentrante y `journal_mode=WAL` con `busy_timeout`. El checkpointer (`SqliteSaver`) ya tiene candado y WAL; solo se fija `busy_timeout`.
- Un solo proceso servidor por carpeta de datos (los candados viven en memoria).

### 8. Tiempo máximo de respuesta

FR-27 espera 10 + 30 + 60 = **100 s por llamada de agente**, no por mensaje. Un mensaje puede encadenar hasta 5 (Enrutador, Validador, Clasificador y Redactor dos veces): **500 s solo de esperas**, más lo que tarde cada intento del modelo y hasta 19 s de Nager.Date. Además, el cliente de Gemini **no tiene tiempo límite por llamada** (`timeout=None`), así que en el código **no hay una cota superior**.

**El cliente no debe cortar antes de 10 minutos.** Con el modelo caído desde la primera llamada, lo normal es algo más de 100 s y una transferencia. Si el cliente corta, el servidor sigue procesando: al reintentar con el mismo `id_mensaje` recibe el resultado sin duplicar.

### 9. Un solo servidor

- El mismo proceso sirve `frontend/dist`: `/` y las rutas de página `/chat/…` y `/mesa/…` devuelven `index.html` (`/mesa` con la autenticación). Los archivos que existen en `dist` se sirven tal cual. `/api/…` nunca cae al respaldo.
  *(Actualizado por ODD `frontend-prototipo-completo`, D-1 opción A: cualquier ruta GET de página desconocida devuelve también `index.html`, para que el enrutador del frontend muestre su pantalla 404. Siguen dando 404 de servidor `assets/*` y las rutas cuyo último segmento lleva punto; `/api/…` sin sesión sigue en 401. Desde el SDD 007 las páginas `/mesa/…` ya no piden HTTP Basic.)*
- Solo se sirven los archivos listados al arrancar (sin recorridos de directorio). Si se recompila el frontend, hay que reiniciar.
- Sin `frontend/dist`, arranca solo con la API y lo dice en una línea.
- Cabeceras: `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY` y una CSP restringida al propio origen (`style-src-attr 'unsafe-inline'` por un `style=` del esqueleto de la mesa; `img-src data:` por el favicon).

### 10. Arranque y variables

```
cd backend
uv run --env-file .env uvicorn ariadna.api:crear_app --factory --host 0.0.0.0 --port 8080
```

| Variable | Obligatoria | Uso |
| --- | --- | --- |
| `MESA_APROBADOR_USUARIO` | sí | Usuario de la mesa |
| `MESA_APROBADOR_CLAVE` | sí (≥ 12) | Clave de la mesa |
| `ARIADNA_CONTACTO_SOLICITANTE` | no | Contacto sintético; por omisión `solicitante@alfa.example` |
| `ARIADNA_AGENTES` | no | `gemini` (por omisión) o `simulados`. Otro valor impide arrancar |

- `simulados` es **solo** para pruebas de carga y diagnóstico: agentes que siempre responden lo mismo, sin red. Al arrancar imprime un aviso visible.
- No se usa `ARIADNA_PUERTO`: el puerto lo da `--port`.
- Los datos quedan en `backend/estado-api/` (`*.db` ya está en `.gitignore`).
- `--port` y `--host` los decide quien despliega. Con `--no-access-log` los ids de hilo no quedan en el registro de acceso.

### 11. Dependencias

Solo `fastapi` y `uvicorn`, en versión exacta; `backend/requirements.txt` regenerado con `uv export`.

## Criterios de aceptación (Dado / cuando / entonces)

| # | Dado / cuando | Entonces |
| --- | --- | --- |
| A1 | Un mensaje completo de VPN por `POST` | `200`, `estado=en_revision`, `datos.referencia=PROV-0001`, sin `folio` |
| A2 | El mismo `id_mensaje` otra vez | Mismo hilo, sin llamar de nuevo a los agentes |
| A3 | `texto` vacío, de 4001 caracteres o campos extra | `422 entrada_invalida`; el texto enviado no aparece en el cuerpo |
| A4 | `{id}` que no es UUID | `404` |
| A5 | `/api/mesa/*` sin credenciales o con malas | `401` con `WWW-Authenticate: Basic` |
| A6 | 5 intentos fallidos y otro más | `429`; pasados 60 s, vuelve a funcionar |
| A7 | Falta una variable de la mesa o la clave es corta | No arranca; el mensaje nombra la variable y no el valor |
| A8 | Aprobar | Un ticket y un folio; el hilo pasa a `aprobada` con folio, prioridad y fecha |
| A9 | Aprobar dos veces | La segunda recibe `ya_decidida` |
| A10 | Rechazar | Sin ticket ni folio; hilo `rechazada` |
| A11 | Decidir después de 24 h | `llego_tarde`, sin ticket |
| A12 | Mensaje con datos personales sintéticos | Ninguna respuesta de la API los contiene, ni el contacto |
| A13 | Emergencia mientras espera aprobación y en un hilo cerrado | `avisoFijo=emergencia` y no se quita |
| A14 | 20 hilos a la vez | Sin errores |
| A15 | 5 mensajes simultáneos con el mismo `id_mensaje` | Una sola respuesta y una sola corrida de agentes |
| A16 | Dos aprobaciones simultáneas | Un ticket, un folio y la otra `ya_decidida` |
| A17 | Aprobar y rechazar a la vez | Una sola decisión |
| A18 | Un agente lento en un hilo | Otro hilo termina mientras el primero sigue |
| A19 | El modelo falla y se agotan las esperas 10, 30 y 60 s | La respuesta llega (reloj inyectado); una prueba con espera real corta |
| A20 | Aprobar desde otro origen con credenciales válidas | `403`, sin ticket |
| A21 | `/api/inexistente` y `/mesa/…` | `404` JSON, y `index.html` solo con credenciales |
| A22 | Base `mesa.db` anterior | Se migra al abrir, sin perder filas; abrir de nuevo no falla |
| A23 | Falla interna | `500 {"error":"interno"}` sin texto de la excepción ni del usuario, tampoco en el registro |

## Fuera de alcance

TLS; identidad del usuario del chat; varios aprobadores o roles; `detener`; adjuntos; opciones de respuesta; paginación; planificador de expiración; detectar «quiero una persona» o información confidencial; despliegue; conectar el frontend (otra sesión).

## Diferencias con el frontend (para quien lo conecte)

1. El id del hilo debe ser un UUID: los de ejemplo (`/chat/en-revision`) dan 404.
2. `Solicitud.id` es un UUID, no la referencia provisional.
3. La pantalla de resultado llama a `leerResultado` y descarta lo que devolvió `aprobar`/`rechazar`: para ver `ya_decidida`, el cliente debe guardar la respuesta del `POST` y servirla desde `leerResultado`.
4. `detener` y `adjuntar` no existen: deben quedar desactivados. Cortar la petición no cancela el trabajo del servidor.
5. `enviarMensaje` debe generar `id_mensaje` y repetirlo al reintentar. `texto` admite 4000 caracteres.
6. `borradorEnChat` siempre es `false`: «Abrir borrador» leería la mesa, y el chat no puede.
7. `opciones` llega vacío; `pidio_persona` y `confidencial` no llegan nunca.
8. **Choque con D-17 y P-8:** `textoEmergencia` y `textoEscalamiento` dicen siempre «ya avisé» / «lo pasé de inmediato», aunque el aviso haya fallado. La API manda el texto real como mensaje de Ariadna y `datos.avisado`; el frontend debería usar uno de los dos. En emergencia y escalamiento el mensaje se verá además del aviso fijo.
9. El texto del aviso fijo escribe «ext. {n}»; la API manda solo dígitos.
10. La ventana del borrador devuelve el foco usando `b.referencia`, pero las filas usan `s.id`: usar `b.id`.
11. «Volver» en el chat navega a `/mesa/solicitudes`, que ahora pide la clave de la mesa.
12. En desarrollo con el proxy de Vite, usar `changeOrigin: false` para que aprobar no dé 403 donde el navegador no manda `Sec-Fetch-Site`.

## Riesgos residuales

1. **Basic sobre HTTP viaja en claro** (base64 no es cifrado). Fuera de `localhost` hace falta TLS delante.
2. **El chat no tiene identidad:** quien conozca el id del hilo lo lee y escribe en él. La llave aparece en la URL y en el registro de acceso.
3. **Sin límite de frecuencia en el chat:** se puede gastar la cuota del modelo, repetir avisos de emergencia con hilos nuevos (H-8) o llenar el grupo de hilos con peticiones lentas.
4. El límite de intentos vive en memoria y es por IP: se reinicia con el proceso y, detrás de un proxy, todos comparten IP.
5. Un solo usuario de mesa compartido: no se sabe **qué persona** aprobó (D-52 guarda el rol).
6. El enmascarado es por patrones (H-6): lo que el Guardian no detecta se guarda y se muestra a la mesa. Lo que redacta el modelo no se vuelve a filtrar.
7. Sin tiempo límite por llamada al modelo (§8). El tamaño total del cuerpo HTTP no se limita antes de leerlo.
8. Un hilo a medias no se recupera: hay que abrir otro.
9. El correo sigue **simulado**.
10. La clave de las páginas `/mesa/…` solo se pide cuando el navegador las carga del servidor; la navegación dentro del frontend no pasa por él. Lo que protege los datos es la autenticación de `/api/mesa/*`.

## Requisito nuevo propuesto al SRS (no se edita: manda él)

- **FR-49 `[PROPUESTA]`:** El sistema deberá ofrecer por HTTP el chat de solicitudes y la aprobación de la mesa. Solo una persona autenticada de la mesa podrá ver los borradores y decidir; el rol del aprobador saldrá de la configuración. Antes de aprobar se mostrará una referencia provisional que no es un folio.
- **FR-50 `[PROPUESTA]`:** Dos acciones simultáneas sobre la misma solicitud no deberán producir más de una decisión ni más de un ticket.
- **Aclaración a BR-13/BR-18 `[PROPUESTA]`:** «cada mensaje del hilo» incluye los que llegan a un hilo cerrado o a medias (§6).
- **Huecos del SRS en código:** BR-14(a) y BR-19/FR-45 no están implementados.

## Supuestos

- **S-1** La rama sale de `d272daf` (el backend es idéntico a `4235dd0`) y vive en la carpeta principal: el worktree anunciado no existía y copiar `.env` está bloqueado por una regla de permisos.
- **S-2** `id` de la solicitud distinto del id del hilo.
- **S-3** `categoria_sensible` y los hilos a medias se pintan como `hilo_cerrado`.
- **S-4** Campos extra `datos.avisado` y `Borrador.id`; el frontend los puede ignorar.
- **S-5** `cuando` dice «desde la mesa de TI» (hay un solo usuario compartido).
- **S-6** La comprobación de origen en aprobar y rechazar.
- **S-7** `sin_respuesta_24h`: además de listar y arrancar, la expiración se aplica al leer un hilo vencido, para que el usuario reciba el aviso.
- **S-8** `backend/.env.example` **no se pudo actualizar**: la configuración global niega leer y editar `.env.*`. Las líneas quedan para que Keff las pegue.

## Preguntas abiertas

Ninguna bloquea. Para después: ¿se implementan BR-14(a) y BR-19? ¿Se pone tiempo límite a las llamadas al modelo?
