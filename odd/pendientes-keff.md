# Pendientes de Keff — variables de `.env` y siguientes pasos

Fecha: 2026-12-05 · Estado del repo al escribirlo: rama `main`, árbol limpio, último commit `ea1020f` (cliente de Nager.Date y políticas de reintento).

Cómo leer las etiquetas: **verificado** = lo comprobé en el código o en la librería instalada hoy; **documentado** = lo dice un ODD, pero hoy no lo releí en el código; **no verificado** = no pude comprobarlo.

---

## Parte 1. Qué hay que escribir en `.env`

No puedo leer `backend/.env.example` (una regla de permisos de esta sesión lo bloquea), así que **no sé qué contiene hoy**. Compara esta tabla con tu archivo y agrega lo que falte. Todos los valores de ejemplo son sintéticos; las llaves reales solo van en `.env`, que git ignora.

### 1.1 Servidor y cliente `mesa` (MCP)

| Variable | Quién la lee | Obligatoria | Valor por defecto | Ejemplo para `.env.example` | Estado |
| --- | --- | --- | --- | --- | --- |
| `MESA_EMPRESA_ID` | servidor, y cliente en modo `stdio` | Sí (falla con `ConfiguracionInvalida` si falta) | ninguno | `ALFA` | verificado (`mcp_mesa/servidor.py:96`, `cliente_mesa.py:53`) |
| `MESA_TRANSPORT` | cliente | No | `stdio` | `stdio` (o `http`) | verificado (`cliente_mesa.py:47`) |
| `MESA_URL` | cliente en modo `http` | Sí, solo si `MESA_TRANSPORT=http` | ninguno | `http://127.0.0.1:8000/mcp` | verificado (`cliente_mesa.py:58-62`) |
| `MESA_TOKEN` | servidor en modo `--http` (obligatorio) y cliente en modo `http` | Sí en `http`; vacío en `stdio` | ninguno | déjalo **vacío** en el ejemplo; en tu `.env` pon una cadena larga al azar | verificado (`servidor.py:117`); la parte del cliente, documentada |
| `MESA_HOST` | servidor `--http` | No | `127.0.0.1` | `127.0.0.1` | verificado (`servidor.py:125`) |
| `PORT` | servidor `--http` (Cloud Run lo entrega) | No | `8000` | `8000` | verificado (`servidor.py:109-112`; acepta 1 a 65535) |

Notas:
- Modo `stdio` (el más simple para trabajar en local): solo `MESA_EMPRESA_ID`. El cliente lanza el servidor como proceso hijo.
- Modo `http`: arranca primero el servidor con `MESA_TOKEN` y `MESA_EMPRESA_ID`, y el cliente usa el **mismo** `MESA_TOKEN` en su `.env`.
- Un token incorrecto o ausente da 401 (documentado en `odd/tasks/mcp-mesa-http.md`, S1).

### 1.2 Modelo (Gemini)

| Variable | Para qué | Estado |
| --- | --- | --- |
| `GOOGLE_API_KEY` (o `GEMINI_API_KEY`) | La lee `langchain-google-genai` 4.5.4 al crear `ChatGoogleGenerativeAI`. | Nombres **verificados** en el código instalado de la librería. **No verificado**: cuál de las dos gana si pones las dos; usa solo una. |

Importante: **hoy ningún código del repo crea el modelo** (no hay raíz de composición; `abrir_aplicacion` recibe todo de quien la llama). Así que la llave todavía no se usa; la necesitarás cuando se conecte el grafo con un modelo real (ver Parte 2, paso 5). Valor de ejemplo para `.env.example`: déjalo vacío.

### 1.3 Lo que NO es variable de entorno (no lo escribas en `.env`)

| Dato | Dónde vive | Por qué |
| --- | --- | --- |
| URL de Nager.Date | parámetro `url_base` de `FestivosNager`, por defecto `https://date.nager.at` | Servicio público sin llave. Es constante de código. |
| Tiempo de espera (5 s) y esperas (1 s y 3 s) de Nager | `festivos_con_reintentos.py` | Registro M6. |
| Esperas del modelo (10, 30 y 60 s) | `reintentos_modelo.py` | Registro M5, FR-27. |
| `RECURSION_LIMIT = 20` | `aplicacion/enviar_mensaje.py` | Registro M3; medido, no configurable. |

### 1.4 Decisiones tuyas que cambiarían esta lista

- **¿Quieres la URL de Nager como variable (`NAGER_URL`)?** Hoy no existe. Si la quieres: agrégala tú a `.env.example` y dime; yo cambio el constructor para leerla. (O me das permiso de lectura sobre `backend/.env.example` y la agrego yo.)
- **Gmail (avisos por correo):** sin decidir si va por API de Gmail o por SMTP. **No sé qué variables harían falta**, así que no las inventé. Cuando decidas, las listamos.
- **LangSmith / trazas:** no verificado si el código usa alguna variable; no encontré ninguna en `backend/src` ni en `mcp_mesa`.

