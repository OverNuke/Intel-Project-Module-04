# despliegue-app
**Estado:** en curso (diseño aprobado por Keff el 2026-12-08; T1 a T4 hechas y `ariadna-app` en línea el 2026-12-09; T2b hecha en el código, falta recompilar y desplegarla; sigue T5) · **Fecha:** 2026-12-08 · rama `odd/despliegue-app` (sale de `main` en `0055be9`, worktree propio) · sin commits hasta que Keff los pida
Riesgo: ítems 2 (credenciales y secretos) y 5 (despliegue y entorno). Los comandos de `gcloud` los ejecuta Keff.

## Objetivo y límite
Que el docente pruebe Ariadna (web y API) en una URL pública de Cloud Run, sin instalar nada. No cambia reglas del producto ni `backend/src`, salvo lo que una prueba obligue (ver T1).

- **S1.** «cómo conecto este backend con mi frontend? Debería registrar mis secretos en el desplegue de GCloud para que el maestro pruebe mi sistema.»
- **S2.** «Acepto que el estado se borre.»
- **S3.** «hagamos eso en una nueva sesion, aqui enfoquemonos en el despligue de la app» (las 9 pruebas con LangSmith son otro trabajo, en otra sesión).

## Diseño propuesto
1. **Un solo servicio de Cloud Run con API y web.** `fabrica.py` sirve `frontend/dist` en `/` y el CSP de `app.py` fija `connect-src 'self'`: la web y la API deben compartir origen. No hay CORS ni URL de API que configurar.
2. **Imagen nueva en `despliegue/app/`** (el `Dockerfile` de la raíz sigue siendo solo de `mesa`). Dos etapas: Node (`npm ci` y `npm run build`) y Python 3.13 con `backend/requirements.txt` sin la línea `-e .`. Distribución `/app/backend` y `/app/frontend/dist` (`DIST` se calcula con `parents[4]`). `despliegue/app/Dockerfile.dockerignore` de lista permitida: nunca `.env`, `*.db`, `estado-*`, `.git` ni `node_modules`. Usuario sin privilegios y `estado-api/` escribible.
3. **Arranque:** `uvicorn ariadna.api:crear_app --factory --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"`. Cloud Run termina el TLS; sin esas opciones la cookie de sesión no llevaría `Secure` (`app.py` mira `request.url.scheme`).
4. **Cloud Run:** mínimo 0, máximo 1 instancia, 1 vCPU, 1 GiB (por medir en T1; LangGraph y LangChain pesan más que `mesa`), `--cpu-boost`, espera de 300 s (una solicitud completa encadena cuatro agentes) y concurrencia 10.
5. **Secretos** (Secret Manager, cuenta de servicio propia con acceso solo a ellos): `GOOGLE_API_KEY`, `ARIADNA_CLAVE_USUARIO`, `ARIADNA_CLAVE_TI`, `ARIADNA_CLAVE_SUPERVISOR` y `MESA_TOKEN` (se reutiliza `mesa-token`). Variables normales: `ARIADNA_AGENTES=gemini`, `MESA_TRANSPORT=http`, `MESA_URL` (la de `mesa`), modelos, `LANGSMITH_TRACING=false` y `ARIADNA_CORREO=simulado`. Las claves de las cuentas se entregan al docente por un canal privado, nunca en el repositorio.
6. **Estado efímero (S2):** SQLite en el disco del contenedor. Al dormirse el servicio (unos 15 min sin uso) se pierden tickets, borradores por aprobar y sesiones. Las cuentas vuelven: `fabrica.py` las siembra en cada arranque. Se declara en el README y se calienta antes de la demo.
7. **LangSmith apagado:** ningún módulo lo importa y encenderlo sacaría las trazas de GCloud sin necesidad.

## Decisiones que necesita Keff
- **Correo en la nube:** recomendado `simulado`. Con `real` habría que subir la contraseña SMTP como secreto y cada solicitud crítica del docente llegaría a la bandeja de Keff (SRS P-27).
- **Llave de Gemini:** el registro (M2, 3-dic) dice 20 llamadas por día por modelo en el nivel gratuito y una solicitud completa usa varias. El docente podría agotar la cuota que también necesitan las 9 pruebas con LangSmith. Recomendado: una llave propia para el despliegue, creada en otro proyecto (no verifiqué hoy que la cuota sea por proyecto).

