# Spec: Cerrar un ticket (008)

**Estado:** **aprobada** por Keff el 2026-12-07 (compuerta 1 de SDD), con las recomendaciones O-1 a O-6; donde dice «propuesta» o «recomendación», léase **decidido**. Con una corrección posterior (abajo), confirmada el mismo día al aprobar `plan.md`.
**Categoría (2026-12-08):** **implementado**; C1 a C12 **probados** (`diseno/evidencia/cierre-pytest.txt`, `cierre-frontend.txt`, `cierre-recorrido.txt`). No probado con Gemini ni desplegado.
**Fecha:** 2026-12-07 · **Base:** `main` en `8e09a72` (incluye la spec 007) · **Rama:** `sdd/cerrar-ticket`.
**Decidido por Keff (2026-12-07):** cierre directo, de `Nuevo` a `Cerrado`, con la solución escrita y confirmación. Lo demás de este documento es propuesta (O-n).
**Fuentes leídas:** el SRS del repo (completo), el registro de decisiones v1.3, `sdd/cambios/007-sesiones-y-roles/spec.md`. Del código, solo las partes citadas.

## Corrección tras la aprobación (confirmada)

La versión aprobada decía que un ticket nace con `estado = Nuevo`. **Es falso:** lo tomé del SRS §7.4 sin comprobar el código, que guarda `estado = "registrado"` (`grafo/nodos.py:311`). Lo decidido no cambia (cierre directo e irreversible). Cambia solo esto:

- En la base: `registrado → cerrado`. La condición del cierre es `cerrado_en IS NULL`.
- En pantalla y en la API: «Nuevo» y «Cerrado», como dice el SRS. En el resto de este documento, `Nuevo` y `Cerrado` son esos nombres visibles.
- No se toca el grafo ni cómo se registra. La diferencia entre el SRS §7.4 (`Nuevo`) y el código (`registrado`) queda como hallazgo abierto; esta spec no la resuelve.

## Problema

Un ticket nace con `estado = "registrado"` y nada lo cambia. TI no puede ver los tickets registrados en la web: `/api/mesa/*` solo trae borradores y la pantalla `/ti` pinta datos de ejemplo. El usuario nunca sabe que su solicitud se resolvió.

Cerrar no existe en el SRS. La spec 007 («Fuera de alcance») y Q-41 lo dejaron fuera por ser una acción irreversible; esta spec los reemplaza en lo que toca al cierre.

## Requisitos afectados (BR/FR/NFR)

BR-9, BR-12, BR-16 · P-2 · SRS §7.4 (formato del ticket). **No se cambia ningún BR.**
Propuesto al SRS (se edita al implementar, no antes):

- **FR-53 `[PROPUESTA]`:** Solo una cuenta con rol TI podrá cerrar un ticket registrado, escribiendo la solución y confirmando. El cierre es definitivo y guarda cuándo ocurrió y la referencia interna de la cuenta, nunca su correo.
- **§7.4:** `estado` admite `Nuevo` (en la base, `registrado`) y `Cerrado`; se añaden `cerrado_en`, `cerrado_por_cuenta_id` y `solucion`.

FR-30 no cambia: la tabla `medicion` no registra el cierre.

## Comportamiento esperado

### 1. Transición
- La única transición es `Nuevo → Cerrado`. No se reabre y no hay estados intermedios.
- Solo se cierra un ticket que existe, es decir, con folio. Una solicitud pendiente, rechazada o expirada no tiene nada que cerrar.
- El cierre es un `UPDATE` condicionado a `cerrado_en IS NULL`. Si ya está cerrado, no se sobrescribe nada.

### 2. Solución escrita
- Obligatoria, hasta 1000 caracteres (se mide sobre el texto recibido).
- Pasa por `dominio/guardian.py::guardar` y **solo se guarda el texto enmascarado**. El original no se guarda ni se escribe en registros.
- Si el Guardian la considera vacía (menos de 3 letras), se rechaza. Si coincide con un patrón de inyección, se guarda enmascarada igual: este texto nunca llega a un modelo.
- Límite declarado (H-6): el filtro es por patrones; un nombre fuera de la lista o un dato de salud pueden pasar.

### 3. API (bajo `/api/mesa/`, así `_puerta` ya exige sesión, rol `ti` y origen permitido)

| Ruta | Respuesta |
| --- | --- |
| `GET /api/mesa/tickets` | Hasta 50 tickets de la empresa, **los abiertos primero** y en cada grupo los más recientes (cambio del 2026-12-08): folio, resumen, categoría, prioridad, estado, fecha de registro |
| `GET /api/mesa/tickets/{folio}` | Lo anterior más descripción, fecha límite y, si está cerrado, `cerradoEn` y `solucion` |
| `POST /api/mesa/tickets/{folio}/cerrar` | Cuerpo `{"solucion": "..."}`, sin campos extra. `200` con el detalle ya cerrado |

Errores, siempre `{"error": "<codigo>"}`: `404 no_existe`, `409 ya_cerrado`, `422 entrada_invalida`.
Ninguna respuesta incluye `contacto_solicitante` (BR-9) ni el id de la cuenta que cerró.

### 4. Lo que ve el usuario
- `GET /api/hilos` añade dos campos opcionales a sus propias solicitudes cerradas: `cerradoEn` y `solucion`.
- Los 17 estados de `estado_de_hilo` **no cambian**. `hilo_cerrado` significa otra cosa (la conversación), por eso no se reutiliza.
- El chat no cambia. Escribir en el hilo responde como hoy, y la emergencia y el escalamiento (BR-13, BR-18) se siguen evaluando en cada mensaje.

