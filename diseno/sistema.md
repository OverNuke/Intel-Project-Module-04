# Diseño del sistema — primera versión funcional (V1 en código)

**Estado:** arquitectura, stack, consola, servicios externos y P-1 a P-6 aprobados el 2026-11-30. El detalle de cada etapa se aprueba antes de programarla. Implementación: las etapas 1 y 2 tienen código en `backend/`; la etapa 1 tiene evidencia en `diseno/evidencia/etapa-1-pytest.txt` y la etapa 2 tiene 911 pruebas con salida en `diseno/evidencia/etapa-2-pytest.txt` (2026-12-03, modelos y correo simulados) y el cambio 004 las amplía con `diseno/evidencia/spec-004-persistencia.txt`. El resto es diseño. Alineado con el registro de decisiones v1.3 el 2026-12-03. Ajustes del 2026-12-02 (decisiones de Keff): los 9 casos de prueba, la memoria y el MCP `mesa`; ver «Herramientas», «Memoria» y «Los 9 casos de prueba».

Diagramas: `diagramas/` (de Lucidchart). Gobernanza y riesgos: `gobernanza.md`.

## Alcance de V1
Mesa de TI, empresa ALFA, un canal (consola), aprobación siempre, emergencia y escalamiento por listas, datos sintéticos.
**Fuera de V1:** entrada por Gmail, autonomía (V2), enrutamiento a otras áreas (solo mensaje de límite), segunda empresa.

### Lo que V1 no cubre y el SRS marca como Must
| Requisito | Estado en V1 propuesta |
| --- | --- |
| FR-43, enrutamiento real a otras áreas | Solo mensaje de límite |
| FR-45, información confidencial → transferir | Sin cubrir: es un riesgo abierto (H-6) |
| FR-39 y FR-40, multiempresa | `empresa_id` en los datos, pero solo ALFA |
| FR-28, cola de revisión manual | Se transfiere y se registra el fallo; sin cola |

También quedan fuera, como Should: FR-36, FR-42 y FR-46. FR-44 y FR-47 sí entran (propuesta P-4). FR-25 (aviso a las 24 h) solo se cumple en parte: el aviso no es proactivo (ver «Memoria»).

## Componentes
```
Canal (consola → web o Telegram después)
  └─ Entrada: normaliza, revisa duplicado, Guardian (enmascara)   ← antes de guardar nada
       └─ Grafo LangGraph  ── checkpointer SQLite (un hilo = un thread_id)
             ├─ dominio/        reglas puras (sin LangChain ni red)
             ├─ agentes/        Enrutador, Validador, Clasificador, Redactor (Gemini)
             └─ infraestructura/  MCP `mesa` (HTTP, solo lectura) · Nager.Date · Gmail · SQLite
Datos: SQLite (catálogo, matriz, calendario, tickets, folios, medición, contacto)
Observabilidad: LangSmith (solo texto enmascarado y sintético)
```

## Estructura del código
Ver `adr/ADR-0002-estructura.md`. `dominio/` se prueba sin llaves ni modelo: ahí vive la lógica del negocio.

## Herramientas (criterio: ≥ 3, ≥ 1 propia, ≥ 2 externas, ≥ 1 MCP)
| Herramienta | Tipo | Quién la invoca | Nivel |
| --- | --- | --- | --- |
| `consultar_catalogo` | Propia, servidor MCP `mesa` en línea (HTTP, token Bearer, datos sintéticos) | El Clasificador (el modelo la pide) | 1: solo lectura |
| `consultar_festivos` | Externa: Nager.Date | Nodo determinista | 1: solo lectura |
| `avisar_por_correo` | Externa: Gmail. En el código es el puerto `Notificador` y `armar_correo`, con el esquema `EntradaAvisarPorCorreo` (implementado y probado con correo simulado: `test_herramientas_correo.py`; adaptador SMTP probado con transporte falso: `test_infra_notificador_smtp.py`) | Nodo determinista | 3: efecto externo; destinatario solo de configuración (P-1). Excepción sin aprobación: ver `gobernanza.md` |
| `registrar_ticket` | Propia, función local (no es MCP). En el código es un método del puerto `Registro`, con el esquema `EntradaRegistrarTicket` (implementado y probado: `test_herramientas_ticket.py`) | El código, tras la aprobación | 3: no se deshace (D-03); espera a una persona |

