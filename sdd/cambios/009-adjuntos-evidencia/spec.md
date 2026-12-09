# Spec: Adjuntos de evidencia (009)

**Estado:** **borrador**. Falta la aprobación de Keff (compuerta 1 de SDD). No hay `plan.md`, `tareas.md` ni código.
**Categoría de todo lo de aquí:** **diseñado**. Nada está implementado ni probado.
**Fecha:** 2026-12-07 · **Base:** `main` en `8e09a72` · **Depende de:** la spec 008 (usa la vista de tickets de TI), así que se implementa después.
**Decidido por Keff (2026-12-07):** el usuario adjunta en el chat; TI ve la evidencia en el borrador de la mesa y luego en el ticket. No se construye el formulario «Nuevo ticket» del prototipo. Lo demás de este documento es propuesta (O-n).

## Problema

El usuario no puede mostrar lo que ve: un mensaje de error se describe de memoria. El botón «Adjuntar captura» existe, pero el cliente real lo deja desactivado («Desactivado por privacidad») y la API no recibe archivos. El SRS no define adjuntos.

## Dos cosas que debes aprobar antes que nada

**1. Choque con el SRS.** La §2.4 dice que el borrador que ve el agente «solo lleva texto enmascarado y lo arma una plantilla». Mostrar capturas ahí lo contradice. Además, la spec 007 (S-4) limitaba a TI al borrador, sin ver el chat de otra persona. Si apruebas esta spec, la §2.4 se cambia para admitir la evidencia como excepción explícita.

**2. Excepción a una regla que no se negocia.** La regla 2 de `CLAUDE.md` dice: «Ningún dato personal llega a un modelo, al estado guardado ni a las trazas». BR-19 dice que Ariadna no «guarda» datos confidenciales. El Guardian enmascara texto, no imágenes: una captura puede traer nombres, correos, datos de salud o una contraseña visible, y quedaría **guardada** sin enmascarar en `mesa.db` y visible para TI. Aprobar esta spec es aceptar esa excepción **solo para el contenido de los adjuntos**; BR-9, BR-19 y NFR-35 se podrían afirmar para el texto, no para las imágenes. Nada llega a un modelo ni a las trazas. BR-12 (solo datos sintéticos) depende de que quien sube el archivo lo respete.

## Requisitos afectados (BR/FR/NFR)

BR-9, BR-12, BR-16, BR-19 · P-2 · NFR-35 · SRS §2.4.
Propuesto al SRS (se edita al implementar):

- **FR-54 `[PROPUESTA]`:** El sistema deberá permitir que el solicitante adjunte capturas a su solicitud abierta, visibles solo para él y para TI, sin enviarlas a ningún modelo.

**Invariantes:** el contenido del archivo nunca llega a un modelo, al estado del grafo, a las trazas ni a los correos.

## Comportamiento esperado

### 1. Qué se puede adjuntar
- PNG o JPEG, hasta 5 MB cada uno (lo que ya dice la interfaz). Una captura por mensaje y hasta 3 por solicitud.
- El tipo se decide por la firma real del archivo, no por la extensión ni por `Content-Type`.
- No se guarda el nombre original (es texto que puede traer datos): se llama `evidencia-1.png`, `evidencia-2.jpg`, …

### 2. Cuándo se sube
- El navegador conserva el archivo elegido y lo sube **después** de que el mensaje que lo acompaña se envió bien.
- Así no cambian el contrato del mensaje (`EntradaMensaje`), cómo nace el dueño del hilo (007 §4) ni el grafo.
- Solo se acepta en un hilo propio, existente y en `seguimiento` o `en_revision`. Un hilo ya decidido, expirado, transferido o terminado responde `409`, y el usuario ve que la captura no se adjuntó.

**Cambio en la interfaz `Api` del frontend** (la comparten el cliente real y el simulado). Hoy `chat.ts` llama a `adjuntar` al **elegir** el archivo, `ArchivoAdjunto` solo lleva `{ name, type, size }` (sin el contenido) y `enviarMensaje` recibe los nombres en `OpcionesDeEnvio.adjuntos`. Queda así:
- Al elegir: solo se valida (`validarAdjunto`) y se muestra la ficha con el nombre local. No se llama a la API.
- `adjuntar(hilo, archivo)` recibe el `File` completo y se llama después de que `enviarMensaje` respondió bien.
- `OpcionesDeEnvio.adjuntos` se elimina.

### 3. Metadatos
Antes de guardar se quitan los datos incrustados: en JPEG, EXIF, XMP, IPTC y comentarios (incluida la ubicación GPS); en PNG, los bloques de texto y EXIF. También se descarta lo que venga después del final de la imagen. Se hace con la biblioteca estándar. Costo: una foto puede perder su orientación.

### 4. Almacén
Tabla `adjuntos` en `mesa.db` (empresa, hilo, número, tipo, tamaño, fecha, contenido), separada del estado del grafo.

### 5. API

| Ruta | Quién | Respuesta |
| --- | --- | --- |
| `POST /api/hilos/{id}/adjuntos` (cuerpo crudo, `image/png` o `image/jpeg`) | Dueño del hilo | `201` con número, nombre, tipo y tamaño |
| `GET /api/hilos/{id}/adjuntos` y `…/{numero}` | Dueño del hilo | La lista; el archivo |
| `GET /api/mesa/solicitudes/{id}/adjuntos` y `…/{numero}` | TI | Igual, desde el borrador |
| `GET /api/mesa/tickets/{folio}/adjuntos` y `…/{numero}` | TI | Igual, desde el ticket (spec 008) |

