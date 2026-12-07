# Plan: API HTTP y servidor web de Ariadna (006)

Cómo se construye lo de `spec.md`. **Categoría: diseñado.**

## Diseño (estado, nodos, aristas, herramientas)

Grafo, estado y herramientas **sin cambios**. Capas:

```
api/            traduce HTTP: rutas, autenticación, errores, estáticos, candados
aplicacion/     reglas de lectura: vista_hilo.py y mesa.py (nuevos)
infraestructura/ mesa_db (columnas, candado, WAL), esquema (migración)
agentes/        simulados.py: agentes de diagnóstico sin guion
```

| Archivo | Qué hace |
| --- | --- |
| `aplicacion/vista_hilo.py` | `estado_de_hilo(...)` pura (17 estados), `fragmentos(texto)` y `ver_hilo(ctx, id_hilo)`: el `Hilo` |
| `aplicacion/mesa.py` | `listar_solicitudes`, `leer_borrador`, `buscar_solicitud`, `leer_resultado`, `decidir_solicitud` (envuelve `decidir_aprobacion`) |
| `aplicacion/enviar_mensaje.py` | Guarda texto enmascarado y resultado; riesgo en hilo cerrado o a medias |
| `aplicacion/expirar_pendientes.py` | Parámetro opcional `candado(id_hilo)` |
| `api/__init__.py` | `crear_app()` (fábrica para uvicorn): lee el entorno y arma todo |
| `api/app.py` | `construir_app(ctx, ...)`: rutas, cabeceras, errores. La usan las pruebas |
| `api/acceso.py` | Basic, límite de intentos, comprobación de origen |
| `api/candados.py` | Un candado por llave, que se borra cuando nadie lo usa |
| `api/estaticos.py` | `frontend/dist` |

`ver_estado` no se reutiliza para la API porque devuelve el contacto.

## Decisiones técnicas

- **Rutas `def` (síncronas):** el grafo es síncrono; FastAPI las corre en un grupo de hilos. El límite de AnyIO (40 por omisión) se sube a 100 al arrancar.
- **Candados:** orden fijo `id_mensaje` → `id_hilo`; nunca al revés, así no hay interbloqueo.
- **`MesaDB`:** `threading.RLock` en cada método. Reentrante porque `registrar_ticket` llama a `leer_contacto` dentro de su transacción.
- **Errores:** manejadores propios para validación y HTTP, y un middleware que atrapa lo demás y registra **solo la clase** de la excepción (el texto puede citar la solicitud; el 422 por omisión de FastAPI repite la entrada).
- **Estáticos:** diccionario `ruta relativa -> archivo` construido al arrancar. Una ruta que no está en el diccionario no toca el disco.
- **Tipos MIME fijos:** en Windows el registro puede dar `text/plain` a un `.js`, y con `nosniff` el navegador no lo ejecuta.

## Alternativa descartada y por qué

- **Respuesta asíncrona con sondeo:** habría que reescribir el cliente y guardar trabajos en curso.
- **`StaticFiles` de Starlette:** el diccionario es más corto de revisar y hace evidente que no hay recorridos.
- **Reconstruir la conversación desde el estado del grafo:** no guarda las respuestas de Ariadna ni lo escrito durante la espera o tras el cierre.
- **Conexión de SQLite por hilo:** cambiaría `MesaDB` entera y las pruebas usan `db.conexion`.

## Riesgos y cómo volver atrás

| Riesgo | Mitigación |
| --- | --- |
| WAL en `mesa.db` rompe una prueba que lee el archivo | Suite completa antes de cada commit |
| FastAPI mueve versiones que usa `fastmcp` | Elegir la versión compatible con `starlette` ya fijado; revisar el diff de `uv.lock` |
| `ChatGoogleGenerativeAI` y el cliente MCP compartidos entre hilos | **No probado** con el modelo real en paralelo; se declara |
| Volver atrás | Todo está en `sdd/api-http`; las columnas nuevas no estorban al código anterior |

## Pruebas

`TestClient` de FastAPI sobre el grafo real, SQLite en `tmp_path`, reloj fijo y agentes simulados. Sin red. La simultaneidad se prueba con hilos y `threading.Event`, no solo «sin errores»: se comprueba el solapamiento y el número de llamadas a cada agente.
