# Ariadna — asistente de ingreso de solicitudes de TI

Ariadna (proyecto TicketGuía AI) recibe una solicitud de TI en lenguaje natural, pregunta lo que falta, la clasifica y prepara el borrador del ticket. **Una persona de TI lo aprueba o lo rechaza; sin aprobación no hay folio ni ticket.**

Reglas del producto: el modelo propone pero no asigna la prioridad ni decide cómo se registra; el texto del usuario es un dato, nunca una instrucción; los datos personales se enmascaran antes de llegar al modelo; todos los datos son sintéticos. **Están implementadas y probadas con modelos falsos; con Gemini real no se ha medido** que ningún dato personal llegue al modelo ni que resista un engaño.

| Parte | Qué hay | Dónde |
| --- | --- | --- |
| Dominio y grafo | Reglas en Python y un grafo de LangGraph con pausa de aprobación, guardado en SQLite | `backend/src/ariadna/` |
| Agentes | Cuatro agentes con Gemini (Enrutador, Validador, Clasificador, Redactor) y un modo simulado para la API | `backend/src/ariadna/infraestructura/`, `agentes/` |
| Consola | Sesión de punta a punta desde la terminal (requiere Gemini) | `backend/src/ariadna/consola.py` |
| API y cuentas | FastAPI con sesiones y roles | `backend/src/ariadna/api/` |
| Frontend | Aplicación web (Vite y TypeScript): chat, mesa de aprobación y acceso | `frontend/` |
| MCP `mesa` | Servidor de solo lectura con `consultar_catalogo` (stdio o HTTP) | `backend/mcp_mesa/` |