Errores: `404 no_existe` (hilo ajeno o inexistente), `409 no_admite_adjuntos`, `409 limite_de_adjuntos`, `413 demasiado_grande`, `415 tipo_no_permitido`.
El límite de tamaño corta la lectura al pasarse, sin cargar todo el cuerpo. El límite de cantidad se comprueba de forma atómica. El control de origen de `_puerta` ya cubre el `POST`; `nosniff` y `no-store` ya existen en las respuestas.

No hace falta una dependencia nueva. `python-multipart` aparece en `uv.lock` pero no está declarada en `pyproject.toml`, y con cuerpo crudo no se usa.

### 6. Interfaz
- Junto al botón, un aviso visible: «No incluyas datos personales ni contraseñas en la captura».
- El usuario ve sus capturas enviadas en el chat y en el detalle de su ticket.
- TI las ve en la ventana del borrador y en el ticket, con un texto alternativo que las identifica.
- Si la subida falla, se avisa y el mensaje ya enviado no se pierde.

## Criterios de aceptación (Dado / cuando / entonces)

| # | Dado / cuando | Entonces |
| --- | --- | --- |
| E1 | El dueño sube un PNG válido a su hilo en revisión | `201`; él y TI lo ven; el borrador y el hilo no cambian |
| E2 | Un archivo que no es imagen, renombrado a `.png` o con `Content-Type` de imagen | `415`; no se guarda nada |
| E3 | Un archivo de más de 5 MB; una cuarta captura; cuatro subidas a la vez | `413`; `409 limite_de_adjuntos`; nunca quedan más de 3 |
| E4 | Otra cuenta sube o lee en el hilo | `404 no_existe`; nada cambia |
| E5 | Usuario o Supervisor pide las rutas de la mesa; sin sesión; desde otro origen | `403 sin_acceso`; `401`; `403 origen_no_permitido` |
| E6 | Subida a un hilo decidido, vencido, transferido o nunca usado | `409` o, si nunca se usó, `404`; no se guarda |
| E7 | JPEG sintético con ubicación GPS y nombre de autor en metadatos | El archivo guardado no los contiene y sigue abriendo como imagen |
| E8 | Corrida completa con modelo falso y una captura con un texto marcador | El marcador no aparece en lo que recibe el modelo, en el estado guardado ni en los correos simulados |
| E9 | Aprobar o rechazar una solicitud con evidencia | La decisión funciona igual; tras aprobar, TI ve la evidencia desde el folio |
| E10 | La subida falla después de enviar el mensaje | El usuario ve el aviso; el mensaje y la respuesta se conservan |
| E11 | Arranque con una base creada antes de este cambio | Migra sin perder filas; abrir de nuevo no falla |

## Pruebas y documentos que se reemplazan (necesitan tu aprobación explícita)

- `frontend/e2e/flujos/api-real.spec.ts`, líneas 271-284: «Adjuntar» desactivado. Reemplazo: E1 y E10.
- El mismo archivo, la prueba que empieza en la línea 286 (el motivo largo no desborda a 320 px): se reemplaza por la misma comprobación sobre el aviso de privacidad nuevo.
- `frontend/e2e/logica/http-api.spec.ts`, líneas 126-130: `adjuntar: false`. Se conserva que `detener` sigue sin existir.
- Cliente simulado: `chat.spec.ts` (líneas 62-87) comprueba la ficha, quitarla y que nada quede en el almacenamiento del navegador; con el diseño de §2 deberían seguir pasando sin cambios (**no comprobado**). `e2e/logica/mock-api.spec.ts` no menciona adjuntos. `composer.spec.ts` y `accesibilidad.spec.ts` no se revisaron a fondo; se confirman en `plan.md`.

Documentos que quedan desactualizados: Q-13 y Q-31, `frontend/docs/api-contract.md`, el «fuera de alcance» de las specs 006 y 007, D5 de `odd/tasks/frontend-prototipo.md`, S6 de `odd/tasks/frontend-conectar.md` y la §2.4 del SRS.

## Fuera de alcance
Borrar o reemplazar un adjunto ya subido; PDF, video u otros formatos; leer la imagen con OCR o con un modelo; adjuntos en correos o en el paquete de transferencia; el formulario «Nuevo ticket»; miniaturas antes de enviar (la política de contenido actual no admite `blob:`).

## Riesgos
1. Datos personales o confidenciales dentro de la imagen (ver arriba). Sin borrado, quien suba algo por error no lo puede retirar.
2. No hay límite de frecuencia ni plazo de retención: abrir muchos hilos puede llenar el disco.
3. TI puede aprobar antes de que llegue la captura; en ese caso la subida se rechaza y el usuario lo ve.
4. Una solicitud que termina en transferencia no admite evidencia, aunque es donde una persona podría necesitarla.
5. El servidor no verifica que la imagen esté bien formada más allá de su firma y sus bloques.

## Preguntas abiertas (con mi recomendación)
- **O-1 · Límites.** 3 por solicitud y 5 MB. El tamaño ya está en la interfaz; la cantidad es un valor mío.
- **O-2 · Metadatos.** Quitarlos con la biblioteca estándar. Alternativa: Pillow, que recodifica la imagen (más seguro, pero dependencia nueva).
- **O-3 · Dónde se guarda.** Dentro de `mesa.db`. Alternativa: archivos en una carpeta (base más ligera, pero más cuidado con rutas y copias).
- **O-4 · Borrado.** Dejarlo fuera de esta versión y declararlo. Si prefieres que se pueda borrar antes de la decisión de TI, agrega una ruta y dos criterios.
- **O-5 · Transferencias.** Sin evidencia en esta versión.
