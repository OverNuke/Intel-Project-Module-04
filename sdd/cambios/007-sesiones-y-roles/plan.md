# Plan: Cuentas, sesiones y roles (007)

**Estado:** **aprobado** por Keff el 2026-12-07 (compuerta 2 de SDD), con las precisiones 1 a 7 y la opción A de siembra (claves iniciales por variable de entorno; la BD solo guarda hashes). La pantalla 404 va en el ODD del frontend. **Categoría:** **diseñado**.
**Spec:** `spec.md` (aprobada el 2026-12-07). **Base:** `main` en `ade888e`.
**Código leído completo:** `backend/src/ariadna/api/{app,fabrica,acceso,candados}.py`, `aplicacion/{mesa,contexto,decidir_aprobacion}.py`, `tests/ayudas_api.py`, `tests/test_arquitectura_capas.py` (primeras 80 líneas). **Leído en parte:** `infraestructura/mesa_db.py` (líneas 1-140 y 180-262), `esquema.py`, `composicion.py` (`crear_aplicacion`), `vista_hilo.py` (primeras 40 líneas), `scripts/generar_secretos.py` (primeras 80 líneas), `tests/test_api_http.py` (solo los nombres de las pruebas). **No leído:** `tests/test_generar_secretos.py`, `test_api_arranque.py` y `test_api_simultaneidad.py` por dentro; antes de tocarlos se leen completos.

## Diseño

### Lo que NO cambia (se comprueba con `git diff` vacío)
`backend/src/ariadna/grafo/`, `dominio/`, `agentes/`, `grafo/puertos.py`, el estado del grafo y el checkpointer. La forma del grafo y el contrato del estado quedan igual: este cambio es una capa de identidad **alrededor** del grafo, no dentro.

### Piezas nuevas
| Archivo | Qué hace |
| --- | --- |
| `infraestructura/acceso_db.py` | `AccesoDB`, archivo propio `estado-api/acceso.db` (ya cubierto por `*.db` en `.gitignore`). Mismo patrón que `MesaDB`: una conexión, `RLock`, `journal_mode=WAL`, `busy_timeout`, DDL idempotente. Tablas: `cuentas` (id, empresa_id, correo único, nombre, rol, clave_hash, creada_en), `sesiones` (**SHA-256 del id**, no el id; cuenta_id, creada_en, ultima_actividad) y `hilos` (empresa_id, id_hilo, cuenta_id, creado_en, actualizado_en; clave primaria `(empresa_id, id_hilo)`). |
| `aplicacion/acceso.py` | Casos de uso: `iniciar_sesion`, `cuenta_de_sesion`, `renovar`, `cerrar`, `reclamar_hilo`, `mis_solicitudes`, `sembrar_cuentas`. Hash `scrypt` (formato `scrypt$n$r$p$sal$hash` para poder subir el costo después; n=2^15, r=8, p=1, `maxmem` de 64 MiB), comparación con `hmac.compare_digest`, un semáforo de 4 hashes a la vez. Si el correo no existe se verifica contra un hash falso precalculado. Reloj inyectado (`Reloj` ya existe). Constantes de la spec: 30 min de inactividad, 8 h de tope, aviso a 2 min, 5 fallos por cuenta → 15 min, 5 por IP en 60 s. |
| `scripts/` (cambio, no archivo nuevo) | `generar_secretos.py`: `SECRETOS` pasa a `MESA_TOKEN` más `ARIADNA_CLAVE_USUARIO`, `ARIADNA_CLAVE_TI` y `ARIADNA_CLAVE_SUPERVISOR` (32 bytes cada una, escritas al `.env` sin mostrarlas, igual que hoy). `MESA_APROBADOR_CLAVE` sale. |

La capa `aplicacion` es la que importa `api/`; `api/` no habla con `AccesoDB` directamente. (`test_arquitectura_capas.py` solo fija reglas para `dominio`, `agentes` y `grafo`: no limita a `api` ni a `infraestructura`.)

