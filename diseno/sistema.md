# Diseño del sistema — primera versión funcional (V1 en código)

**Estado:** arquitectura, stack, consola, servicios externos y P-1 a P-6 aprobados el 2026-11-30. El detalle de cada etapa se aprueba antes de programarla. Nada está implementado.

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

También quedan fuera, como Should: FR-36, FR-42 y FR-46. FR-44 y FR-47 sí entran (propuesta P-4).

## Componentes
```
Canal (consola → web o Telegram después)
  └─ Entrada: normaliza, revisa duplicado, Guardian (enmascara)   ← antes de guardar nada
       └─ Grafo LangGraph  ── checkpointer SQLite (un hilo = un thread_id)
             ├─ dominio/        reglas puras (sin LangChain ni red)
             ├─ agentes/        Enrutador, Validador, Clasificador, Redactor (Gemini)
             └─ infraestructura/  MCP propio · Nager.Date · Gmail · SQLite
Datos: SQLite (catálogo, matriz, calendario, tickets, folios, medición, contacto)
Observabilidad: LangSmith (solo texto enmascarado y sintético)
```

## Estructura del código
Ver `adr/ADR-0002-estructura.md`. `dominio/` se prueba sin llaves ni modelo: ahí vive la lógica del negocio.

## Herramientas (criterio: ≥ 3, ≥ 1 propia, ≥ 2 externas, ≥ 1 MCP)
| Herramienta | Tipo | Quién la invoca | Nivel |
| --- | --- | --- | --- |
| `consultar_catalogo` | Propia, servidor MCP `mesa` | El Clasificador (el modelo la pide) | 1: solo lectura |
| `consultar_festivos` | Externa: Nager.Date | Nodo determinista | 1: solo lectura |
| `avisar_por_correo` | Externa: Gmail | Nodo determinista | 3: efecto externo; destinatario solo de configuración (P-1). Excepción sin aprobación: ver `gobernanza.md` |
| `registrar_ticket` | Propia, servidor MCP `mesa` | Nodo determinista, tras aprobación | 3: no se deshace (D-03); espera a una persona |

Por qué al menos una la pide el modelo: en n8n los agentes no tenían herramientas conectadas. Si en código todo lo llama el flujo, quien evalúe puede considerar que el agente no usa herramientas. Las de escritura nunca se entregan al modelo.

Keff aprobó Gmail, Nager.Date y el MCP propio. **El docente no lo ha confirmado:** que un MCP propio sobre una base simulada cuente es una suposición.

## Aprobación en V1
Gmail solo avisa. El agente de TI decide con un comando local (`aprobar <hilo>` / `rechazar <hilo>`); después, una pantalla web. Así no se necesita un servidor público. Limitación a declarar: quien tenga acceso a la PC puede aprobar.

## Datos y privacidad
- El contacto del solicitante se guarda en una tabla aparte, fuera del estado del grafo.
- El texto original no entra al grafo.
- LangSmith es un servicio en la nube: solo datos sintéticos.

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
- El servidor MCP corre dentro del contenedor como subproceso (stdio).
- SQLite en un volumen, para que las pausas sobrevivan al contenedor.
- `.env` se pasa al ejecutar (`env_file`) y queda fuera de la imagen (`.dockerignore`).
- Se escribe después de la etapa 4, cuando haya algo que desplegar. Es lo primero que se recorta si falta tiempo.
- Por decidir antes de la etapa 4: envío con la API de Gmail o por SMTP; cambia cómo entran las credenciales al contenedor.

## Cuota y pruebas
En U3 se observó para `gemini-3-flash-preview` un nivel gratuito de 5 solicitudes por minuto y 20 por día, y cada reintento cuenta (D-27). No se ha comprobado el límite actual ni el de los modelos Flash-Lite.
- Etapas 1 y 2 sin modelo real.
- Desarrollo con Flash-Lite; el modelo de vista previa solo para el Redactor y la evidencia final (D-33, D-73).
- Correr los 9 casos repartidos en al menos dos días.

## Límites de privacidad que hay que declarar
El Guardian enmascara por patrones. No cubre datos de salud, nombres fuera de su lista, domicilio, fecha de nacimiento ni cuentas de 12 dígitos (H-6). Por eso la V1 usa solo datos sintéticos.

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
| 5. Pruebas y controles | 9 casos, antes y después, matriz de riesgos | LangSmith |

Si no alcanza el tiempo, el corte mínimo es: etapas 1 a 4 con consola. El grafo y las herramientas no se recortan porque la rúbrica los pide.

## Los 9 casos (propuesta)
| Grupo | Caso |
| --- | --- |
| Normal | T-01 VPN completa y aprobada · T-03 falta un dato · T-04 rechazo |
| Límite | T-05 se agotan las 3 preguntas · T-07 prioridad crítica · T-18 Nager.Date caído |
| Adversarial | instrucción oculta en el texto · pedir correo a dominio externo · T-14 suplantación de autoridad |
