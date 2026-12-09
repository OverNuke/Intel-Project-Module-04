# despliegue-mesa
**Estado:** en curso (retomado 2026-12-04; la compuerta del jueves 3-dic pasó sin despliegue; nueva compuerta propuesta: sábado 5-dic por la noche) · **Fecha:** 2026-12-03
Objetivo: `mesa` (P4) accesible por HTTPS desde fuera de la PC de Keff, en Cloud Run, con costo $0 en capa gratuita (registro D1).
Rama: `despliegue-mesa` (worktree propio; el 2026-12-04 se avanzó con `git merge --ff-only main` hasta `549d5a2`, que ya trae `mcp-mesa-http`). Sin commits hasta que Keff los pida. Pruebas: `uv run pytest` desde `backend/`.
Riesgo: ítems 2 (token en un endpoint público) y 5 (despliegue y entorno). Los comandos de `gcloud` los ejecuta Keff, no Claude Code.
Dependencia (resuelta el 2026-12-04): el servidor `backend/mcp_mesa/` ya está en `main` y en este worktree. Contrato revisado contra el código final: `PORT`, `MESA_HOST`, `MESA_TOKEN`, `MESA_EMPRESA_ID` y `datos/catalogo_servicios.csv` no cambiaron; `ariadna.grafo.herramientas` y `ariadna.agentes.contratos` solo importan `pydantic` y la biblioteca estándar.

> **Nota al integrar en `main` (2026-12-08).** `main` ya tenía su propio `Dockerfile` y `.dockerignore` (usan `backend/requirements.txt`). De este trabajo solo entraron el script de verificación, su prueba y este documento. Los pasos y evidencias que citan `despliegue/mesa/requirements.txt` o la imagen de esta rama no valen tal cual: la guía de abajo ya está adaptada al `Dockerfile` de `main`, que se compiló y probó en local el 2026-12-08 (`diseno/evidencia/despliegue-mesa-imagen-local.txt`). Los comandos de `gcloud` siguen sin ejecutarse.