### Piezas que cambian
- **`api/acceso.py`:** se conserva `origen_permitido`. Salen `Credenciales`, `leer_credenciales`, `Portero` y `DESAFIO` (HTTP Basic). Entra `LimiteDeIntentos` (llave, ventana, máximo; en memoria, con reloj inyectado), una instancia por IP y otra por cuenta.
- **`api/app.py`:** `construir_app(ctx, *, acceso, ...)` reemplaza el parámetro `credenciales`. El middleware `_puerta` pasa a este **orden fijo**: (1) cabeceras de seguridad (ya existe); (2) origen en todo `POST`/`DELETE` bajo `/api` → `403 origen_no_permitido`; (3) ruta pública (`POST /api/sesion`, `GET /api/salud`) → pasa; (4) sesión válida → si no, `401 sin_sesion`; (5) rol para `/api/mesa/*` → si no es `ti`, `403 sin_acceso`; (6) se marca actividad y se deja la cuenta en `request.state`. El origen va antes que la sesión: un `POST` de otro sitio ni siquiera llega a tocar la base. Rutas nuevas: `POST|GET|DELETE /api/sesion`, `POST /api/sesion/renovar`, `GET /api/hilos`.
- **Cookie:** `ariadna_sesion` (sin el prefijo `__Host-`, que no pude verificar sobre `http://localhost`), `HttpOnly`, `SameSite=Strict`, `Path=/`, sin `Max-Age` (la expiración la manda el servidor), `Secure` si `request.url.scheme == "https"`.
- **Chat con dueño** (`mandar` y `leer_hilo`), en este orden y **antes** de tomar los candados `mensaje:` y `hilo:` (así `AccesoDB` nunca se sostiene mientras se espera otro candado: sin interbloqueo posible):
  1. Si el hilo tiene dueño y no soy yo → `404 no_existe`.
  2. Si **no** tiene dueño pero el grafo ya tiene estado para ese `id_hilo` (`ctx.grafo.get_state(...).values` no vacío) es un hilo anterior a este cambio → `404 no_existe`, tanto en `GET` como en `POST` (si no, el primero que lo mande lo secuestraría).
  3. Hilo nuevo: `POST` reclama el dueño con `INSERT OR IGNORE` y relee quién quedó; si no fui yo, `404`. `GET` de un UUID sin uso devuelve el hilo vacío y **no** crea dueño.
  4. Se conserva el `409 id_mensaje_en_otro_hilo` de 006, pero después de la comprobación de dueño.
- **Aprobar/rechazar:** dentro de `_con_solicitud` y con el candado del hilo ya tomado, **antes** de llamar a `decidir_solicitud` se escribe `aprobaciones.aprobador_cuenta_id` con `UPDATE ... WHERE estado = 'pendiente'`. Si el resultado es `llego_tarde` se borra. Así el candado garantiza que solo la decisión que de verdad se aplica queda atribuida.
- **`infraestructura/esquema.py` y `mesa_db.py`:** una columna nueva `aprobador_cuenta_id` en `aprobaciones` por el mecanismo que ya existe (`COLUMNAS_NUEVAS`, migración idempotente) y un método `anotar_aprobador`. No se agrega nada a `grafo/puertos.py`: el grafo no lo usa.
- **`api/fabrica.py`:** `crear_app` lee `ARIADNA_CLAVE_USUARIO|TI|SUPERVISOR`, abre `acceso.db` en `carpeta`, siembra y cierra la base al apagar. Ya no lee `MESA_APROBADOR_*`.

### Siembra de cuentas
`sembrar_cuentas` corre al arrancar, con tres cuentas fijas en el código (Ana Ruiz · usuario, Luis Herrera · ti, Sara Molina · supervisor; `@alfa.example`; empresa `ALFA`) y la clave de cada una tomada del entorno. Crea las que falten; si la clave del entorno ya no verifica contra el hash guardado, actualiza el hash y **borra las sesiones de esa cuenta** (rotación, igual que `--rotar`). Se hace desde el entorno y no con un script que escriba en la base porque en Cloud Run el disco no persiste (riesgo R1): al reiniciar, las cuentas se vuelven a crear solas.

### Lista de mis solicitudes (`GET /api/hilos`)
`hilos_de(cuenta, 50)` ordenado por `actualizado_en` descendente. Por cada hilo, bajo su candado, `ver_hilo` da el `estado` y los datos, y `ficha_de_aprobacion` da `referencia` y `resumen` (ya enmascarado). Se responde solo con los campos de la spec; el texto de los mensajes no se lee. `actualizado_en` se actualiza al terminar cada `POST` de mensaje y al decidir una aprobación.

