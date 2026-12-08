# Plan: Cerrar un ticket (008)

**Estado:** **aprobado** por Keff el 2026-12-07 (compuerta 2), incluida la corrección de la spec sobre `estado`.
**Categoría (2026-12-08):** **implementado y probado**; ver `tareas.md` y `diseno/evidencia/cierre-*.txt`.
**Base:** `main` en `8e09a72` · **Rama:** `sdd/cerrar-ticket`, en el worktree `Intel-Project-Module-04-worktrees/cerrar-ticket` (separado el 2026-12-07; en la carpeta principal quedan, sin commit, los cambios de Q-29).
**Antes de implementar:** instalar en el worktree las dependencias ya fijadas (`uv sync`, `npm ci`; ninguna nueva) y volver a medir las dos líneas base.
**Líneas base medidas el 2026-12-07 (en la carpeta principal):**
- Backend: `uv run pytest` → **1805 pasan, 2 excluidas**.
- Frontend: **corregido al implementar.** La cifra anterior («484 pasan») era errónea: corté la salida y no vi **26 fallos**. En el worktree limpio (`8e09a72`): **480 pasan, 26 fallan**, todos en `visual.spec.ts` (anteriores a este cambio; el ODD `frontend-prototipo-completo` ya anotaba esa prueba como no ejecutada).

## Diseño

El grafo, su estado, los agentes y el correo no se tocan. El cierre es una escritura en `mesa.db` desde la API.

### 1. Datos (`infraestructura/esquema.py`, `mesa_db.py`)
- `COLUMNAS_NUEVAS["tickets"] = ("cerrado_en", "cerrado_por_cuenta_id", "solucion")`. `_migrar` ya las añade de forma idempotente.
- Métodos nuevos en `MesaDB`, con `@_serializado`:

| Método | Qué hace |
| --- | --- |
| `listar_tickets(empresa_id, limite)` | Los abiertos primero; en cada grupo, los más recientes |
| `leer_ticket(empresa_id, folio)` | Uno, o `None` |
| `cerrar_ticket(empresa_id, folio, *, cerrado_en, cuenta_id, solucion) -> bool` | Un solo `UPDATE … SET estado='cerrado', … WHERE empresa_id=? AND folio=? AND cerrado_en IS NULL`; `True` si cambió una fila |

- Todas las consultas nombran sus columnas: `contacto_solicitante` nunca se selecciona.
- No van en el `Protocol` `Registro` del grafo: el grafo no las usa.
- Un solo `UPDATE` condicionado ya es atómico (la conexión es autocommit), así que no hace falta un candado por folio.

### 2. Aplicación (`aplicacion/tickets.py`, módulo nuevo)
- `listar`, `leer`, `cerrar(ctx, folio, solucion, cuenta_id)` y `cierre_de(ctx, folio)`.
- `cerrar`: pasa la solución por `guardian.guardar`; si la bandera es `VACIO`, lanza `SolucionVacia`; guarda solo `texto_enmascarado`; si el `UPDATE` no cambió nada, distingue `no_existe` de `ya_cerrado`.
- Traducción de estado: `cerrado_en` vacío → `"nuevo"`; con valor → `"cerrado"`.
- Reutiliza `mesa._descripcion` (las cinco líneas rotuladas) y `vista_hilo.fragmentos` (marcas del Guardian). `_descripcion` pasa a ser pública si la usan dos módulos.

### 3. API (`api/app.py`)
- `EntradaCierre`: `solucion` (máx. 1000, no vacía, UTF-8 válido), `extra="forbid"`.
- El folio necesita su propio validador de ruta (`{EMPRESA}-{MESA}-{AAAA}-{NNNNNN}`); `Id` solo acepta UUID. Un folio mal formado es `404`.
- Las tres rutas van bajo `/api/mesa/tickets`: `_puerta` ya aplica sesión, rol `ti`, empresa y origen.
- `GET /api/hilos`: si el hilo tiene folio y está cerrado, añade `cerradoEn` y `solucion`.

Formas:
- Lista: `{folio, resumen, categoria, prioridad, estado, registradoEn}`.
- Detalle: lo anterior más `descripcion`, `fechaLimite` y, si está cerrado, `cerradoEn`, `solucion`.
- `solucion` viaja como `Fragmento[]`, igual que los mensajes.

