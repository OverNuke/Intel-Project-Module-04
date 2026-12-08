# Tareas: Cerrar un ticket (008)

**Estado:** **aprobadas** por Keff el 2026-12-07 (compuerta 3), con la instrucción de implementar las dos etapas seguidas y detenerse solo al final (sustituye la pausa entre etapas).
**Rama:** `sdd/cerrar-ticket` (worktree), sin commit ni push salvo que Keff lo pida.
**Orden:** dos etapas, seguidas.
**Regla de cada tarea:** primero la prueba; se ejecuta y se comprueba que falla por la razón correcta; luego el código; luego en verde. Si una prueba existente que no está en la lista de abajo falla, me detengo y te digo cuál.

## Etapa A · Backend

### A0. Preparar
- [x] `uv sync` en `backend/` (solo lo fijado en `uv.lock`)
- [x] Medir la línea base en el worktree (referencia en la carpeta principal: 1805 pasan, 2 excluidas)

### A1. Datos (C2, C3, C10)
- [x] Rojo: `tests/test_infra_mesa_cierre.py` (migración desde una base sin las columnas y repetible; el segundo cierre no cambia nada; N cierres simultáneos dejan uno; la lista no trae `contacto_solicitante`; otra empresa no ve ni cierra)
- [x] `esquema.py`: `COLUMNAS_NUEVAS["tickets"]`
- [x] `mesa_db.py`: `listar_tickets`, `leer_ticket`, `cerrar_ticket`

### A2. Aplicación y API para TI (C1, C2, C4, C5, C6, C7, C9)
- [x] Rojo: `tests/test_api_tickets.py`
- [x] `aplicacion/tickets.py`: listar, leer y cerrar; Guardian sobre la solución; `no_existe` frente a `ya_cerrado`
- [x] `api/app.py`: `EntradaCierre`, validador de folio y las tres rutas bajo `/api/mesa/tickets`

### A3. Lo que ve el usuario (C8, C12)
- [x] Rojo: `tests/test_api_tickets_usuario.py`
- [x] `GET /api/hilos`: `cerradoEn` y `solucion` solo en solicitudes propias ya cerradas

### A4. Cerrar la etapa
- [x] Suite completa; `diseno/evidencia/cierre-pruebas-en-rojo.txt` y `cierre-pytest.txt`
- [x] Mutación manual: quitar la condición `cerrado_en IS NULL`, el Guardian, el filtro por empresa y la regla de rol; cada cambio debe hacer fallar alguna prueba
- [x] `git diff --stat`: sin cambios en `grafo/`, `dominio/`, `agentes/`
- [x] ~~Detenerme y resumir~~ (sustituido por tu instrucción de implementar las dos etapas seguidas)

## Etapa B · Frontend y documentos

### B0. Preparar
- [x] `npm ci` en `frontend/` y línea base (medido en `8e09a72`: 480 pasan, 26 fallan, todos en `visual.spec.ts`)

### B1. Contrato y clientes
- [x] Rojo: ampliar `e2e/logica/http-api.spec.ts` y `mock-api.spec.ts` (rutas, `404`, `409`, `422`)
- [x] `domain/`, `api/api.ts`, `http-api.ts`, `mock-api.ts` y tickets sintéticos en `fixtures/`

### B2. Pantalla de TI (C1, C11)
- [x] Rojo: `e2e/flujos/tickets-ti.spec.ts` (lista; cargando, error y vacío; ventana; confirmación que nombra el folio; «Volver» y Esc sin petición; doble clic envía una; ya cerrado; solución inválida; foco)
- [x] Reemplazar las líneas 70-83 de `fuera-de-v1.spec.ts` (aprobado en la spec; se conserva que no se envía correo)
- [x] `screens/ti.ts`, ruta `/ti/:folio`; quitar de `ejemplos/fuera-de-v1.ts` lo que quede sin uso

### B3. Pantallas del usuario (C8)
- [x] Rojo: «Ticket cerrado» y la solución en «Mis tickets», Inicio y el detalle
- [x] `components/ticket.ts`, `screens/ticket-detalle.ts`

### B4. Accesibilidad y API
- [x] Ampliar `axe.spec.ts` (ventana y confirmación, claro y oscuro) y `accesibilidad.spec.ts` (sin desbordamiento a 320 px)
- [x] Ampliar `api-real.spec.ts` con el cierre contra las rutas de la API

### B5. Documentos
- [x] SRS: añadir FR-53 y actualizar §7.4; anotar el hallazgo `Nuevo` frente a `registrado` y que FR-49 a FR-52 siguen solo como propuestas en las specs 006 y 007
- [x] `frontend/docs/api-contract.md` y `diseno/sistema.md`
- [ ] Q-41 en `frontend/docs/preguntas-abiertas.md`: **solo cuando Q-29 tenga commit en `main`**; si no, queda anotado como pendiente — **PENDIENTE** (Q-29 sigue sin commit)

### B6. Cerrar la etapa
- [x] Las dos suites completas y `npm run typecheck`; `diseno/evidencia/cierre-frontend.txt`
- [x] Recorrido en el navegador con la API real y agentes simulados: aprobar, cerrar y ver como usuario
- [x] **Detenerme y resumir**, con lo que quede sin probar

## Pruebas existentes que se modifican
| Archivo | Qué cambia |
| --- | --- |
| `frontend/e2e/flujos/fuera-de-v1.spec.ts` | Líneas 70-83 (aprobado) |

Además se añadieron `tickets-ti.spec.ts`, `tickets-cerrados.spec.ts` y, tras la verificación independiente, `tickets-ti-doble-clic.spec.ts` y `backend/tests/test_api_tickets_sondas.py`.

En `http-api.spec.ts`, `mock-api.spec.ts`, `api-real.spec.ts`, `axe.spec.ts` y `accesibilidad.spec.ts` solo se **añaden** casos; ningún assert existente cambia.

## No incluido
La spec 009 (adjuntos), Cloud Run y el envío de correo.

## Ajuste posterior (2026-12-08)
- [x] Lista de TI con los abiertos primero, con prueba en rojo en la base y en la API (`diseno/evidencia/cierre-pruebas-en-rojo.txt`).
- [x] Prueba del cierre con una solución que el Guardian marca como bloqueada (comprobada con una mutación).