**El servidor `mesa`:** corre en línea por HTTP, es de solo lectura y expone una sola herramienta, `consultar_catalogo`, sobre datos sintéticos. Se autentica con un token Bearer que vive solo en `.env`. No tiene ninguna herramienta de escritura: `registrar_ticket` es una función local que llama el código después de la aprobación, nunca el modelo ni el servidor.

Por qué al menos una la pide el modelo: en n8n los agentes no tenían herramientas conectadas. Si en código todo lo llama el flujo, quien evalúe puede considerar que el agente no usa herramientas. Las de escritura nunca se entregan al modelo.

Keff aprobó Gmail, Nager.Date y el MCP propio. El docente confirmó que se necesita un MCP en línea (registro de decisiones v1.3, D1). **Sigue siendo una suposición** que un MCP propio sobre datos sintéticos cuente.

## Aprobación en V1
Gmail solo avisa. El agente de TI decide con un comando local (`aprobar <hilo>` / `rechazar <hilo>`); después, una pantalla web. Así no se necesita un servidor público. Limitación a declarar: quien tenga acceso a la PC puede aprobar.

## API HTTP y servidor web (SDD 006)

Contrato, errores y riesgos: `sdd/cambios/006-api-http/spec.md`. Evidencia: `diseno/evidencia/api-pytest.txt`, `api-humo.txt`, `api-csp.txt` y las dos corridas con Gemini: `api-gemini.txt` (se detuvo en una pregunta) y `api-gemini-2.txt` (hasta el folio).

- `backend/src/ariadna/api/` solo traduce HTTP. Las vistas para la web viven en `aplicacion/vista_hilo.py` (los estados del hilo) y `aplicacion/mesa.py`; las reglas siguen en `dominio/` y `grafo/`.
- Un solo proceso sirve `/api` y el frontend compilado (`frontend/dist`).
- No hay ruta que registre un ticket: el folio nace en el grafo tras una aprobación (BR-11). El rol del aprobador sale de la configuración. *(Desde el SDD 007 el chat y la mesa exigen sesión; ver abajo.)*
- Endpoints síncronos en 100 hilos de trabajo, un candado por conversación y otro por `id_mensaje`; `mesa.db` y `estado.db` en modo WAL.
- Cambio de comportamiento: emergencia y escalamiento se evalúan también en hilos cerrados o a medias (BR-13, BR-18), sin reabrirlos.

```bash
cd backend
uv run --env-file .env uvicorn ariadna.api:crear_app --factory --host 0.0.0.0 --port 8080
```

Variables: `ARIADNA_CLAVE_USUARIO`, `ARIADNA_CLAVE_TI` y `ARIADNA_CLAVE_SUPERVISOR` (12 caracteres o más; sin ellas no arranca; ver SDD 007), `ARIADNA_CONTACTO_SOLICITANTE` y `ARIADNA_AGENTES` (`gemini` por omisión; `simulados` solo para diagnóstico).

`MESA_TOKEN` y las tres `ARIADNA_CLAVE_*` se generan una vez, sin mostrarse, con `uv run python -m scripts.generar_secretos` desde `backend/` (`--rotar` para reemplazarlos).

## Datos y privacidad
- El contacto del solicitante se guarda en una tabla aparte, fuera del estado del grafo.
- El texto original no entra al grafo.
- LangSmith es un servicio en la nube: solo datos sintéticos.

## Memoria
- **Corta:** checkpointer SQLite persistente, con `thread_id = id_hilo`. Guarda el estado de una solicitud entre mensajes (detalle en `agente.md`).
- **Larga:** ninguna en esta entrega. No hay store de largo plazo; se difiere por tiempo. Idea sin diseño detallado ni prueba (spec 004 M6): guardar en un store situaciones como una aprobación expirada o un aviso no entregado para reenviar el mensaje. No implementada.
- **Limitaciones a declarar:** Ariadna no recuerda nada entre solicitudes distintas. El aviso a las 24 h no es proactivo: la expiración es perezosa (una decisión tardía se ignora y se avisa; probado en `test_app_aprobacion_tardia.py`).