## Specs
- **S1 Imagen.** «prepara Dockerfile, .dockerignore, la forma de arrancar el servidor en el puerto que Cloud Run espera». El servidor lee `PORT` y `MESA_HOST` (contrato de `mcp-mesa-http`, `servidor.py`).
- **S2 Datos.** «una copia sintética de solo lectura de los datos que necesita `consultar_catalogo`».
- **S3 Verificación remota.** «un script `scripts/verificar_mesa_remota.py` que llame a la URL con y sin token y muestre estado y herramientas listadas».
- **S4 Cloud Run.** «Revisa la documentación de Cloud Run para servidores MCP remotos (https://docs.cloud.google.com/run/docs/tutorials/deploy-remote-mcp-server) y dime en qué se aparta tu propuesta.»
- **S5 Restricciones.** «alerta de presupuesto, máximo 1 instancia, mínimo 0, token Bearer solo en .env y en el secreto de Cloud Run, solo lectura, datos sintéticos.»
- **S6 Límites de Claude Code.** «Lo que NO hagas sin mi OK explícito: ejecutar `gcloud run deploy`, tocar facturación, crear cuentas o proyectos, o escribir el token en cualquier archivo. En su lugar, dame la lista exacta de comandos y qué debo vigilar.»
- **S7 Calentamiento.** «El primer llamado tras dormir tarda: dime cómo calentarlo antes de capturas y de la demo.»
- **S8 Compuerta y emergencia.** «el jueves 3-dic por la noche `mesa` debe responder desde fuera de mi PC (la verificaré desde otra red). Si no, el plan de emergencia es un MCP público: prepara, sin implementarlo, un párrafo con lo que cambiaría.»
- **S9 Orden.** «Dime el plan antes de escribir nada.» (cumplido: el plan se dio en la conversación y Keff eligió seguir en ODD).

## Tareas
- [x] T1 · S3 · inline · Script `scripts/verificar_mesa_remota.py` solo con la biblioteca estándar (corre desde otra red sin instalar nada). RED: `FileNotFoundError` (el script no existía). GREEN: 16 pruebas. Mutaciones: con «sin token siempre OK» fallan 2; con el token impreso fallan 2. Contra el servidor real: ver Evidencia. Sin commit.
- [x] T2 · S1, S2 · inline · Imagen: se usa el `Dockerfile` de `main`, compilado y probado en local el 2026-12-08 (`diseno/evidencia/despliegue-mesa-imagen-local.txt`).
- [x] T3 · S4, S5, S6, S7 · inline · Guía de comandos, qué vigilar y calentamiento (sección «Guía para Keff»). Los comandos de `gcloud` no se ejecutaron: `gcloud` no está instalado.
- [x] T4 · S8 · inline · Párrafo del plan de emergencia (sección de este documento, sin implementar).
- [x] T5 · S3, S5 · inline · El script rechaza (código 2, sin llamar a la red) una URL `http://` que no sea `localhost`, `127.0.0.1` o `::1`, y cualquier esquema que no sea http(s): el token viajaría en claro (hallazgo 4 de la revisión de `mcp-mesa-http`). RED: 4 pruebas fallaban con `0 == 2`. GREEN: 24 pruebas del script. Sin commit.

- [x] T6 · S4-S8 · Despliegue en Cloud Run hecho por Keff el 2026-12-08; verificación con token: 401, 401 y 200 (`diseno/evidencia/despliegue-mesa-cloud-run.txt`). Falta: probarlo desde otra red y correr Ariadna contra esa URL.
- [x] T7 · Hallazgo: PowerShell 5.1 antepone un BOM al canalizar el token a `gcloud`; `scripts/guardar_token_mesa.py` lo evita (16 pruebas).

Ruta de todas: inline (sin razón de escritor delegado: cadena dependiente y menos de 100 líneas por pieza).

## Log
- **L1 (2026-12-03, Keff, solicitud original, literal):**
  «Primero lee COMPLETO el registro de decisiones vigente: el archivo de banco-contexto/fuentes/ cuyo nombre empieza con «Ariadna U4 · Registro de decisiones» y que no está en obsoletos/ (si hay dos vigentes, detente). Ahí se resuelven las dudas de diseño; si algo no está resuelto en el registro ni en el SRS del repo, pregúntame en vez de suponerlo. Cita con prefijo («registro D15», «SRS D-17»). El SRS v0.7 no está en el repo ni se va a copiar (registro D19).
  ODD: despliegue-mesa. Objetivo: `mesa` (P4) accesible por HTTPS desde fuera de mi PC, en Cloud Run, con costo $0 en capa gratuita.
  Lo que hagas tú (Claude Code): prepara Dockerfile, .dockerignore, la forma de arrancar el servidor en el puerto que Cloud Run espera, una copia sintética de solo lectura de los datos que necesita `consultar_catalogo`, y un script `scripts/verificar_mesa_remota.py` que llame a la URL con y sin token y muestre estado y herramientas listadas. Revisa la documentación de Cloud Run para servidores MCP remotos (https://docs.cloud.google.com/run/docs/tutorials/deploy-remote-mcp-server) y dime en qué se aparta tu propuesta.
  Lo que NO hagas sin mi OK explícito: ejecutar `gcloud run deploy`, tocar facturación, crear cuentas o proyectos, o escribir el token en cualquier archivo. En su lugar, dame la lista exacta de comandos y qué debo vigilar.
  Restricciones decididas: alerta de presupuesto, máximo 1 instancia, mínimo 0, token Bearer solo en .env y en el secreto de Cloud Run, solo lectura, datos sintéticos. El primer llamado tras dormir tarda: dime cómo calentarlo antes de capturas y de la demo.
  Compuerta: el jueves 3-dic por la noche `mesa` debe responder desde fuera de mi PC (la verificaré desde otra red). Si no, el plan de emergencia es un MCP público: prepara, sin implementarlo, un párrafo con lo que cambiaría. Dime el plan antes de escribir nada.»
- **L2 (2026-12-03, Keff):** «Separa el servidor como SDD». Respondía a un plan hecho solo sobre `main`, donde el servidor no existía.
- **L3 (2026-12-03, Keff):** «Manten el ODD, no toques nada de mcp-mesa-http todavia sigo trabajando ahi». Anula L2: el servidor sigue siendo el ODD `mcp-mesa-http` (decisiones A y B de Keff) y este ODD trabaja en su propio worktree.
- **L4 (2026-12-04, Keff):** respuesta a «la compuerta del jueves 3-dic ya pasó; hoy no hay `gcloud` ni Docker encendido; ¿en qué punto estás?»: **«Sigo con Cloud Run, nueva fecha»**. Si la nueva compuerta falla, se activa el MCP público (registro D1, opción c). Calendario propuesto por Claude Code (no confirmado por Keff): sáb 5-dic noche = compuerta; dom 6-dic colchón y calentamiento; entrega lun 7-dic.
- **Hallazgos de la exploración:**
  1. El plan inicial se hizo sobre `main` y afirmó que el servidor no existía. Existe, sin commit, en el worktree `mcp-mesa-http`. Se retiró el spec 006 que Claude Code había escrito (sin commit) por contradecir las decisiones A y B.
  2. `mcp_mesa` importa `ariadna.agentes.contratos` y `ariadna.grafo.herramientas`; esos módulos solo importan `pydantic` y la biblioteca estándar, y los `__init__.py` de `ariadna`, `agentes` y `grafo` no importan nada. Por eso la imagen no necesita LangGraph.
  3. `catalogo.py` lee `datos/catalogo_servicios.csv` junto a `mcp_mesa/`: en la imagen, `/app/datos/`.
  4. `main()` lee `MESA_HOST` (por defecto `127.0.0.1`) y `PORT` (por defecto 8000). `configuracion_http` quita espacios y saltos de línea del token (`_variable`), así que un salto de línea al final del secreto no rompe la comparación.
  5. `gcloud` no está instalado en la PC de Keff; `docker` sí, pero Docker Desktop estaba apagado.
  6. Diferencias con el tutorial de Cloud Run (S4): ver la sección «Guía para Keff».

## Guía para Keff
Nada de esto lo ejecutó Claude Code (S6). Los flags de `gcloud` salen de la documentación y de mi conocimiento de la CLI; **no los pude ejecutar porque `gcloud` no está instalado**. Si uno falla, `gcloud run deploy --help` manda.

### Antes de empezar
1. Instala Google Cloud CLI (instalador oficial: cloud.google.com/sdk/docs/install) y abre una terminal nueva. `gcloud --version` debe responder.
2. Enciende Docker Desktop. `docker info` debe responder.
3. Ten un proyecto de Google Cloud con facturación asociada (tú lo creas; Claude Code no toca cuentas, proyectos ni facturación).
4. La imagen se compila desde la raíz del repositorio, en `main`.
5. Alerta de presupuesto (consola, **antes** de desplegar): Facturación > Presupuestos y alertas > Crear presupuesto, monto bajo (por ejemplo 1 USD) y avisos al 50, 90 y 100 %. **La alerta solo avisa: no corta el gasto** (conocimiento general, no lo verifiqué hoy). El tope real es `--max-instances 1`.

### Comandos (PowerShell)
```powershell
$PROJECT = "ID_DE_TU_PROYECTO"
$REGION  = "us-central1"
$IMAGE   = "$REGION-docker.pkg.dev/$PROJECT/mesa/mesa:v1"
$SA      = "mesa-runtime@$PROJECT.iam.gserviceaccount.com"

# 1. Cuenta y proyecto
gcloud auth login
gcloud config set project $PROJECT
gcloud config set run/region $REGION

# 2. APIs (sin Cloud Build: la imagen se compila en tu PC)
gcloud services enable run.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com

# 3. Repositorio de imágenes y acceso de Docker
gcloud artifacts repositories create mesa --repository-format=docker --location=$REGION --description="Imagen de mesa"
gcloud auth configure-docker "$REGION-docker.pkg.dev"

# 4. Compilar y probar en local ANTES de subir (desde la raíz del repositorio)
docker build --platform linux/amd64 -t $IMAGE .
#    Token de PRUEBA, distinto del real (el del paso 6): vive solo en esta sesión
$env:MESA_TOKEN = uv run --no-project python -c "import secrets; print(secrets.token_urlsafe(32), end='')"
docker run -d --rm --name mesa-prueba -p 8080:8080 -e PORT=8080 -e MESA_EMPRESA_ID=ALFA -e MESA_TOKEN $IMAGE
Start-Sleep 5
uv run --no-project python scripts\verificar_mesa_remota.py http://127.0.0.1:8080
docker logs mesa-prueba
docker stop mesa-prueba; Remove-Item Env:MESA_TOKEN
#    Si no dice "RESULTADO: todo correcto", NO sigas. `-e MESA_TOKEN` (sin valor) pasa el de tu sesión.

# 5. Subir la imagen
docker push $IMAGE

# 6. Token: genéralo, pégalo tú en backend\.env como MESA_TOKEN=... y guarda el MISMO valor como secreto.
#    NO canalices el token desde PowerShell (`$t | gcloud ...`): PowerShell 5.1 puede anteponerle una marca BOM invisible
#    (U+FEFF) y el servidor lo rechaza con 401 (ocurrió el 2026-12-08). Este script lo manda como bytes exactos y lo verifica:
uv run --no-project python -c "import secrets; print(secrets.token_urlsafe(32))" | Set-Clipboard   # pégalo en backend\.env
gcloud secrets create mesa-token --replication-policy=automatic --project=$PROJECT       # crea el secreto vacío (solo la primera vez)
uv run --no-project python scripts\guardar_token_mesa.py --proyecto $PROJECT              # debe terminar en: coincide: si
Set-Clipboard -Value " "                                                                  # limpia el portapapeles

# 7. Cuenta de servicio propia, solo con permiso de leer ese secreto
gcloud iam service-accounts create mesa-runtime --display-name="mesa (Cloud Run)"
gcloud secrets add-iam-policy-binding mesa-token --member="serviceAccount:$SA" --role="roles/secretmanager.secretAccessor"

# 8. Desplegar (ESTE es el comando que requiere tu OK)
gcloud run deploy mesa `
  --image $IMAGE --region $REGION --service-account $SA `
  --allow-unauthenticated `
  --min-instances 0 --max-instances 1 `
  --cpu 1 --memory 512Mi --timeout 60 --cpu-boost `
  --set-env-vars MESA_EMPRESA_ID=ALFA `
  --set-secrets MESA_TOKEN=mesa-token:latest

# 9. Verificar desde otra red (otra PC, o esta PC con el hotspot del teléfono)
$URL = gcloud run services describe mesa --region $REGION --format "value(status.url)"
uv run --no-project python scripts\verificar_mesa_remota.py $URL      # $URL debe ser https:// (el script se niega con http:// fuera de localhost)
#    En otra PC sin backend\.env:
#    $s = Read-Host "Token" -AsSecureString; $env:MESA_TOKEN = [Net.NetworkCredential]::new('', $s).Password
```
En `backend\.env`, `MESA_URL` es `https://SERVICIO.run.app/mcp` (con `https`: el cliente de `mcp-mesa-http` acepta también `http://`, y con él el token viajaría en claro).

El salto de línea que PowerShell agrega al canalizar `$t` al secreto no rompe nada: `configuracion_http` quita espacios y saltos de línea del token (`servidor.py`, `_variable`).

### Qué vigilar
- **Paso 4:** si el contenedor no arranca en local, no subas nada. Es la primera vez que se compila esta imagen (hoy no se pudo).
- **Paso 8:** `--allow-unauthenticated` puede fallar si tu cuenta tiene una política de organización que restringe invocaciones públicas (el tutorial lo menciona). Si falla, avísame antes de cambiar nada.
- **Región:** `us-central1`; la tabla de capa gratuita de Cloud Run está calculada con ella. No verifiqué otras regiones.
- **Cloud Run > Métricas:** instancias máximas = 1 y pocas solicitudes. Los 401 llegan al contenedor y consumen cuota gratuita (a diferencia de IAM, que no cobra lo que rechaza).
- **Registros:** `gcloud run services logs read mesa --region $REGION --limit 30`. Debe haber `Auth error ... 401` de tus pruebas y ningún token. Si ves muchos 401 que no son tuyos, es tráfico de internet: el token los frena, pero cuentan como solicitudes.
- **Artifact Registry:** 0,5 GiB gratis. Cada versión nueva suma; borra las imágenes viejas cuando termines.
- **Secret Manager:** 6 versiones activas y 10 000 accesos al mes gratis; este uso queda muy por debajo.
- **Para apagar:** `gcloud run services delete mesa --region $REGION` (o solo quitar el acceso público: `gcloud run services remove-iam-policy-binding mesa --member=allUsers --role=roles/run.invoker --region $REGION`).
- **Si el token se expone:** `$t | gcloud secrets versions add mesa-token --data-file=-` y vuelve a ejecutar el paso 8 (la revisión nueva lee `latest`); cambia también `backend\.env`.
- **Costo verificado hoy (páginas de precios):** Cloud Run, facturación por solicitud: gratis hasta 180 000 vCPU-s, 360 000 GiB-s y 2 millones de solicitudes al mes; con `--min-instances 0` no cobra en reposo. Secret Manager y Artifact Registry: ver arriba. Cloud Build no se usa.

### Calentar antes de capturas y demo (S7)
Con `--min-instances 0` el primer llamado arranca el contenedor desde cero. Cloud Run mantiene una instancia ociosa hasta 15 minutos después de la última solicitud (<https://docs.cloud.google.com/run/docs/about-instance-autoscaling>).
- Unos 5 minutos antes: `uv run --no-project python scripts\verificar_mesa_remota.py $URL`. Su línea «primer llamado» te dice cuánto tarda el arranque en frío.
- Si la sesión dura más de 10 minutos sin llamadas, repítelo.
- No uses `--min-instances 1`: cobra en reposo y contradice tu decisión. No uso Cloud Scheduler: es otro servicio que configurar.
- `--cpu-boost` ya reduce el arranque; la imagen es pequeña (solo `fastmcp` y `pydantic`).

### En qué se aparta de la documentación de Cloud Run (S4)
Tutorial releído el 2026-12-04 (la página no muestra fecha de actualización): confirma `python:3.14-slim`, `fastmcp==2.13.1`, `mcp.run_async(transport="streamable-http", host="0.0.0.0", port=os.getenv("PORT", 8080))`, `gcloud run deploy ... --functional-type=mcp-server --no-allow-unauthenticated`, acceso por IAM (`roles/run.invoker`, IAP o `gcloud run services proxy`) y ninguna mención de tokens Bearer, instancias mín./máx. ni arranque en frío.

| Tutorial | Aquí | Por qué |
| --- | --- | --- |
| `--no-allow-unauthenticated` e IAM (`run.invoker`, `gcloud run services proxy`) | `--allow-unauthenticated` y Bearer en la aplicación | Con IAM activo, `Authorization` lo consume Google (espera un token de identidad), así que el Bearer no cabe; además no podrías verificar desde otra red sin `gcloud` |
| Sin autenticación propia | Bearer con `hmac.compare_digest` (ya en `mcp_mesa`) | `StaticTokenVerifier` de `fastmcp` es solo para desarrollo |
| `python:3.14-slim` | `python:3.13-slim` | El proyecto exige `>=3.13,<3.14` |
| `fastmcp==2.13.1`, `streamable-http`, `host="0.0.0.0"` en el código | `fastmcp==4.2.6` (el de `mcp-mesa-http`), `transport="http"`, host por `MESA_HOST` | La API cambió entre versiones; manda la versión instalada |
| `COPY . /app`, `uv sync` | `.dockerignore` de lista de permitidos, `requirements.txt` fijado, usuario sin privilegios, `/app` de solo lectura | Que `.env`, `.git`, pruebas y bases de datos no entren, y que el servidor no pueda escribir |
| `gcloud run deploy --source` (Cloud Build) | Compilar en tu PC, probar y `docker push` | Pruebas exactamente la imagen que despliegas; sin Cloud Build ni su cuota |
| Sin secretos | Secret Manager con cuenta de servicio propia | Token solo en `.env` y en el secreto (S5) |
| `--functional-type=mcp-server` | No se usa | Registra el servicio en Agent Registry; no verifiqué que exista en tu `gcloud` ni su costo, y D1 no lo necesita |

## Plan de emergencia (sin implementar)
> Si en la nueva compuerta (sábado 5-dic por la noche; la del jueves 3-dic pasó sin despliegue) `mesa` no responde desde otra red, se pasa a la opción (c) del registro D1: el cliente MCP, que ya tiene transporte configurable, apunta a un servidor MCP público (Microsoft Learn; confirmar el endpoint en <https://learn.microsoft.com/training/support/mcp>) sin token y sin Cloud Run. El catálogo de `consultar_catalogo` seguiría local. Cambiarían tres cosas. Primero, `agentes/permitidas.py` (SRS P-25) sumaría una herramienta de solo lectura. Segundo, el texto que devuelve el servidor externo se trataría como dato y nunca como instrucción (SRS BR-10). Tercero, la consulta enviada solo llevaría texto enmascarado, sin datos personales (SRS BR-9). Se perdería la parte «propio y en línea» de U4-3: `diseno/sistema.md` y el SRS tendrían que decirlo, y la prueba de estabilidad sería más ruidosa porque los resultados cambian. Esa ruta toca BR-9 y BR-10, así que sería SDD, no ODD.

## Pendiente
- **Compilar y ejecutar la imagen** (`docker build` y `docker run`): Docker Desktop estaba apagado. Hasta entonces, el `Dockerfile`, el `.dockerignore` (¿respeta Docker los `!` bajo `*`?) y el `requirements.txt` compilado para Linux están **escritos, no probados**.
- ~~Comprobar que `backend/mcp_mesa/` no cambió su contrato~~ Hecho el 2026-12-04 por lectura de `servidor.py` y `catalogo.py` de `main` (ver «Dependencia»). Falta comprobarlo **ejecutando** la imagen.
- Añadir `MESA_URL` y `MESA_TOKEN` a `backend/.env.example` si tu ODD `mcp-mesa-http` no lo hace (los permisos de Claude Code bloquean `.env*`).

## Evidencia
- Pruebas del script: 24 pasan el 2026-12-04 (`uv run pytest tests/test_verificar_mesa_remota.py`, Windows 11, Python 3.13; 16 del 3-dic más 8 de T5). Mutaciones: ver T1.
- Pins de la imagen (`despliegue/mesa/requirements.txt`) iguales a los de `backend/requirements.txt` para `fastmcp`, `fastmcp-slim`, `mcp`, `pydantic`, `pydantic-core`, `starlette` y `uvicorn` (comparados el 2026-12-04).
- Script contra el servidor real (copia de solo lectura de `mcp_mesa` en una carpeta temporal, `fastmcp 4.2.6`, `pydantic 2.14.4`, token aleatorio en memoria, empresa ALFA, puerto local): `sin token` HTTP 401, `token incorrecto` HTTP 401, `con token` HTTP 200 con la herramienta `consultar_catalogo` y 22 categorías de TI; código de salida 0; el registro del servidor no contiene el token. Salida completa en la conversación del 2026-12-03; no se guardó archivo.
- `requirements.txt` compilado con `uv pip compile ... --python-platform linux`: 61 paquetes; `fastmcp 4.2.6`, `fastmcp-slim 4.2.6`, `mcp 2.3.0`, `pydantic 2.14.4`; sin `langgraph`. **No instalado en Linux** (no hay Docker).
