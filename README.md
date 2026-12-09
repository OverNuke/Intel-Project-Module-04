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

Antes de confiar en algo, lee [Límites conocidos](#límites-conocidos).

## Inicio rápido, sin llaves

Levanta la web completa con respuestas simuladas. Requiere Git, `uv`, Node y npm.

```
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

```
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

Probado en Windows 11. Las órdenes para Linux y macOS no se han probado.

## Instalación

**Backend**, desde `backend/`:

```
uv sync
```

Sin `uv`:

```
python -m venv .venv
.venv\Scripts\activate           # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt  # la línea "-e ." instala el paquete ariadna
```

Con este camino, cambia `uv run` por las órdenes directas y define las variables en tu terminal.

**Frontend**, desde `frontend/`:

```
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
| `MESA_URL` | Cliente de `mesa` por HTTP |
| `MESA_TOKEN` | Cliente y servidor de `mesa` por HTTP |
| `MESA_EMPRESA_ID` | Servidor `mesa` (la consola y la API lo fijan solas en `ALFA` al usar stdio) |
| `MESA_HOST`, `PORT` | Opcionales: dirección y puerto del servidor `mesa` por HTTP |
| `LANGSMITH_TRACING`, `LANGSMITH_API_KEY` | Opcionales: trazas. Si están activas, las trazas salen de tu equipo |

`uv run python -m scripts.generar_secretos` llena `MESA_TOKEN` y las tres claves que estén vacías o falten. Con `--rotar` las reemplaza todas. Nunca muestra los valores.

## Cómo arrancar

### Consola

Requiere Gemini: **no tiene modo simulado**. Cada solicitud completa gasta varias llamadas al modelo. Desde `backend/`:

```
uv run --env-file .env python -m ariadna.consola
uv run --env-file .env python -m ariadna.consola --guion ../diseno/evidencia/sesion-consola.txt
```

Cada línea es un mensaje. Comandos: `/estado`, `/aprobar`, `/rechazar`, `/expirar`, `/correos`, `/nuevo`, `/salir`. Opciones: `--hilo`, `--guion`, `--carpeta` (por omisión `estado-consola`) y `--contacto` (solo sintético).

Sin las variables de Gemini termina con código 2 y nombra las que faltan.

### API

Desde `backend/`:

```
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

### Servidor MCP `mesa` (opcional)

La consola y la API ya lo lanzan solas por stdio. Para probarlo por HTTP en tu equipo, desde `backend/`, con `MESA_TOKEN` y `MESA_EMPRESA_ID=ALFA` en `.env`:

```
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

**Estado medido el 2026-12-07 desde un clon limpio** (`diseno/evidencia/readme-limpio.txt`): backend, 1805 pruebas pasan y 2 `en_linea` quedan excluidas; frontend, 480 pasan y **26 fallan**, todas comparaciones visuales de `e2e/flujos/visual.spec.ts` contra los tableros de diseño.

## Límites conocidos

| Límite | Detalle |
| --- | --- |
| **El correo es simulado por omisión** | Los avisos se guardan en la base (`/correos` en la consola). Con `ARIADNA_CORREO=real` (solo demostración) lo dirigido a TI sale por SMTP a un único buzón y lo demás sigue simulado. «Enviado» significa aceptado por el servidor, no entregado; `/correos` no lista los envíos reales |
| MCP en línea probado en parte | `mesa` corre en Cloud Run (HTTPS, token Bearer, máximo 1 instancia) y la consola se conectó a él el 2026-12-08 (`diseno/evidencia/despliegue-mesa-cloud-run.txt` y `despliegue-mesa-consola-nube.txt`). Falta probarlo desde otra red y con una solicitud completa |
| Sin despliegue demostrado | La web y la API solo se han ejecutado en local |
| Comparación visual en rojo | 26 casos de `visual.spec.ts` superan el 2 % de diferencia. Causa sin diagnosticar |
| Modo simulado | No ejercita Gemini, `mesa` ni festivos: no dice nada sobre la calidad de las respuestas |
| Filtro de privacidad | Por patrones. Pueden pasar datos de salud, nombres fuera de la lista, domicilio, fecha de nacimiento o algunas cuentas (SRS H-6) |
| Emergencias | Las exclusiones no entienden la negación: «Hay fuego, no es simulacro» no activa la emergencia (SRS H-12) |
| Aviso a las 24 h (FR-25) | No hay planificador: vence al usar la API (arranque o consultas) o con `/expirar` |
| Una sola empresa | Datos sintéticos de `ALFA` |

## Documentación del proyecto

| Tema | Ruta |
| --- | --- |
| Reglas y requisitos (mandan sobre el diseño) | `requisitos/SRS-logica-negocio.md` |
| Diseño, ADR y diagramas | `diseno/` |
| Evidencia reproducible | `diseno/evidencia/README.md` |
| Cambios por funcionalidad | `odd/tasks/`, `sdd/cambios/` |
| Trabajo con Claude Code | `CLAUDE.md`, `.claude/` |

El hook de contexto se comprueba con `python .claude/hooks/cargar_contexto.py --texto`, desde la raíz.