---

## Parte 2. Siguientes pasos para ti (sin mí)

Todos los comandos, desde `backend/`, salvo que diga otra cosa.

### Paso 1. Dejar el entorno listo (5 min)
1. `uv sync`
2. Copia `backend/.env.example` a `backend/.env` y completa la Parte 1 (como mínimo `MESA_EMPRESA_ID=ALFA`).
3. Confirma que `.env` no aparece en `git status` (está ignorado).

### Paso 2. Comprobar que todo sigue verde (4 min)
- `uv run pytest` → esperado: **1348 passed, 1 deselected** (la deseleccionada es la prueba contra Nager real). Verificado hoy: 1348 passed.
- Si el número es otro, no sigas: pásame la salida.

### Paso 3. Probar Nager.Date a mano (1 min, hace UNA petición GET con año y país)
```
uv run python -c "from ariadna.infraestructura.festivos_nager import FestivosNager; f = FestivosNager(); print(f.consultar(2026)); f.cerrar()"
```
Esperado: una lista de fechas `datetime.date` de México (por ejemplo, 2026-01-01 y 2026-12-25). Sin red debe fallar con un error de conexión o de tiempo agotado (el tope es de 5 s por intento; en Windows una conexión rechazada en local llegó a tardar ~6 s). También puedes correr solo la prueba real: `uv run pytest -m en_linea`.

### Paso 4. Probar el servidor `mesa` (10 min)
- Modo stdio: se prueba solo a través del cliente; basta con que la suite pase.
- Modo HTTP, en una terminal: `uv run python -m mcp_mesa --http` (necesita `MESA_TOKEN` y `MESA_EMPRESA_ID` en `.env` o en el entorno). Sin `MESA_TOKEN` debe salir con código 2 y un mensaje claro; con un token incorrecto desde el cliente, 401.

### Paso 5. Código que falta (la parte grande; mejor hacerlo conmigo, con diseño aprobado primero)
Orden sugerido, de lo simple a lo complejo:
1. **Raíz de composición (`main`)**: armar `FestivosConReintentos(FestivosNager())`, el cliente `mesa`, el modelo con `traducir_errores` y pasar todo a `abrir_aplicacion`. Hoy nada de esto está conectado. Aquí se usa `GOOGLE_API_KEY`.
2. **Gmail**: decidir API o SMTP antes de escribir nada.
3. **Frontend**: hay un spec en `odd/tasks/frontend-prototipo.md` (rama `feat/frontend-diseno` en su día). Revisa si el estado de esa rama coincide con tu copia local antes de seguir.
4. **Despliegue de `mesa`**: `diseno/sistema.md:77` prevé un `Dockerfile` (Python 3.13) y un `compose.yaml` en `backend/`, pero **hoy no hay ninguno versionado** (verificado con `git ls-files`). Mi memoria del 4-dic hablaba de una imagen aún sin compilar; puede estar en otra rama o worktree (no verificado).

### Paso 6. Decisiones que me debes (cada una cabe en una frase)
1. `FestivosConReintentos` hoy reintenta **cualquier** excepción (también un 404 o una respuesta que no es lista). La revisión nativa lo marcó (advertencia informativa; yo no vi el texto completo). ¿Lo limitamos a fallos transitorios (red, tiempo agotado, 5xx, 429)?
2. ¿`NAGER_URL` como variable de entorno, sí o no? (Parte 1.4.)
3. ¿Gmail por API o por SMTP?
4. Tras un error 4xx o un corte de red, el hilo queda a medias y el siguiente mensaje del mismo hilo lanza `HiloInterrumpido` (límite aceptado). ¿Lo cerramos? Toca el checkpoint, así que sería un cambio SDD, no ODD.

### Paso 7. Cosas pequeñas que quedaron colgando
- `odd/tasks/alinear-docs.md` (sección «Pendiente de Keff») pide generar `diseno/evidencia/etapa-2-pytest.txt`. Ese archivo **ya existe** (verificado hoy), así que esa línea del ODD está desactualizada; falta solo el commit de esa edición si no lo hiciste.
- Las advertencias del linter (líneas largas de más de 100 caracteres) en `festivos_nager.py` y su prueba son estilo del editor, no errores; el repo no fija un límite de línea que yo haya visto. Decide si quieres uno.

### Prompt para retomar conmigo
> Lee `odd/pendientes-keff.md`. Ya completé la Parte 1 (variables) y decidí: (1) …, (2) …, (3) …, (4) …. Empieza por la raíz de composición (diseño primero).

---

## Reglas del repo que siguen vigentes
- Diseño aprobado por ti antes de escribir código de producto.
- Prueba que falla primero; no se cambian pruebas para que pasen.
- No commit ni push sin que lo pidas. Nunca pegues una llave en un archivo versionado ni en un mensaje.