### 5. Interfaz
- `/ti` muestra los tickets reales y pierde el rótulo «Fuera de V1 · Datos de ejemplo». Columnas: Folio, Resumen, Prioridad, Estado, Registrado.
- Desde un ticket `Nuevo`, TI escribe la solución y pulsa «Cerrar ticket».
- Un diálogo nombra el folio y avisa que no se puede reabrir. «Volver» y Esc no cierran nada; solo el botón de confirmación envía.
- «Mis tickets» y el detalle muestran la solución y una pastilla «Ticket cerrado». Como el estado del hilo sigue llegando como `aprobada`, la pastilla sale de la presencia de `cerradoEn`. No se reutiliza la situación «Cerrada» de `components/ticket.ts`, que significa lo contrario («no generó un ticket»).

### 6. Lo que no se toca
El grafo, su estado, los agentes y el envío de correo. El cierre lo hace código, sin modelo.

## Criterios de aceptación (Dado / cuando / entonces)

| # | Dado / cuando | Entonces |
| --- | --- | --- |
| C1 | TI cierra un ticket `Nuevo` con una solución válida | Queda `Cerrado`, con `cerrado_en`, la cuenta y la solución enmascarada; el folio no cambia |
| C2 | TI vuelve a cerrar el mismo ticket con otra solución | `409 ya_cerrado`; fecha, cuenta y solución originales intactas |
| C3 | Dos peticiones simultáneas de cierre | Una sola cierra; la otra recibe `409 ya_cerrado` |
| C4 | Sin sesión; con rol Usuario o Supervisor; desde otro origen | `401`; `403 sin_acceso`; `403 origen_no_permitido`; el ticket sigue `Nuevo` |
| C5 | Folio inexistente, o de otra empresa sintética | `404 no_existe` (BR-16) |
| C6 | Solución ausente, vacía, de más de 1000 caracteres o con campos extra | `422`; el ticket sigue `Nuevo` |
| C7 | Solución con nombre, correo, teléfono y clave sintéticos | Ninguno aparece en la base, en las respuestas ni en los registros |
| C8 | El dueño pide `GET /api/hilos` tras el cierre; otra cuenta también | El dueño ve `cerradoEn` y `solucion`; la otra no ve nada de ese ticket |
| C9 | Cualquier respuesta de las tres rutas nuevas | Sin `contacto_solicitante` ni id de cuenta |
| C10 | Arranque con una base creada antes de este cambio | Migra sin perder filas; abrir de nuevo no falla |
| C11 | En la interfaz, «Volver» o Esc en el diálogo | No se envía ninguna petición |
| C12 | Mensaje de emergencia en el hilo de un ticket cerrado | Se atiende igual que hoy; el ticket sigue `Cerrado` |

## Pruebas y documentos que se reemplazan (necesitan tu aprobación explícita)

`frontend/e2e/flujos/fuera-de-v1.spec.ts`, bloque «TI · Seguimiento de tickets»:
- Líneas 70-78: afirman la tabla de ejemplo con rótulo. Se reemplazan por C1 y la lista real.
- Líneas 80-83: afirman que no existe «Cerrar ticket». Se conserva la parte de que no se envía correo.

Cada reemplazo se escribe primero y se ve fallar. Si `accesibilidad`, `axe` o `api-real` dependen de `/ti`, se listan en `plan.md` (**no comprobado**).
Documentos que quedan desactualizados: Q-41 (`frontend/docs/preguntas-abiertas.md`), `frontend/docs/api-contract.md` y la cabecera de `frontend/src/screens/ti.ts`.

## Fuera de alcance
Reabrir; Tomar, En curso, Pendiente y Resuelto; Reasignar; notas internas; «Cierre con Ariadna» (la revisión previa del prototipo); correo al cerrar (C6); archivo y registro interno; cierre desde la consola; filtros y paginación.

## Riesgos
1. Un cierre equivocado no se puede deshacer desde la aplicación. La única defensa es la confirmación.
2. La solución la escribe una persona y el usuario la lee: puede llevar datos que el filtro no reconoce (H-6).

## Preguntas abiertas (con mi recomendación)
- **O-1 · Quién cierra.** Solo `ti`, igual que quién aprueba (O-7 de la 007).
- **O-2 · Largo de la solución.** 1000 caracteres. Es un valor mío, no del SRS.
- **O-3 · ¿El usuario ve la solución?** Sí, enmascarada: sin ella, «Cerrado» no le dice nada.
- **O-4 · Quién cerró.** Guardar el id interno de la cuenta (como O-3 de la 007), nunca correo ni nombre.
- **O-5 · ¿TI puede cerrar un ticket que levantó con su propia cuenta?** Sí en esta versión; separar funciones pediría una regla que el SRS no tiene.
- **O-6 · Texto que ve el usuario.** Pastilla «Ticket cerrado», con la explicación «TI atendió tu solicitud y cerró el ticket.»

## Cambio posterior a la implementación (aprobado por Keff, 2026-12-08)
La revisión del backend halló que, al listar solo los 50 más recientes, un ticket abierto antiguo desaparecía de la lista de TI cuando había 50 más nuevos, aunque estuvieran cerrados.

- La lista muestra primero los abiertos; en cada grupo, los más recientes. El tope sigue en 50.
- **Límite que queda:** con más de 50 tickets abiertos, los abiertos más antiguos no salen. La paginación sigue fuera de alcance.