## Pasos
Ruta: directa (sin delegación). Riesgo: ítems 2 y 5.
- [x] T1 · Imagen en `despliegue/app/` y prueba local con `ARIADNA_AGENTES=simulados` y claves inventadas (`diseno/evidencia/despliegue-app-imagen-local.txt`): `/api/salud` 200, `/` sirve la web con su CSP, inicio de sesión 200 con cookie `Secure` solo detrás del proxy, clave incorrecta 401, un mensaje 200, usuario 10001, sin `.env` ni `*.db`, 122 MiB en reposo. La CSP y las cookies no requirieron cambios en `backend/src`.
- [x] T2 · `scripts/guardar_token_mesa.py` guarda varias variables del `.env` como secretos (`--secreto NOMBRE=VARIABLE`), crea el secreto si falta y desactiva la versión que no coincide (30 pruebas; antes de implementar, 10 fallaban). Atiende los avisos R4 y R3-2 de la revisión.
- [x] T2b · `MESA_ESPERA` (segundos, 15 por omisión) en `composicion.py`: `elegir_mesa` ya no fija la espera por `mesa` en 15 s, y si fallan HTTP y stdio el error conserva la causa HTTP (`; antes, el servidor no respondió ...`). 9 pruebas en rojo antes de implementar; 30 de `test_composicion.py` y 1999 del backend en verde. Diferencial contra `0055be9` (7 escenarios existentes de `elegir_mesa`): sin diferencias. `.env.example` actualizado. Risk: none (variable nueva y opcional; el texto de los avisos existentes no cambia; D3 intacta).
- [x] T3 · Keff: secretos creados (`google-api-key`, `ariadna-clave-*`, `mesa-token`) y cuenta de servicio `ariadna-app`.
- [x] T4 · Keff: imagen subida y `ariadna-app` desplegado (2026-12-09, revisión `00003`). Tropiezos: faltaban `ARIADNA_MODELO_*` (obligatorias con `gemini`); el primer arranque agotó los 15 s con `mesa` dormido (primer POST de 10,7 s).
- [ ] T5 · Verificación contra la URL (salud, inicio de sesión, `mesa` por HTTP, una solicitud completa), evidencia, README y commits.

## Cómo se comprueba
T1 en local con Docker y datos inventados, guardando la salida en `diseno/evidencia/`. T5 contra la URL pública, con la misma técnica que `mesa` (`diseno/evidencia/despliegue-mesa-cloud-run.txt`). Nada se da por probado sin un archivo que se pueda reabrir.