Antes de confiar en algo, lee [Límites conocidos](#límites-conocidos) y [Límites del servidor](#límites-del-servidor).

## Estado del repositorio

Hay una sola rama, `main`. Todo lo que había en otras ramas está fusionado.

| Carpeta o archivo | Contenido |
| --- | --- |
| `backend/` | Paquete `ariadna`, servidor `mesa`, datos sintéticos (`datos/`), pruebas (`tests/`) y `.env.example` |
| `frontend/` | Aplicación web, pruebas de Playwright (`e2e/`) y el contrato de la API (`docs/api-contract.md`) |
| `scripts/` | `guardar_token_mesa.py` (sube secretos a Secret Manager) y `verificar_mesa_remota.py` (comprueba `mesa` en línea) |
| `despliegue/app/` | Dockerfile de la aplicación completa (API y web), su `.dockerignore` y la definición de la alerta de Cloud Monitoring |
| `Dockerfile` y `.dockerignore` (raíz) | Imagen solo del servidor `mesa` |
| `diseno/diagramas/` | Diagramas de arquitectura y de flujo del agente |
| `diseno/evidencia/` | Salidas de pruebas y de verificaciones, con su índice en `README.md` |
| `.gitleaks.toml`, `.pre-commit-config.yaml` | Detección de secretos antes de cada commit |

- **Datos:** todos son sintéticos (empresa `ALFA`).
- **Llaves:** solo en `backend/.env`, que git ignora. Nunca en código, capturas ni documentos.
- **Documentación de proceso:** el SRS, las decisiones, los ADR, los registros de cada cambio y las instrucciones de trabajo se conservan fuera del repositorio. Por eso algunos comentarios y nombres de prueba citan etiquetas (`BR-`, `FR-`, `D-`, `Q-`) que remiten a esos documentos y no se pueden abrir aquí.

## Inicio rápido, sin llaves

Levanta la web completa con respuestas simuladas. Requiere Git, `uv`, Node y npm.

```text
git clone <url-del-repositorio> ariadna
cd ariadna/frontend
npm ci
npm run build
cd ../backend
uv sync
copy .env.example .env                      # Linux/macOS: cp .env.example .env
uv run python -m scripts.generar_secretos   # llena las claves sin mostrarlas
```

Abre `backend/.env`, pon `ARIADNA_AGENTES=simulados` y `LANGSMITH_TRACING=false`, y arranca:

```text
uv run --env-file .env uvicorn ariadna.api:crear_app --factory --host 127.0.0.1 --port 8080
```

Entra a <http://localhost:8080/>. La clave de cada cuenta está en `backend/.env`:

| Cuenta (sintética) | Rol | Variable con su clave |
| --- | --- | --- |
| `ana.ruiz@alfa.example` | usuario | `ARIADNA_CLAVE_USUARIO` |
| `luis.herrera@alfa.example` | TI (el único que entra a la mesa) | `ARIADNA_CLAVE_TI` |
| `sara.molina@alfa.example` | supervisor | `ARIADNA_CLAVE_SUPERVISOR` |

## Requisitos

| Herramienta | Versión | Para qué |
| --- | --- | --- |
| Python | 3.13 (`>=3.13,<3.14`) | Backend |
| `uv` | probado con 0.11.17 | Entorno y órdenes del backend |
| Node y npm | Node `^20.19.0` o `>=22.12.0`; probado con 24 | Frontend |
| Google Chrome instalado | probado con 158 | Solo las pruebas del frontend |
| Llave de Gemini | — | Consola y API con agentes reales |
| Docker | — | Solo para construir las imágenes del servidor |

Probado en Windows 11. Las órdenes para Linux y macOS no se han probado.

## Instalación

**Backend**, desde `backend/`:

```text
uv sync
```

Sin `uv`:

```text
python -m venv .venv
.venv\Scripts\activate           # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt  # la línea "-e ." instala el paquete ariadna
```

Con este camino, cambia `uv run` por las órdenes directas y define las variables en tu terminal.

**Frontend**, desde `frontend/`:

```text
npm ci
```

Hay dos `requirements.txt` y no son lo mismo:

| Archivo | Para qué |
| --- | --- |
| `backend/requirements.txt` | Dependencias del backend con versiones fijas, exportadas de `backend/uv.lock`. Incluye `pytest`. |
| `requirements.txt` (raíz) | Solo herramientas del repositorio (`pre-commit`, que ejecuta gitleaks). No instala Ariadna. |

Para regenerar el primero después de cambiar dependencias: `uv export --no-hashes -o requirements.txt`, desde `backend/`.

## Variables de entorno

Van en `backend/.env`, que git ignora. La plantilla es `backend/.env.example`. Nunca subas valores.

| Variable | Cuándo hace falta |
| --- | --- |
| `ARIADNA_CLAVE_USUARIO`, `ARIADNA_CLAVE_TI`, `ARIADNA_CLAVE_SUPERVISOR` | Siempre para la API: sin ellas no arranca |
| `ARIADNA_AGENTES` | API: `gemini` (por omisión) o `simulados` |
| `ARIADNA_CONTACTO_SOLICITANTE` | API, opcional: contacto sintético del solicitante |
| `ARIADNA_CORREO` | Opcional: `simulado` (por omisión) o `real` |
| `ARIADNA_SMTP_USUARIO`, `ARIADNA_SMTP_CLAVE`, `ARIADNA_CORREO_DEMO` | Solo con `ARIADNA_CORREO=real`: cuenta que envía, su contraseña de aplicación y el buzón de demostración |
| `GOOGLE_API_KEY` | Agentes reales |
| `ARIADNA_MODELO_PRINCIPAL`, `ARIADNA_MODELO_REDACTOR`, `ARIADNA_MODELO_RESPALDO` | Agentes reales |
| `MESA_TRANSPORT` | Opcional: `stdio` (por omisión) o `http` |
| `ARIADNA_PROXY_SALTOS` | Opcional, de 0 a 3 (0 por omisión): cuántos proxies de confianza hay delante de la API. Con 1 (Cloud Run, lo fija `despliegue/app/Dockerfile`) el límite de intentos cuenta la última entrada de `X-Forwarded-For`, la que agrega el proxy. En local, déjala sin definir |
| `MESA_URL` | Cliente de `mesa` por HTTP |
| `MESA_TOKEN` | Cliente y servidor de `mesa` por HTTP |
| `MESA_ESPERA` | Opcional: segundos que el cliente espera a `mesa` (15 por omisión; un `mesa` dormido en Cloud Run tarda más en arrancar) |
| `MESA_EMPRESA_ID` | Servidor `mesa` (la consola y la API lo fijan solas en `ALFA` al usar stdio) |
| `MESA_HOST`, `PORT` | Opcionales: dirección y puerto del servidor `mesa` por HTTP |
| `LANGSMITH_TRACING`, `LANGSMITH_API_KEY` | Opcionales: trazas. Si están activas, las trazas salen de tu equipo |

`uv run python -m scripts.generar_secretos` llena `MESA_TOKEN` y las tres claves que estén vacías o falten. Con `--rotar` las reemplaza todas. Nunca muestra los valores.

## Cómo arrancar

### Consola

Requiere Gemini: **no tiene modo simulado**. Cada solicitud completa gasta varias llamadas al modelo. Desde `backend/`:

```text
uv run --env-file .env python -m ariadna.consola
uv run --env-file .env python -m ariadna.consola --guion ../diseno/evidencia/sesion-consola.txt
```

Cada línea es un mensaje. Comandos: `/estado`, `/aprobar`, `/rechazar`, `/expirar`, `/correos`, `/nuevo`, `/salir`. Opciones: `--hilo`, `--guion`, `--carpeta` (por omisión `estado-consola`) y `--contacto` (solo sintético).

Sin las variables de Gemini termina con código 2 y nombra las que faltan.

### Casos de prueba con LangSmith

Nueve casos (3 normales, 3 límite, 3 de error), cada uno en una traza con etiquetas (`tipo:…`, `caso:…`) y metadatos. La tabla de lo esperado está en [`diseno/evidencia/casos-langsmith.md`](diseno/evidencia/casos-langsmith.md). En `backend/.env` hacen falta `LANGSMITH_TRACING=true`, `LANGSMITH_API_KEY` y, si quieres un proyecto propio, `LANGSMITH_PROJECT`. Desde `backend/`:

```text
uv run python -m scripts.correr_casos --listar
uv run --env-file .env python -m scripts.correr_casos --solo L1,E3
uv run --env-file .env python -m scripts.correr_casos
```

El segundo comando no llama al modelo. El tercero gasta cuota de Gemini. Las trazas salen de tu equipo hacia LangSmith; los datos son sintéticos y el correo siempre es simulado. Opciones: `--listar`, `--solo`, `--repetir` y `--version` (marca las trazas para comparar antes y después de un cambio).

Los resultados de la última corrida están en [`diseno/evidencia/anexo-langsmith.md`](diseno/evidencia/anexo-langsmith.md). Para regenerar los diagramas a partir de las trazas guardadas en LangSmith:

```text
cd backend
uv run --env-file .env python ../diseno/evidencia/exportar_trazas.py <carpeta-temporal>
node ../diseno/evidencia/renderizar_trazas.cjs <carpeta-temporal>
```

### API

Desde `backend/`:

```text
uv run --env-file .env uvicorn ariadna.api:crear_app --factory --host 127.0.0.1 --port 8080
```

- Usa el puerto 8080: el frontend en desarrollo apunta ahí.
- Comprobación sin sesión: <http://localhost:8080/api/salud> devuelve el estado y el modo de agentes.
- Con `ARIADNA_AGENTES=simulados` avisa al arrancar: respuestas fijas, sin Gemini, sin `mesa` y sin festivos.
- Los datos quedan en `backend/estado-api/` (los `*.db` no se suben).
- Si existe `frontend/dist`, la API sirve la web en `/`. Después de compilar de nuevo, reiníciala.
- Para exponerla a otros equipos cambia `--host` a `0.0.0.0`, detrás de HTTPS.

### Frontend

Desde `frontend/`:

| Orden | Resultado |
| --- | --- |
| `npm run dev` | <http://localhost:5173/> con **datos simulados en el navegador**; no usa la API |
| `npm run dev` y abrir `http://localhost:5173/?api=real` | Desarrollo contra la API del puerto 8080 |
| `npm run build` | Compila a `frontend/dist`, que sirve la API |

### Pruebas de usabilidad

Un solo comando compila la web, arranca la API en <http://localhost:8080/> y abre el navegador. Solo Windows. Desde la raíz del repositorio:

| Orden | Resultado |
| --- | --- |
| `powershell -ExecutionPolicy Bypass -File scripts\probar_usabilidad.ps1` | Flujo completo con agentes simulados, sin llave |
| Añadir `-Limpio` | Empieza sin solicitudes anteriores (para cada participante). El estado previo queda en `backend/estado-api-<fecha-hora>/` |
| Añadir `-Gemini` | Respuestas reales; requiere la llave en `backend/.env` y gasta cuota |

El script imprime las cuentas y una contraseña de prueba, que vale solo mientras se arranca así. Abre el usuario en una ventana normal y TI en una de incógnito. Con agentes simulados el borrador es siempre el mismo, escriba lo que escriba el participante. Cinco contraseñas mal escritas bloquean el acceso; reiniciar el script lo desbloquea. Para cada participante usa una ventana de incógnito nueva.

### Servidor MCP `mesa` (opcional)

La consola y la API ya lo lanzan solas por stdio. Para probarlo por HTTP en tu equipo, desde `backend/`, con `MESA_TOKEN` y `MESA_EMPRESA_ID=ALFA` en `.env`:

```text
uv run --env-file .env python -m mcp_mesa --http
```

Escucha en `127.0.0.1:8000`; el cliente usa `MESA_TRANSPORT=http` y `MESA_URL=http://127.0.0.1:8000/mcp`. El `Dockerfile` de la raíz construye solo este servidor.

## Pruebas

| Desde | Orden | Qué cubre |
| --- | --- | --- |
| `backend/` | `uv run pytest` | Todo el backend sin llaves ni modelos. Excluye las pruebas `en_linea` |
| `backend/` | `uv run pytest -m en_linea` | Servicios reales por red; las de Gemini necesitan llave y gastan cuota |
| `frontend/` | `npm run typecheck` | Tipos |
| `frontend/` | `npm test` | Playwright con el Chrome instalado. Usa datos simulados: **no prueba el backend** |

`npm test` levanta `npm run dev` por su cuenta y reutiliza lo que ya esté en el puerto 5173: cierra otros servidores antes de correrlo.

Dos archivos de pruebas (`e2e/flujos/visual.spec.ts` y `textos-literales.spec.ts`) comparan la app con los tableros de diseño exportados, que **no están en el repositorio**. Si defines `ARIADNA_TABLEROS` con la carpeta de los tableros (la que tiene `canvas.json` y los `.dc.html`), se ejecutan; si no, se omiten con un aviso y el resto de `npm test` sigue igual.

**Cifras medidas el 2026-12-09** en el árbol de trabajo, sin clonar de nuevo:

| Prueba | Resultado |
| --- | --- |
| Backend, `uv run pytest` | 2059 pasan; 2 `en_linea` excluidas |
| Frontend, `npm run typecheck` y `npm run build` | Sin errores |
| Frontend, `npm test` sin `ARIADNA_TABLEROS` | 525 pasan, 62 omitidas, 0 fallan |
| Frontend, `npm test` con `ARIADNA_TABLEROS` | 561 pasan y **26 fallan**: son comparaciones visuales de `visual.spec.ts` que superan el 2 % de diferencia. Causa sin diagnosticar |

## Servidor

Medido el 2026-12-09 con `gcloud` (solo lectura). La URL de cada servicio no se escribe aquí.

### Qué está desplegado

Dos servicios de Cloud Run, en la región `us-central1`, separados:

| | `ariadna-app` | `mesa` |
| --- | --- | --- |
| Qué es | API y web de Ariadna en un solo contenedor | Servidor MCP de solo lectura (`consultar_catalogo`) |
| Imagen | `despliegue/app/Dockerfile` | `Dockerfile` de la raíz |
| Instancias mínima / máxima | 0 / 1 | 0 / 1 |
| CPU, memoria | 1 vCPU, 1 GiB | 1 vCPU, 512 MiB |
| Concurrencia, tiempo máximo | 10 solicitudes, 300 s | 80 solicitudes, 60 s |
| Arranque rápido de CPU | Sí | Sí |
| Acceso | Público a nivel de IAM (`allUsers` con `roles/run.invoker`); entra con sesión | Público a nivel de IAM; exige `Authorization: Bearer` |
| Disco | Efímero, sin volúmenes | Efímero, sin volúmenes |

**Variables** (solo nombres; los valores no se escriben):

| Servicio | Variables | Secretos (variable ← secreto de Secret Manager) |
| --- | --- | --- |
| `ariadna-app` | `ARIADNA_AGENTES`, `ARIADNA_CORREO`, `ARIADNA_MODELO_PRINCIPAL`, `ARIADNA_MODELO_REDACTOR`, `ARIADNA_MODELO_RESPALDO`, `LANGSMITH_TRACING`, `MESA_TRANSPORT`, `MESA_URL`, `MESA_ESPERA` | `GOOGLE_API_KEY` ← `google-api-key`; `ARIADNA_CLAVE_USUARIO` ← `ariadna-clave-usuario`; `ARIADNA_CLAVE_TI` ← `ariadna-clave-ti`; `ARIADNA_CLAVE_SUPERVISOR` ← `ariadna-clave-supervisor`; `MESA_TOKEN` ← `mesa-token` |
| `mesa` | `MESA_EMPRESA_ID` | `MESA_TOKEN` ← `mesa-token` |

Además hay una alerta de Cloud Monitoring («alguien entró al sistema») activa y con un canal de notificación. Su definición está en `despliegue/app/alerta-entrada.json`.

Comprobación del 2026-12-09, sin sesión y sin llamar a Gemini:

| Petición | Resultado |
| --- | --- |
| `GET /api/salud` en `ariadna-app` | 200, `{"estado":"ok","agentes":"gemini"}`. Tardó 38,6 s porque el servicio estaba dormido |
| `GET /api/hilos` en `ariadna-app` | 401 |
| `GET /` en `ariadna-app` | 200, la web |
| `GET /mcp` en `mesa`, sin token | 401 |

**No comprobado en esa sesión:** que `ariadna-app` llame a `mesa` por HTTP y que una solicitud completa de punta a punta funcione en la nube. Los valores de las variables no se leyeron; que el correo es simulado se deduce de que no hay ninguna variable ni secreto `ARIADNA_SMTP_*`.

### Cómo se despliega

Las órdenes salen del `Dockerfile` de cada imagen, de `scripts/guardar_token_mesa.py` y de la configuración que devolvió `gcloud`. **No se ejecutaron al preparar esta entrega: están sin probar hoy.** Sustituye `<PROYECTO>` y `<IMAGEN>` (por ejemplo `us-central1-docker.pkg.dev/<PROYECTO>/mesa/ariadna-app:v3`).

1. Sube los secretos desde `backend/.env`, sin mostrarlos (en PowerShell no los canalices a `gcloud`: antepone un BOM):

   ```text
   python scripts/guardar_token_mesa.py --proyecto <PROYECTO> --secreto mesa-token=MESA_TOKEN --secreto ariadna-clave-ti=ARIADNA_CLAVE_TI
   ```

2. Construye y sube la imagen (desde la raíz del repositorio):

   ```text
   docker build --platform linux/amd64 --provenance=false -f despliegue/app/Dockerfile -t <IMAGEN> .
   docker push <IMAGEN>
   ```

   Para `mesa`: `docker build --platform linux/amd64 -t <IMAGEN> .` (usa el `Dockerfile` de la raíz).

3. Despliega. Si el servicio ya existe y solo cambia la imagen, basta esto: Cloud Run conserva el resto de la configuración.

   ```text
   gcloud run deploy ariadna-app --image <IMAGEN> --region us-central1
   ```

   Para crearlo de cero, añade la configuración de la tabla: `--allow-unauthenticated --min-instances 0 --max-instances 1 --cpu 1 --memory 1Gi --concurrency 10 --timeout 300 --cpu-boost`, más `--set-env-vars` y `--set-secrets` con los nombres de arriba.

4. Comprueba sin sesión: `/api/salud` debe dar 200 y `/api/hilos`, 401. Para `mesa`: `python scripts/verificar_mesa_remota.py <URL>`, desde la raíz (toma `MESA_TOKEN` de `backend/.env`).

Un push a `main` **no** despliega estos dos servicios: se despliegan a mano con `gcloud`.

### Cómo se revierte

Cada despliegue crea una revisión. Para volver a una anterior:

```text
gcloud run revisions list --service ariadna-app --region us-central1
gcloud run services update-traffic ariadna-app --region us-central1 --to-revisions <REVISION>=100
```

Volver a una revisión también crea instancias nuevas: el estado en disco se pierde (ver abajo).

### Cómo se apaga

- Cerrar el acceso sin borrar nada: `gcloud run services remove-iam-policy-binding ariadna-app --region us-central1 --member=allUsers --role=roles/run.invoker`
- Borrar el servicio: `gcloud run services delete ariadna-app --region us-central1`
- Lo mismo con `mesa`.

## Límites del servidor

| Límite | Detalle |
| --- | --- |
| **Disco efímero** | El estado (hilos, tickets, folios, sesiones) vive en SQLite dentro del contenedor, sin volumen. **Un reinicio, un redespliegue o que el servicio se duerma (mínimo 0 instancias) borra todo y los folios vuelven a empezar.** No hay copia de seguridad |
| **Una sola instancia** | El máximo es 1: SQLite no se comparte entre instancias. Más tráfico del que una instancia atiende en 10 solicitudes a la vez espera o recibe error |
| **Arranque en frío** | Con mínimo 0, la primera petición después de un rato sin uso tardó 38,6 s en `/api/salud`. |
| **Correo simulado** | Los avisos se guardan en la base, no se envían. No hay variables `ARIADNA_SMTP_*` en el servicio (deducido de los nombres, no de los valores). Con `ARIADNA_CORREO=real` solo lo dirigido a TI sale por SMTP, a un único buzón de demostración |
| **Protección de acceso** | Cloud Run no pide identidad (cualquiera con la URL llega). La app exige sesión con tres roles; `mesa` exige un token Bearer. Sin sesión, las rutas protegidas responden 401 (comprobado). No hay restricción por IP ni por organización |
| **Límites de uso que existen** | Acceso: 5 fallos por IP en 60 s bloquean 60 s, y 5 fallos por cuenta en 15 min bloquean 15 min (en memoria: se reinician con el proceso). Sesión: 30 min de inactividad y 8 h como máximo. Mensaje: hasta 4000 caracteres en la API. Lista de solicitudes: 50. Preguntas de aclaración: 3 por omisión (1 a 15 por empresa) |
| **Límites que no existen** | En el código no encontré un tope de mensajes ni de llamadas a Gemini por cuenta o por IP, ni un presupuesto. Quien tenga la clave de una cuenta puede gastar cuota de Gemini. Hay que vigilarlo en Google Cloud |
| Trazas | `LANGSMITH_TRACING` está definida y no hay ningún secreto `LANGSMITH_API_KEY` en el servicio: las trazas no pueden salir (deducido de los nombres) |

**Costo aproximado.** Con mínimo 0 instancias, Cloud Run no cobra en reposo y el uso ligero cabe en su nivel gratuito (180 000 vCPU-s, 360 000 GiB-s y 2 millones de solicitudes al mes). Mantener una instancia siempre encendida en ambos servicios durante una semana costaría unos 5,29 USD (tarifa de reposo de 0,0000025 USD por vCPU-s y por GiB-s en `us-central1`, sin descontar el nivel gratuito). Las alertas de Cloud Monitoring no se cobran hasta el 1 de septiembre de 2027 como pronto. **El costo de Gemini no está incluido:** depende de la llave y del modelo. Fuentes: <https://cloud.google.com/run/pricing> y <https://cloud.google.com/monitoring/pricing>, leídas el 2026-12-09 por quien preparó el despliegue; no las volví a comprobar al escribir esta sección.

## Límites conocidos

| Límite | Detalle |
| --- | --- |
| **El correo es simulado por omisión** | Los avisos se guardan en la base (`/correos` en la consola). Con `ARIADNA_CORREO=real` (solo demostración) lo dirigido a TI sale por SMTP a un único buzón y lo demás sigue simulado. «Enviado» significa aceptado por el servidor, no leído; `/correos` no lista los envíos reales. **La respuesta solo dice «ya avisé» (o «lo pasé de inmediato…») si el aviso salió a una persona**: con el correo simulado, o en modo real para lo que no va a TI, dice «No pude avisar a una persona del área; comunícate directamente con la mesa de TI» (spec 012). Los hilos guardados antes de ese cambio cuentan como «no entregado» |
| MCP en línea probado en parte | `mesa` corre en Cloud Run (HTTPS, token Bearer, máximo 1 instancia) y la consola se conectó a él el 2026-12-08 (`diseno/evidencia/despliegue-mesa-cloud-run.txt` y `despliegue-mesa-consola-nube.txt`). Falta probarlo desde otra red y con una solicitud completa |
| Despliegue en la nube probado en parte | `ariadna-app` y `mesa` responden como describe [Servidor](#servidor). La cookie de sesión con `Secure` detrás de Cloud Run y una solicitud completa en la nube no se han probado |
| Comparación visual en rojo | 26 casos de `visual.spec.ts` superan el 2 % de diferencia y solo corren con `ARIADNA_TABLEROS`. Causa sin diagnosticar |
| Modo simulado | No ejercita Gemini, `mesa` ni festivos: no dice nada sobre la calidad de las respuestas |
| Filtro de privacidad | Por patrones. Pueden pasar datos de salud, nombres fuera de la lista, domicilio, fecha de nacimiento o algunas cuentas. Las contraseñas se ocultan solo en las formas probadas |
| Emergencias | Las exclusiones («simulacro», «ejemplo») entienden solo una lista cerrada de negaciones: «no es», «no fue», «no era» y «no se trata de», solas o con «un/una» («Hay fuego, no es simulacro» sí activa). Cualquier otra, como «nunca fue simulacro», sigue sin entenderse y la oración queda excluida. Los falsos positivos «No hay fuego» y «No hay nadie herido» siguen activando (se prefiere avisar de más) |
| Aviso a las 24 h | No hay planificador: vence al usar la API (arranque o consultas) o con `/expirar` |
| Una sola empresa | Datos sintéticos de `ALFA` |
| Cifras de «Seguimiento del agente» | Solo las ve la cuenta de supervisor y son totales desde que existe la base: en la nube se reinician con el servidor, así que no hay tendencia. No miden adopción, satisfacción ni tiempo ahorrado. Definiciones en `diseno/metricas.md` |

## Documentación incluida

| Tema | Ruta |
| --- | --- |
| Contrato entre el frontend y la API | `frontend/docs/api-contract.md` |
| Diagramas de arquitectura y flujo del agente | `diseno/diagramas/` |
| Evidencia reproducible | `diseno/evidencia/README.md` |
| Despliegue | `despliegue/app/` y la sección [Servidor](#servidor) |