## Stack (aprobado)
| Necesidad | Elección |
| --- | --- |
| Entorno y dependencias | Python 3.13 y `uv` |
| Flujo y modelos | `langgraph`, `langchain-google-genai` |
| Validación | `pydantic` |
| Base de datos | `sqlite3`, sin ORM |
| MCP | `fastmcp` |
| Pruebas y estilo | `pytest`, `ruff` |
| Interfaz | Consola. FastAPI solo si después hay web |

Las versiones se fijan en el archivo de bloqueo al crear `backend/`.

## Despliegue y prueba en local con Docker (extra)
- Un `Dockerfile` (Python 3.13) y un `compose.yaml` en `backend/`.
- La consola se usa con `docker compose run --rm ariadna`; las pruebas, con la misma imagen.
- El servidor MCP `mesa` va por HTTP con token Bearer en la entrega, no como subproceso; el cliente MCP tiene transporte configurable (stdio o HTTP, registro D1). Cómo se levanta junto al contenedor se decide en la etapa 4.
- SQLite en un volumen, para que las pausas sobrevivan al contenedor.
- `.env` se pasa al ejecutar (`env_file`) y queda fuera de la imagen (`.dockerignore`).
- Se escribe después de la etapa 4, cuando haya algo que desplegar. Es lo primero que se recorta si falta tiempo.
- Decidido (spec 010, 2026-12-08): SMTP de Gmail con contraseña de aplicación, apagado por defecto. Las credenciales entran por variables de entorno; cómo llegan al contenedor queda con el despliegue de la aplicación, que aún no existe.

## Cuota y pruebas
En U3 se observó para `gemini-3-flash-preview` un nivel gratuito de 5 solicitudes por minuto y 20 por día, y cada reintento cuenta (D-27). No se ha comprobado el límite actual ni el de los modelos Flash-Lite.
- Etapas 1 y 2 sin modelo real.
- Desarrollo con Flash-Lite; el modelo de vista previa solo para el Redactor y la evidencia final (D-33, D-73).
- Correr los 9 casos repartidos en al menos dos días.

## Límites de privacidad que hay que declarar
El Guardian enmascara por patrones. No cubre datos de salud, nombres fuera de su lista, domicilio, fecha de nacimiento ni cuentas de 12 dígitos (H-6). Por eso la V1 usa solo datos sintéticos.

Credenciales (spec 011, `sdd/cambios/011-filtro-contrasenas/`): con conector claro («es», «:») se oculta lo que sigue; con conector débil («a», «era», nada) solo lo que parece una clave. Si se oculta algo, el usuario recibe una advertencia (BR-8). Evidencia: `diseno/evidencia/claves-*`.

## Integración opcional: Telegram
No entra hasta que la consola y los 9 casos estén completos. Es un envío externo: va por SDD.
- Adaptador de entrada del backend: usa el mismo caso de uso que la consola.
- *Long polling* (`getUpdates`), que no exige un servidor público; el *webhook* exige HTTPS.
- Lista de chats permitidos en configuración; lo demás se ignora.
- Token solo en `.env`. La URL de la Bot API lleva el token: no registrar URLs.
- `chat_id` y nombre son datos personales: fuera del estado del grafo y de las trazas; el `id_hilo` es un identificador propio.
- Los mensajes pasan por servidores de Telegram antes de llegar al Guardian: solo datos sintéticos.

Fuentes: https://core.telegram.org/bots/faq · https://core.telegram.org/bots/api · https://core.telegram.org/bots/webhooks

## Orden de construcción
| Etapa | Entrega | Se prueba con |
| --- | --- | --- |
| 1. Dominio | matriz, SLA, completitud, Guardian, emergencia y escalamiento | `pytest`, sin modelo |
| 2. Esqueleto | grafo completo con modelos simulados, pausas y SQLite | recorridos por rama |
| 3. Modelos | cuatro agentes con salida estructurada | casos T- y trazas |
| 4. Integraciones | MCP, Nager.Date, Gmail, reintentos | fallas provocadas |
| 5. Pruebas y controles | Sección 4: 9 casos (3 normales, 3 límite, 3 de error), con un caso fallido y su versión corregida (el "antes y después" de ese caso). Sección 5: matriz de 3 riesgos y evaluación antes y después del guardrail en LangSmith con los mismos ataques (ATQ-1…ATQ-5, C1, C2). | LangSmith |

Si no alcanza el tiempo, el corte mínimo es: etapas 1 a 4 con consola. El grafo y las herramientas no se recortan porque la rúbrica los pide.

