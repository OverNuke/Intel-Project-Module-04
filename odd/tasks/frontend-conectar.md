# Conectar el frontend con la API real
**Estado:** hecha y fusionada en `main` local (sin push); decisiones de Keff registradas (2026-12-07) · **Fecha:** 2026-12-07 · **Rama:** `odd/frontend-conectar` (desde `main` en `d272daf`) · **Pruebas:** Playwright, desde `frontend/`

## Objetivo y límite
Que el frontend hable con la API de `sdd/cambios/006-api-http/spec.md` (manda sobre `frontend/docs/api-contract.md`) sin rehacer el diseño. Límite: solo `frontend/`, este documento y `diseno/evidencia/frontend-*.txt`. No se toca `backend/`, no se agregan dependencias, no hay push.

Pedido de Keff (literal, lo que fija comportamiento):
- «producción usa el real; el simulado se queda para las pruebas y para `?escenario=...` solo en desarrollo (`import.meta.env.DEV`)»
- «Un 401 desde la API se muestra con el estado de error que ya existe, sin pantallas nuevas.»
- «No pongas un tiempo límite de cliente menor a lo que diga la spec»
- «el cliente genera `crypto.randomUUID()` para el id del hilo y para cada `id_mensaje`»
- ««Adjuntar» queda DESACTIVADO [...] con `aria-disabled="true"` y su motivo en el tooltip [...] «Detener» también queda desactivado»
- «No guardes texto del usuario en `localStorage` ni `sessionStorage`»

## Requisitos que cubre (BR/FR/NFR)
BR-9, BR-10, BR-11, BR-13, BR-15, BR-18 · FR-26 · D-17, P-8. No se cambia ningún BR. La aprobación y el registro viven en el backend (spec 006, SDD de otra sesión); aquí solo hay un cliente HTTP.

- **S1** `src/api/http-api.ts` implementa `Api` con las rutas de la spec §2, `fetch` y `credentials: "same-origin"`.
- **S2** Producción usa el cliente real; el simulado no entra al paquete de producción.
- **S3** Errores 401, 403, 404, 409, 422, 429, 500 y de red caen en estados que ya existen; el texto del usuario se conserva.
- **S4** Ids: hilo y `id_mensaje` son UUID; reintentar el mismo texto repite el `id_mensaje`.
- **S5** Sin tiempo límite de cliente (spec §8: no cortar antes de 10 minutos).
- **S6** «Adjuntar» y «Detener» desactivados con motivo.
- **S7** «Nadie decide dos veces»: doble clic envía una sola petición; la respuesta del `POST` se muestra en el resultado (spec, diferencia 3).
- **S8** Con `datos.avisado=false` el aviso fijo no dice «ya avisé» (D-17, P-8; spec, diferencia 8).