## Decisiones y hallazgos mientras se hacía
- 2026-12-08: Keff aceptó el estado efímero (S2).
- 2026-12-08: el cambio de frontend de Keff ya está confirmado en `main` (`0055be9`); la imagen se construye desde este worktree, que solo ve lo confirmado.
- 2026-12-08: PowerShell 5.1 antepone un BOM al canalizar un secreto a `gcloud` (ocurrió con `MESA_TOKEN`). Todos los secretos nuevos se suben con el script de T2, no con una tubería.
- Pendiente de comprobar: `backend/.env.example` no tiene valores reales (los permisos de Claude Code bloquean leerlo; lo confirma Keff antes de cualquier push).
- 2026-12-08: mi primer `Dockerfile.dockerignore` excluía `**/estado-*` y se llevó `frontend/src/components/estado-vacio.ts`; el build de la web falló con TS2307. Se acotó a `backend/estado-*`.
- 2026-12-08: el script de secretos no se ha probado contra Google Cloud; sus pruebas usan un ejecutor falso.
- 2026-12-09: el script de secretos ya corrió contra Google Cloud (`coincide: si` en los cinco secretos, según Keff).
- 2026-12-09: la causa del primer fallo de arranque es una **hipótesis consistente, no aislada**: tras calentar `mesa` y crear la revisión, arrancó. Los registros de `mesa` mostraron solo 200 y 202 (sin 401) y 10,7 s en el primer POST.
- 2026-12-09 (decisión de Keff): sin `--min-instances 1` en `mesa`: no hay crédito para pagar reposo. Se hace espera configurable.
- 2026-12-09 (conflicto con D3): mi propuesta de «no caer a stdio con `MESA_TRANSPORT=http`» contradice la decisión D3 de `odd/tasks/consola-y-composicion.md` y las pruebas de `test_composicion.py` que la fijan. **No se implementó.** Queda a decisión de Keff.
- 2026-12-09 (decisión de Keff, L6): los servicios quedan **abiertos con `--min-instances 0`**; el primer visitante los despierta. No hay página estática ni apagado del acceso: el profesor prueba cuando quiera, sin que Keff encienda nada. El aviso al correo de Keff será una alerta de Cloud Monitoring (por verificar costo y pasos); el README de entrega lleva una nota sobre la primera carga lenta. La página estática solo si T5 mide un arranque en frío largo. `--min-instances 1` queda como opción de ventana de demo (encender y apagar a mano).
- 2026-12-09 (precios leídos en las páginas oficiales, <https://cloud.google.com/run/pricing> y <https://cloud.google.com/monitoring/pricing>): **las alertas de Cloud Monitoring no se cobran hasta el 1 de septiembre de 2027 como pronto** (después: 0,35 USD al mes por referencia de métrica y 0,50 USD por millón de puntos); las métricas de Cloud Run no se cobran. Una corrección: un resumen de búsqueda anterior decía que ya se cobraban desde 2026, y estaba mal. Cloud Run, facturación por solicitud, us-central1, instancia mínima en reposo: 0,0000025 USD por vCPU-s y por GiB-s, sin contar el nivel gratuito. Una semana (604 800 s) con `ariadna-app` (1 vCPU, 1 GiB) y `mesa` (1 vCPU, 512 MiB) en `--min-instances 1`: unos 5,29 USD (3,02 + 2,27); una ventana de 2 h: unos 0,06 USD. No se verificó cómo el nivel gratuito (180 000 vCPU-s y 360 000 GiB-s al mes, calculado con tarifas de tiempo activo) se aplica al tiempo en reposo. Nombre de la métrica de Cloud Run y sintaxis de `gcloud monitoring channels create` sin confirmar.
- D3 sigue como está (no se implementó nada); Keff no ha respondido esa pregunta.
- Para la nube: `MESA_ESPERA=60` (el arranque en frío medido fue de 10,7 s; el arranque de la app tolera 240 s). Falta recompilar la imagen, subirla y actualizar `ariadna-app`.
- PowerShell 5.1 quita las comillas dobles internas de un argumento a `gcloud` (un filtro de `gcloud logging read` con `timestamp>="..."` falló en el `:`). Usar `--freshness` y filtros sin comillas.

## Evidencia (prueba, traza o salida)
- T1: `diseno/evidencia/despliegue-app-imagen-local.txt`.
- T2: `backend/tests/test_guardar_token_mesa.py` (30 pruebas).

## Log
- L1 (2026-12-08, Keff, literal): «Haz los commits, Desplegamos el backend, pero ahora cómo conecto este backend con mi frontend? Debería registrar mis secretos en el desplegue de GCloud para que el maestro pruebe mi sistema.»
- L2 (2026-12-08, Keff): «Acepto que el estado se borre. Para el despliegue no necesitamos la clave de Langsmith para conectar nuestro grafo?»
- L3 (2026-12-08, Keff): «las 9 pruebas pero hagamos eso en una nueva sesion, aqui enfoquemonos en el despligue de la app»
- L4 (2026-12-08, Keff): «Apruebo el disenio del plan»
- L5 (2026-12-09, Keff): «Vamos con la primera recomendacion no podemos dejar en reposo porque no tenemos mucho credito para dejar en reposo y que se cobre por eso»
- L6 (2026-12-09, Keff): «Acepto, es lo mas conveniente en esta situacion» (servicios abiertos con min-instances 0 y una alerta de Monitoring como aviso, en lugar de apagar el acceso)