## Alternativas descartadas
- **Conservar HTTP Basic junto a la sesión:** dos formas de entrar, Basic no se cierra y viaja en cada petición. Decidido retirarlo (O-5).
- **Token firmado sin estado (JWT) en la cookie:** no se puede invalidar al cerrar sesión ni al rotar una clave; la spec pide sesión en el servidor.
- **Cuentas dentro de `mesa.db`:** ensancharía `MesaDB`, que implementa los puertos del grafo y tiene dobles de prueba. Un archivo aparte no toca nada de eso.
- **`argon2` o `bcrypt`:** dependencia nueva sin autorización (`CLAUDE.md`). `scrypt` de la biblioteca estándar basta.
- **Sembrar con un script que escribe directo en la base:** no sobrevive a un disco efímero. Se siembra desde el entorno.

## Precisiones a la spec aprobada (necesitan tu OK; ninguna cambia un BR)
1. **`aprobador_rol` sigue saliendo de `config.aprobador_rol`** (`grafo/nodos.py` línea 386; hoy `agente_mesa_ti`). La sesión solo decide **quién puede** aprobar. La spec §6 decía «el rol sale de la sesión»; en realidad lo que sale de la sesión es el permiso y la referencia de cuenta, y el valor guardado en el ticket no cambia. Esto es lo que permite no tocar el grafo.
2. **La spec 006 A21 también cambia:** `/mesa/…` entrega `index.html` sin credenciales. Se suma a A5, A6, A7 y A20 en la lista de pruebas que se reemplazan.
3. **Falta o es corta una `ARIADNA_CLAVE_*` (menos de 12 caracteres) → el servidor no arranca** y el mensaje nombra la variable, nunca el valor (igual que hoy con `MESA_APROBADOR_*`).
4. **Variables nuevas:** `ARIADNA_CLAVE_USUARIO`, `ARIADNA_CLAVE_TI`, `ARIADNA_CLAVE_SUPERVISOR`; se retiran `MESA_APROBADOR_USUARIO` y `MESA_APROBADOR_CLAVE`. `CLAUDE.md` exige actualizar `.env.example`; en la spec 006 esa edición fue bloqueada por una regla de permisos, así que si vuelve a pasar te dejo las líneas para pegar.
5. **`GET /api/sesion` no cuenta como actividad**; todo lo demás autenticado sí. Si no, el contador del aviso de expiración se renovaría solo.
6. **Una ruta desconocida bajo `/api` sin sesión responde `401`**, no `404` (no se confirma qué rutas existen).
7. **El frontend actual deja de funcionar con este cambio** (ver R9): usa la ventana nativa de HTTP Basic para la mesa y el chat no manda cookie de sesión. Hasta que el ODD de acceso exista, `/mesa` y el chat darían 401. **Propongo no fusionar la rama del backend a `main` hasta que el login del frontend funcione.**

## Riesgos y cómo volver atrás
| # | Riesgo | Tratamiento |
| --- | --- | --- |
| R1 | Cloud Run no conserva disco: `acceso.db`, `mesa.db` y `estado.db` se pierden al reiniciar. Cuentas se recrean solas; hilos, aprobaciones y sesiones **no** | El despliegue está fuera de alcance, pero se dice aquí: tras un reinicio, todos vuelven a iniciar sesión y se pierde el historial. Persistencia = otro cambio |
| R2 | Detrás del proxy de Cloud Run, si uvicorn no corre con `--proxy-headers` y `--forwarded-allow-ips`, el esquema se ve como `http` y la cookie sale sin `Secure` | **No verificable aquí.** Se agrega una prueba con el esquema inyectado y queda como paso explícito del despliegue |
| R3 | Los límites de intentos viven en memoria; detrás de un proxy todos comparten IP | El límite por cuenta compensa; sigue siendo riesgo 4 de la spec 006 |
| R4 | El bloqueo por cuenta permite que alguien bloquee a Ana 15 minutos fallando a propósito | Aceptado (lo propone el sistema de diseño); no hay SSO para saltarlo |
| R5 | `scrypt` con 64 MiB por hash: 4 a la vez son 256 MiB; la instancia por omisión de Cloud Run tiene 512 MiB | El semáforo lo acota; se mide en la prueba de arranque y queda anotado |
| R6 | `GET /api/hilos` espera el candado de cada hilo; si hay un mensaje lento en curso, la lista espera | Igual que `GET /api/hilos/{id}` hoy; aceptado, 50 hilos como tope |
| R7 | Los hilos anteriores a este cambio no tienen dueño y nadie los lee por la web | Aceptado en la spec; siguen en la consola |
| R8 | Si el proceso cae entre anotar la cuenta y decidir, queda una cuenta anotada en una solicitud aún pendiente | La siguiente decisión la reescribe; no se atribuye nada a nadie por una decisión que no ocurrió |
| R9 | **Precisión 7:** ventana de incompatibilidad con el frontend actual | Rama separada y fusión condicionada al login del frontend |