## Pasos
- [x] T1 Revisión de partida (S2) · inline
- [x] T2 Fusión de `odd/frontend-v1` · ya estaba en `main` (PR #3, `d272daf`)
- [x] T3 Pruebas que fallan (S1-S8) · inline · rojo en `frontend-pruebas-en-rojo.txt`
- [x] T4 Cliente real y selección (S1-S5, S7) · inline · `749517e`
- [x] T5 Pantallas: desactivados, errores de carga, aviso no enviado (S3, S6, S8) · inline · `749517e`
- [x] T6 Documentos y evidencia
- [x] T7 Merge local a `main` y verificación final · `f1c7b0f`

## Cómo se comprueba
`npm run build` (incluye `tsc --noEmit`), `npx playwright test` desde `frontend/`; `uv run pytest -q` desde `backend/` (esperado: 1478 passed, 2 deselected). **Nada se prueba contra el servidor real** (eso es P16): las respuestas se simulan con `page.route` o con un `fetch` falso.

## Decisiones y hallazgos mientras se hacía
- **Supuesto A-1 (carpeta):** el encargo pide trabajar en la carpeta principal, pero ahí había otra sesión activa en `sdd/api-http` con cambios sin commit y un `pytest` corriendo. Cambiar de rama habría movido su HEAD. Se trabaja en el worktree hermano `Intel-Project-Module-04-worktrees/frontend-conectar`. No se movió ni borró nada de la carpeta principal.
- **Hallazgo:** `odd/frontend-v1` no vive solo en local: `main` y `origin/main` ya lo contienen (PR #3). `git diff odd/frontend-v1 main -- frontend` no da diferencias.
- **Hallazgo (chip):** «Datos de ejemplo» no se pinta en ningún caso, ni con el cliente simulado (Q-03). Nunca llega a producción.
- **Hallazgo (tokens):** sin colores literales fuera de `ds/`; medidas literales solo en `@media` (CSS no admite `var()` ahí) y en `tokens-ext.css` (960 px y 140 px, pendientes de aprobación); un `style="width:%"` del esqueleto.
- **Hallazgo (paquete de partida):** el compilado de producción incluía los datos de ejemplo del simulado (era el único cliente).
- **Spec leída:** `sdd/api-http` en `f85d1c4`.
- **Diferencia con `odd/README.md`:** el protocolo ODD de la herramienta pide secciones `Specs`, `Tasks` y `Log`; se siguió `odd/PLANTILLA.md`, como pide el encargo.

- **Supuesto A-2:** en desarrollo sin parámetros sigue el simulado (las 279 pruebas lo usan); `?api=real` fuerza el real.
- **Supuesto A-3:** `crypto.randomUUID` no existe por `http` en una IP de la red; se arma el UUID con `getRandomValues`.
- **Supuesto A-4:** un id de hilo que no es UUID abre un hilo nuevo en vez de mostrar un 404.
- **Supuesto A-5:** con `datos.avisado=false` manda el SRS sobre el canvas (D-17, P-8): el aviso fijo usa la frase del backend (Q-32).
- **Supuesto A-6:** proxy de Vite `/api/` a `localhost:8080` para poder probar en desarrollo (spec, diferencia 12).
- **Cambios de pantalla no pedidos pero necesarios al haber errores reales:** error con «Reintentar» al leer el hilo y el resultado (antes la promesa quedaba sin atender), foco de vuelta a la fila por id, y la lista se recarga si el borrador ya no está pendiente.
- **Pruebas propias corregidas durante el verde:** un selector ambiguo, una aserción que buscaba una ruta que se arma al vuelo y el tipo de un doble. Ninguna prueba anterior se cambió.
- **Riesgos:** Q-31 a Q-35 en `frontend/docs/preguntas-abiertas.md`.
- Risk: none. `Api` es interna del frontend (las dos implementaciones se actualizaron y `tsc` cubre a quien la usa); las credenciales las maneja el navegador, el código no las lee ni las guarda; el comportamiento del simulado lo cubren las 279 pruebas anteriores. No hubo verificador independiente ni revisión nativa.

- **Decisión de Keff (2026-12-07), literal:** «Apruebo las sugerencias y los problemas abiertos dejemoslos como 'se resolveran a futuro'». Quedan aprobadas Q-31, Q-32 y Q-33; Q-34 y Q-35 se resolverán a futuro.
- **Spec releída:** `sdd/api-http` en `6489ca3`. Agrega que las fechas pueden traer microsegundos y que una emergencia no recibe 409; ninguna exige cambios en el cliente.

## Evidencia (prueba, traza o salida)
- `diseno/evidencia/frontend-revision-base.txt`: `npm ci`, `npm run build` y 279/279 en `d272daf`.
- Backend en `d272daf` (worktree): 1478 passed, 2 deselected.
- `diseno/evidencia/frontend-pruebas-en-rojo.txt`: pruebas nuevas antes de implementar.
- `diseno/evidencia/frontend-conectar.txt`: `tsc`, compilado, paquete sin el simulado y 331/331.
- **Probado:** con respuestas simuladas. **No probado:** servidor real, ventana nativa de HTTP Basic, esperas de minutos, otros navegadores y lector de pantalla (P16).
- `diseno/evidencia/frontend-main-merge.txt`: sobre el merge `f1c7b0f`, 1478 passed y 2 deselected (backend), compilado y 331/331. La fusión que sigue a esa solo agrega este documento y la salida.