### 4. Frontend
| Archivo | Cambio |
| --- | --- |
| `domain/` | Tipos `TicketResumen` y `TicketDetalle` |
| `api/api.ts` | `listarTickets()`, `leerTicket(folio)` (`null` si 404), `cerrarTicket(folio, solucion)` → `cerrado`, `ya_cerrado` o `solucion_invalida`; `SolicitudPropia` gana `cerradoEn?` y `solucion?` |
| `api/http-api.ts`, `mock-api.ts`, `fixtures/` | Implementación real y simulada, con tickets sintéticos |
| `screens/ti.ts` | Lista real con estados cargando, error y vacío; ventana de detalle |
| `rutas.ts` | `/ti/:folio` (el servidor ya entrega el índice para esa ruta) |
| `components/ticket.ts`, `screens/ticket-detalle.ts` | Pastilla «Ticket cerrado» cuando hay `cerradoEn`, y la solución |
| `ejemplos/fuera-de-v1.ts` | Se quitan `TICKETS_DE_TI` y lo que quede sin uso |

La ventana reutiliza `ventanaModal`, `activarModal`, `boton` y el patrón de confirmación en el pie de `screens/mesa.ts`: «Cerrar ticket» no envía; cambia el pie a «¿Cerrar {folio}? No se puede reabrir.» con «Volver» y «Confirmar cierre». Un doble clic envía una sola petición.

### 5. Documentos
SRS (FR-53 y §7.4), `frontend/docs/api-contract.md`, `diseno/sistema.md` si enumera las rutas.
**En espera:** Q-41 vive en `frontend/docs/preguntas-abiertas.md`, que tiene cambios sin commit (Q-29) en la carpeta principal. Se edita al final, después de que ese trabajo tenga commit en `main`, para no provocar un conflicto.

### Ajuste tras la verificación independiente (2026-12-08)
Un doble clic (o Enter sostenido) en «Cerrar ticket» confirmaba el cierre, porque «Confirmar cierre» aparecía bajo el cursor y recibía el foco. Ahora nace inactivo durante 600 ms (`aria-disabled`) y se ignora la repetición de tecla (`screens/ti.ts`). Prueba: `e2e/flujos/tickets-ti-doble-clic.spec.ts`.

## Alternativa descartada y por qué

| Alternativa | Por qué no |
| --- | --- |
| Cerrar dentro del grafo (nodo nuevo) | El hilo ya terminó; reabrirlo cambia la forma del grafo y el contrato del estado sin ganar nada |
| Cambiar el registro para guardar `Nuevo` | Toca el grafo, sus pruebas y las filas existentes para un nombre que se puede traducir |
| Estado 18 en `estado_de_hilo` | Cambia un contrato que consume el frontend; dos campos opcionales bastan |
| Tabla aparte `cierres` | Un ticket tiene como máximo un cierre |

## Riesgos y cómo volver atrás

| Riesgo | Mitigación |
| --- | --- |
| Cierre equivocado e irreversible | Confirmación que nombra el folio; una sola petición |
| La solución lleva datos que el filtro no reconoce (H-6) | Se declara; el usuario la ve |
| La migración falla sobre una base existente | Prueba con una base sin las columnas; la migración ya corre en una transacción |
| `/ti` sin tabla rompe `accesibilidad` y `axe` | El cliente simulado devuelve tickets; vacío y error van en escenarios aparte |

**Volver atrás:** los cambios de datos solo añaden columnas, así que revertir el código deja la base utilizable. Un ticket ya cerrado seguiría marcado `cerrado`; el código anterior no lee ese campo.

## Pruebas

Cada una se escribe primero y se ve fallar por la razón correcta.

| Archivo (nuevo salvo indicación) | Criterios |
| --- | --- |
| `backend/tests/test_infra_mesa_cierre.py` | Migración (C10), `UPDATE` condicionado (C2), simultaneidad (C3) |
| `backend/tests/test_api_tickets.py` | C1, C2, C4, C5, C6, C7, C9 |
| `backend/tests/test_api_tickets_usuario.py` | C8, C12 |
| `frontend/e2e/flujos/tickets-ti.spec.ts` | Lista, cierre, confirmación, `Volver` y Esc (C11), doble clic, errores |
| `frontend/e2e/logica/http-api.spec.ts` y `mock-api.spec.ts` (ampliar) | Rutas, `404`, `409`, `422` |
| `frontend/e2e/flujos/api-real.spec.ts` (ampliar) | Cierre contra las rutas de la API |
| `frontend/e2e/flujos/fuera-de-v1.spec.ts` (reemplazo aprobado en la spec) | Líneas 70-83 |
| `frontend/e2e/flujos/axe.spec.ts` (ampliar) | La ventana de detalle y la confirmación |

Sin cambios esperados (**no comprobado hasta implementar**): `test_acceso_cuentas.py` (recorre `COLUMNAS_NUEVAS`), `accesibilidad.spec.ts`, `armazon.spec.ts`.
Cierre de la etapa: las dos suites completas, `npm run typecheck`, y la salida guardada en `diseno/evidencia/`.