## Los 9 casos de prueba (propuesta)
Son 3 normales, 3 límite y 3 de error. Los ataques (por ejemplo instrucción oculta en el texto, correo a dominio externo o suplantación de autoridad) no están entre los 9: van solo en la evaluación de la sección 5.

| Grupo | Caso |
| --- | --- |
| Normal | N1 VPN completa y aprobada (T-01b; el T-01 literal es parcial, D-64) · N2 falta un dato (T-03) · N3 rechazo (T-04) |
| Límite | L1 se agotan las preguntas (T-05; el tope es configurable por empresa, spec 005) · L2 prioridad crítica (T-07) · L3 entrada vacía (T-16) |
| Error | E1 Nager.Date caído (T-18) · E2 429 del modelo con reintentos (T-17) · E3 Gmail rechaza el aviso de emergencia (T-38; registro D18) |

El ID del SRS (T-xx) es el canónico en pruebas, metadatos de LangSmith y trazabilidad; N1 a E3 son solo la columna de presentación del reporte. La correspondencia completa, con los ataques, está en `casos.md`.

## Cuentas, sesiones y roles (SDD 007)

Spec, plan y tareas: `sdd/cambios/007-sesiones-y-roles/`. Evidencia: `diseno/evidencia/acceso-pytest.txt` (suite y mutaciones) y `acceso-pruebas-en-rojo.txt`. **Estado: implementado y probado con pruebas automáticas; no probado en navegador real ni en Cloud Run.**

- La identidad se añade **alrededor** del grafo. `grafo/`, `dominio/`, `agentes/` y el estado no cambian.
- Cuentas en `acceso.db` (aparte de `mesa.db`): correo, rol (`usuario`, `ti`, `supervisor`) y hash scrypt. Las claves iniciales vienen de `ARIADNA_CLAVE_*`; la base guarda solo el hash y al arrancar se siembran o se rotan.
- Sesión en el servidor: cookie `ariadna_sesion` (HttpOnly, SameSite=Strict, `Secure` en https). La base guarda solo el SHA-256 del identificador. Vence a los 30 min sin actividad o a las 8 h en total; `GET /api/sesion` no cuenta como actividad.
- Límite de intentos en memoria: 5 fallos por IP en 60 s y 5 por cuenta (también para correos que no existen) con bloqueo de 15 min; responde 429 con `Retry-After`.
- Orden de la puerta: origen (POST/PUT/DELETE bajo `/api`) → rutas públicas (`POST /api/sesion`, `/api/salud`) → sesión (401) → empresa y rol (403; `/api/mesa/*` solo `ti`) → actividad.
- Cada hilo tiene dueño (tabla `hilos`). Uno ajeno responde 404, igual que uno inexistente. `GET /api/hilos` lista los del usuario.
- La aprobación registra la cuenta que decidió (`aprobador_cuenta_id`). Solo `ti` aprueba; BR-11 sigue intacto.
- Límites declarados: los contadores y el disco de Cloud Run no sobreviven a un reinicio; detrás de un proxy la IP puede ser compartida.

## Cierre de tickets (SDD 008)

Spec, plan y tareas: `sdd/cambios/008-cerrar-ticket/`. Evidencia: `diseno/evidencia/cierre-pytest.txt`, `cierre-frontend.txt`, `cierre-recorrido.txt` y `cierre-pruebas-en-rojo.txt`. **Estado: implementado y probado con pruebas automáticas y en un navegador local con agentes simulados; no probado con Gemini ni en Cloud Run.**

- El cierre ocurre **fuera** del grafo: `aplicacion/tickets.py` y `mesa.db`. `grafo/`, `dominio/`, `agentes/` y el estado no cambian.
- Rutas bajo `/api/mesa/tickets` (solo `ti`, con la puerta de la 007).
- La lista trae hasta 50 tickets, los abiertos primero; con más de 50 abiertos, los más antiguos no salen.
- Un solo `UPDATE` condicionado a `cerrado_en IS NULL`: dos cierres a la vez dejan uno; el otro recibe `409 ya_cerrado`.
- La solución pasa por el Guardian y solo se guarda enmascarada (límites de H-6). No hay modelo ni correo.
- Irreversible: no hay ruta para reabrir.