**Reversa:** todo vive en una rama (`sdd/sesiones-y-roles`, creada solo cuando apruebes las tareas). Los datos existentes no se modifican: la única alteración es una columna nueva y nula en `aprobaciones` (reversible con solo ignorarla) y un archivo `acceso.db` nuevo que se puede borrar. Revertir la fusión devuelve HTTP Basic.

## Pruebas (cada una se escribe primero y se muestra fallando por la razón correcta)
Entorno: el `.venv` de `backend/` es de Windows y no corre en este entorno de nube. Para correr pytest aquí haría falta un entorno **fuera de la carpeta conectada** (`UV_PROJECT_ENVIRONMENT`), para no pisar el tuyo; si no hay acceso al registro de paquetes desde aquí (no lo he comprobado), las pruebas las corres tú en tu PC con `uv run pytest` y me pasas la salida. La línea base documentada en el ODD era 1478 pasan y 2 excluidas; **reproducida el 2026-12-07 en este entorno: 1651 pasan y 2 excluidas** (1653 recolectadas; el número documentado estaba desactualizado).

| Spec | Archivo nuevo | Técnica |
| --- | --- | --- |
| A1, A2, A3, A8, A9 | `test_api_sesion.py`, `test_acceso_sesiones.py` | `TestClient`, reloj inyectado para inactividad, tope y bloqueo de 15 min; se compara la respuesta de «clave mala» con la de «correo inexistente» |
| A4, A5, A10 | `test_api_roles.py` | Matriz rol × ruta completa; `Sec-Fetch-Site` y `Origin` ajenos con cookie válida |
| A6, A7 | `test_api_hilos_con_dueno.py` | Dos cuentas; hilo legado con estado en el grafo y sin dueño; la carrera con `threading.Barrier`, como `test_api_simultaneidad.py` |
| A11 | `test_api_roles.py` | TI aprueba: un ticket, un folio, `aprobador_cuenta_id` escrito, `aprobador_rol` igual al de configuración; `llego_tarde` borra la cuenta |
| A12 | `test_api_hilos_con_dueno.py` | Cuenta con `empresa_id` de una segunda empresa sintética |
| A13 | `test_api_privacidad_acceso.py` | Recorre una corrida completa y busca hash, clave, cookie, correos ajenos y contacto en respuestas, `caplog` y `capsys` (misma técnica que 006) |
| A14 | `test_api_mis_solicitudes.py` | Dos cuentas con hilos en distintos estados |
| A15, A16 | `test_acceso_cuentas.py` | Sembrado idempotente, rotación que borra sesiones, migración de una `mesa.db` de 006 |
| A17 | toda la suite | Línea base contra la salida final |

**Pruebas existentes que se tocan (y cómo):**
- `tests/ayudas_api.py`: `basic()` y `app_de()` se reemplazan por un `iniciar_sesion(cliente, rol)`; ningún assert cambia por esto.
- `tests/test_api_http.py`: desaparecen por la spec las de Basic (`sin_credenciales_buenas…`, `cinco_fallos…`, `pedir_sin_credenciales…`, `aprobar_desde_otro_sitio…`, `desde_el_mismo_sitio…`, `sin_las_variables_de_la_mesa…`, `las_credenciales_no_se_muestran…`) y las de la mesa pasan a sesión TI. Se listan una por una en `tareas.md` antes de tocarlas.
- `tests/test_api_arranque.py` y `test_api_simultaneidad.py`: solo el entorno y el helper.
- `tests/test_generar_secretos.py` (15 pruebas): los nombres de variable cambian; se leen completas primero.
- **Evidencia nueva:** `diseno/evidencia/acceso-pytest.txt` con la salida completa.

## Documentos que se actualizan al cerrar
`diseno/sistema.md` y `diseno/` (flujo de acceso), el contrato de la API para quien conecte el frontend (queda en este spec; `frontend/docs/api-contract.md` lo actualiza el cambio ODD), y una nota en la spec 006 de qué criterios reemplaza esta. El SRS **no se edita**: FR-51 y FR-52 siguen como propuestas, igual que hizo la spec 006 con FR-49 y FR-50.
