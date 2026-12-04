# Tareas: persistencia de la aprobación y registro (cambio 004)

**Estado:** aprobadas por Keff el 2026-12-03 (compuerta 3 de `sdd/README.md` cumplida). Implementación y evidencia hechas el 2026-12-03 (compuerta 4): E1, bloques A y B, Z1, Z2 y Z3. Z3 aprobado por Keff y guardado el 2026-12-03; el OK sobre A3 también. Sin commit ni push. **Spec:** `spec.md` (aprobada el 2026-12-02). **Plan:** `plan.md` (aprobado el 2026-12-02: opción A, editar `tests/_proceso.py`; opción X, `abrir_aprobacion` devuelve el valor guardado). **Registro de decisiones:** v1.3 (3-dic), leído completo.
Citas con prefijo: «registro D10», «spec 004 M4b», «SRS FR-25». Un ID sin prefijo es ambiguo (ejemplo: «registro D1» es el MCP en línea; «spec 004 D1» deja `registrar_ticket` como función local).

Reglas para todos los pasos:
- Primero la prueba, ejecutada y vista fallar **por la razón correcta**; después la implementación mínima; después la prueba pasando. Si el rojo es por otro motivo, detenerse y avisar a Keff.
- No se cambia ni se borra una prueba existente para que pase. Hay **dos ediciones declaradas**: una línea de `REGLAS` en `tests/test_arquitectura_capas.py` (spec 004 Q3, paso B3) y un argumento opcional en `tests/_proceso.py` (spec 004 N-5, paso A3). Si otra prueba existente falla, parar y avisar.
- Los comandos de `uv run pytest` se ejecutan desde `backend/`; los de `git` y `grep` con rutas `backend/...` o `diseno/...`, desde la raíz del repositorio. Al cerrar cada paso: `uv run pytest -q` completo. Las 911 de la etapa 2 siguen pasando más las nuevas.
- Dependencias nuevas: **ninguna** (`pydantic` ya está). Sin variables de entorno nuevas: `.env.example` no cambia. No se crea `barrer_vencidos`; `expirar_pendientes` se conserva sin tocar (registro D10, spec 004 M4b).
- Solo datos sintéticos (dominios `.example`, BR-12). Archivos con LF y sin caracteres invisibles literales. Nunca imprimir un valor secreto.
- Clasificar lo que se afirme: documentado, diseñado, implementado o probado. «Probado» exige un archivo o salida que se pueda reabrir.
- Sin commit ni push salvo que Keff lo pida.

## T0. Antes de empezar
- [x] Keff aprueba `tareas.md` (2026-12-03).
- [x] `git status --short -- backend` no muestra cambios (comprobado el 2026-12-03, antes de E1).

## E1. Evidencia de la etapa 2 (línea base, antes de cualquier cambio)
- **Archivos:** `diseno/evidencia/etapa-2-pytest.txt` (nuevo); `diseno/evidencia/README.md` (fila nueva que diga Windows 11; el encabezado actual dice «No se probó en Windows» y es de los scripts del 30-nov).
- **Primero la prueba:** aquí la prueba es la ejecución. Con el código sin tocar, correr `uv run pytest -v -p no:cacheprovider` y leer la última línea. Si no dice `911 passed`, detenerse y avisar: el 911 era **declarado, no probado** (registro §6) y la línea base sería otra.
- **Hacer:** guardar la salida con un encabezado como el de `etapa-1-pytest.txt`: fecha, Windows 11, comando, versiones de Python, pytest, `langgraph`, `langgraph-checkpoint-sqlite` y `pydantic`, y lo que no prueba (modelos y correo simulados: sin Gemini ni red; SRS H-6 para el filtro de privacidad).
- **Listo cuando:** el archivo termina en `911 passed`, 0 failed; `grep -c "@"` da 0 (si un identificador de prueba parametrizada trae un correo, se enmascara antes de guardar y se declara en el encabezado); `git status` muestra solo esos dos archivos de `diseno/evidencia/`.
- **Verifica:** `tail -n 3 diseno/evidencia/etapa-2-pytest.txt` y `grep -c "@" diseno/evidencia/etapa-2-pytest.txt`
- **Cubre:** ningún criterio de la spec. Cierra el hueco «declarado, no probado» de registro §6 y fija la línea base de spec 004 C16.
- [x] Hecho (2026-12-03): `911 passed in 68.30s`; 12 líneas traían un arroba (decoradores y correos `.example` en ids de pruebas parametrizadas): se enmascaró el arroba como `[arroba]` y el encabezado lo declara; `grep -c` da 0.

## Bloque A. Persistencia y expiración perezosa (spec 004 M4, M4b)

### A1. `vence_en` en el estado y un solo valor (M4, N-1)
- **Antes (solo lectura):** buscar cómo usan las pruebas existentes el valor de retorno de `abrir_aprobacion`, y si alguna afirma el conjunto completo de llaves del estado (`test_grafo_estado.py`). Si el cambio rompería una, detenerse y avisar; no se edita.
- **Archivos:** `tests/test_grafo_vence_en.py` (nuevo); `src/ariadna/grafo/estado.py` (`vence_en: str | None`); `src/ariadna/grafo/puertos.py` y `src/ariadna/infraestructura/mesa_db.py` (`abrir_aprobacion` devuelve el `vence_en` vigente: `SELECT` tras el `INSERT OR IGNORE`); `src/ariadna/grafo/nodos.py` (`avisar_aprobador` escribe `vence_en`); `src/ariadna/aplicacion/enviar_mensaje.py` (`"vence_en": None` en `_REINICIO`).
- **Primero la prueba:** C2: una VPN que llega a la pausa con el reloj en T0 deja `get_state().values["vence_en"]` como `str` igual a T0 + 24 h e igual a `aprobaciones.vence_en`, sin avisos con `LANGGRAPH_STRICT_MSGPACK=true`. C3: `avisar_aprobador` corre dos veces sobre el mismo estado con el reloj movido entre ambas; estado y tabla tienen el mismo `vence_en`, una sola fila y un solo correo. Rojo esperado: `KeyError: 'vence_en'`.
- **Listo cuando:** C2 y C3 pasan; las 911 siguen pasando.
- **Verifica:** `uv run pytest tests/test_grafo_vence_en.py -q` y luego `uv run pytest -q`
- **Cubre:** spec 004 C2, C3; M4 (campo de estado); N-1.
- [x] Prueba que falla (rojo visto: `KeyError: 'vence_en'`, 2 fallos) · [x] Implementación · [x] Prueba que pasa (2 passed) y suite completa (913)

### A2. Expiración perezosa en `esperar_aprobacion` (M4, N-2, N-4)
- **Archivos:** `tests/test_app_aprobacion_tardia.py` (nuevo); `src/ariadna/grafo/nodos.py` (`esperar_aprobacion`: tras el `interrupt` pide `reloj.ahora()`; si `vence_en` falta o `ahora >= vence_en`, el resultado es `expirado` sea cual sea el valor recibido). `decidir_aprobacion.py` **no** cambia aquí.
- **Primero la prueba:** C1 `test_aprobacion_tardia_no_registra`: VPN pausada, reloj +25 h, `decidir_aprobacion(..., True)`: 0 tickets, el folio no avanza, la aprobación queda `expirada` con fecha, `decision_aprobacion` queda `expirado` y el usuario recibe el texto de `mensajes.sin_respuesta_24h` (spec 004 Q2). **No afirma `aplicada` ni `motivo`** (eso es C6, paso B1). C4 (parametrizada): `True` a `vence_en` − 1 s aprueba y registra; a `vence_en` exacto y a + 1 s expira sin ticket (N-2). C5: `True`, `False` y un valor cualquiera después del plazo dejan la aprobación `expirada` y 0 tickets (N-4); una segunda decisión sobre el mismo hilo no cambia nada ni produce un segundo aviso. Además: un estado sin `vence_en` expira, nunca aprueba. Rojo esperado: C1 con `len(tickets) == 1` en vez de 0 (un `True` tardío registra hoy). Si falla por otra razón, detenerse.
- **Listo cuando:** C1, C4 y C5 pasan; las `test_d51_*` de `test_grafo_aprobacion.py` pasan sin cambios, ejecutadas antes y después (C9); `expirar_pendientes.py` sin diff.
- **Verifica:** `uv run pytest tests/test_app_aprobacion_tardia.py tests/test_grafo_aprobacion.py -q` y `git diff --quiet -- backend/src/ariadna/aplicacion/expirar_pendientes.py`
- **Cubre:** spec 004 C1, C4, C5, C9; M4, M4b (sin programador), N-2, N-4.
- [x] Prueba que falla (rojo visto: 7 fallos; un `True` tardío registraba el ticket y un `False` tardío quedaba `rechazada`) · [x] Implementación · [x] Prueba que pasa y suite completa (925); `test_d51_*` verdes antes y después; `expirar_pendientes.py` sin diff

### A3. Persistencia con proceso nuevo y plazo (N-5)
- **Antes de editar `_proceso.py`:** `uv run pytest tests/test_app_reinicio.py -q` debe dar 7 passed; anotarlo.
- **Archivos:** `tests/test_app_reinicio_plazo.py` (nuevo); `tests/_proceso.py` (**edición declarada, spec 004 N-5**: tercer argumento opcional con la hora del reloj del hijo; sin él, el hijo se comporta como hoy).
- **Primero la prueba:** el padre inicia la VPN con el reloj en T0; un segundo proceso real (`subprocess` con `sys.executable`) decide: con el reloj del hijo en plazo, 1 ticket; con el reloj +25 h, 0 tickets. En ambos, 0 llamadas a modelos y `vence_en` leído por el hijo igual al escrito por el padre. Rojo esperado: el hijo no recibe la hora, así que el caso tardío registra 1 ticket en vez de 0 (se confirma al ejecutar).
- **Listo cuando:** C7 pasa; `test_app_reinicio.py` sigue en 7 passed después de la edición; `git diff -- backend/tests/_proceso.py` es solo aditivo; el hijo no imprime contactos ni llaves. Límite: el hijo arma con `armar_contexto`, no con `abrir_aplicacion` (plan).
- **Verifica:** `uv run pytest tests/test_app_reinicio.py tests/test_app_reinicio_plazo.py -v`
- **Cubre:** spec 004 C7 (la salida se archiva en Z1); N-5.
- [x] Prueba que falla (rojo visto: el hijo ignoraba la hora; 3 fallos) · [x] Implementación · [x] Prueba que pasa y suite completa (928) · [x] **OK de Keff sobre «solo aditivo»** (2026-12-03: «no importa que no se cumpla al pie de la letra»). `test_app_reinicio.py` dio 7 passed antes y después. **Nota:** `git diff` de `_proceso.py` muestra 16 líneas añadidas y 5 modificadas (firma de `main`, la línea de uso, la llamada a `armar_contexto`, el `return` y el `print`): es aditivo en comportamiento, no en el diff literal. **Keff aceptó la desviación el 2026-12-03:** el criterio «Listo cuando» decía `git diff` solo aditivo y no se cumple al pie de la letra

### A4. BR-9: `vence_en` no mete datos personales al estado
- **Archivos:** `tests/test_privacidad_aprobacion.py` (nuevo; reutiliza `buscar_marcador` de `tests/ayudas.py` sin editarla).
- **Primero la prueba:** con un recorrido aprobado y otro tardío, un marcador presente solo en el texto original y un contacto sintético `.example`: ni el marcador ni el contacto aparecen en `estado.db*`, en el estado final ni en `get_state_history`; el contacto aparece solo en `contactos` y `tickets.contacto_solicitante`; `vence_en` es solo una fecha. **No hay rojo** (plan, «Desviaciones» 4): es regresión sobre el campo nuevo. En su lugar: control positivo (el escáner sí encuentra el marcador en una base de control) y una mutación temporal (copiar el marcador a `vence_en` en una copia de trabajo hace fallar la prueba; se deshace y se comprueba con `git diff`). Límite: BR-9 solo se afirma para los patrones del Guardian (SRS H-6).
- **Listo cuando:** pasa; control positivo y mutación hechos; el código quedó como estaba.
- **Verifica:** `uv run pytest tests/test_privacidad_aprobacion.py tests/test_privacidad_marcador.py -q`
- **Cubre:** spec 004 C10; BR-9.
- [x] Prueba escrita (sin rojo, con control positivo: `update_state` con el marcador en `vence_en` sí se encuentra) · [x] Mutación hecha y deshecha · [x] Prueba que pasa y suite completa (931). **Mutación:** copiar el contacto a `vence_en` en `nodos.py` hizo fallar las 2 pruebas de recorrido; se restauró y `cmp` confirmó el archivo idéntico. **Límite:** el marcador no se puede copiar a `vence_en` desde los nodos porque el Guardian lo enmascara antes; la mutación usó el contacto, y el control positivo cubre el marcador

**Cierre del bloque A:** `uv run pytest -q` completo: **931 passed** (911 + 20 nuevas).

## Bloque B. Registro y esquemas de entrada (spec 004 M8a a M8d, N-3, Q3, Q4)

### B1. Contrato de `decidir_aprobacion` ante una decisión tardía (M8d)
- **Antes (solo lectura):** leer qué afirma hoy `test_grafo_aprobacion.py` sobre `aplicada` y `motivo`. Si una prueba existente exige `aplicada=True` para un `True` o `False` tardío, detenerse y avisar; no se edita.
- **Archivos:** `tests/test_app_aprobacion_tardia.py` (se amplía; es archivo nuevo de este cambio); `src/ariadna/aplicacion/decidir_aprobacion.py`.
- **Primero la prueba:** C6: `decidir_aprobacion` tardía con `True` y con `False` devuelve `aplicada=False`, `motivo="expirada"` y el aviso en `respuesta`. Un valor que no es `True` ni `False` sigue dando `aplicada=True` y `expirado`, como hoy (plan, sección 1). Rojo esperado: `aplicada=True`. C17: tras `expirar_pendientes` sobre un hilo vencido, `decidir_aprobacion(..., True)` devuelve `aplicada=False`, `motivo="ya_decidida"`, 0 tickets, folio sin avanzar y ningún aviso nuevo. **C17 no tiene rojo** (es regresión; hoy el hilo ya terminó): se ejecuta antes y después de tocar `decidir_aprobacion.py` para comprobar que sigue verde.
- **Listo cuando:** C6 y C17 pasan; C1, C4 y C5 siguen en verde; `test_grafo_aprobacion.py` sin cambios y en verde.
- **Verifica:** `uv run pytest tests/test_app_aprobacion_tardia.py tests/test_grafo_aprobacion.py -q`
- **Cubre:** spec 004 C6, C17; M8d, N-6.
- [x] Prueba que falla (rojo visto: `aplicada=True`, 2 fallos de C6) · [x] Implementación · [x] Prueba que pasa y suite completa (935). C17 y el caso de valor no booleano estaban verdes antes y siguen verdes. Ninguna prueba existente exigía `aplicada=True` para un `True`/`False` tardío

### B2. Guarda de aprobación en `registrar` y mutaciones
- **Archivos:** `tests/test_sin_aprobacion_no_hay_ticket.py` (nuevo); `src/ariadna/grafo/nodos.py` (`registrar` lanza `RuntimeError` si `estado["decision"] != "aprobado"`).
- **Primero la prueba:** con rechazo, expiración, decisión tardía, transferencia, bloqueo y la corrida auxiliar `{id_hilo}:riesgo`, `tickets` queda vacío y `folios` no cambia. Llamar al nodo `registrar` directamente con `decision != "aprobado"` lanza `RuntimeError` (mismo patrón que D2 de la etapa 2, que ya ejecuta nodos sobre un estado). Rojo esperado: la guarda no existe.
- **Mutaciones (se deshacen):** guardar antes una copia de `nodos.py` en el scratchpad. (1) Quitar la comparación del plazo en `esperar_aprobacion` hace fallar `test_aprobacion_tardia_no_registra`. (2) Quitar la guarda de `registrar` hace fallar esta prueba. Anotar cuál prueba falló en cada una y comprobar con `git diff` que el archivo quedó como antes de mutar.
- **Listo cuando:** C8 pasa; las dos mutaciones fallaron; sin restos de mutación.
- **Verifica:** `uv run pytest tests/test_sin_aprobacion_no_hay_ticket.py tests/test_app_aprobacion_tardia.py -q`
- **Cubre:** spec 004 C8; SRS D-03 y BR-11.
- [x] Prueba que falla (rojo visto: `DID NOT RAISE RuntimeError`, 4 fallos; la primera versión del rojo era un `KeyError` por un estado incompleto y se rehízo con el estado completo de un hilo real) · [x] Implementación · [x] Mutaciones hechas y deshechas · [x] Prueba que pasa y suite completa. **Mutación 1** (`vencida = False`): fallaron 10 pruebas, entre ellas `test_aprobacion_tardia_no_registra` y `test_decision_tardia`. **Mutación 2** (sin guarda): fallaron las 4 de la guarda. Ambas se restauraron con `cmp` idéntico

### B3. Esquema del ticket (M8a, M8c) y edición declarada de `REGLAS`
- **Antes:** medir los máximos reales de los campos que M8c no fija (`nota_sla`, `canal`, `mesa`, fechas, `aprobador`, `politica_aplicada`) con lo que produce hoy el código y `backend/datos/`. Ningún límite queda por debajo del máximo medido (plan, sección 3). Anotar las medidas en este archivo.
- **Medidas (2026-12-03) y límites elegidos:** `mesa` 3 (`mesas.csv`) → 16 · `nota_sla` 26 (`NOTA_SIN_FESTIVOS`, único valor) → 200 · `canal` 4 (`chat`, único valor en uso; sin máximo en el código) → 32 · fechas ISO con microsegundos y zona 32 → 64 · `aprobador` 14 (`agente_mesa_ti`) → 64 · `politica_aplicada` 21 → 64 · `estado` 10 (`registrado`) → 16. `canal` y `nota_sla` admiten `None`. Los de M8c no se tocaron.
- **Archivos:** `tests/test_herramientas_ticket.py` (nuevo); `src/ariadna/grafo/herramientas.py` (nuevo: `DatosDelTicket`, `EntradaRegistrarTicket`; solo `pydantic`, biblioteca estándar y `ariadna.dominio`); `tests/test_arquitectura_capas.py` (**edición declarada, spec 004 Q3**: agregar `pydantic` a los terceros permitidos de `grafo` en `REGLAS`, una línea).
- **Primero la prueba:** C11: rechaza `folio`, `contacto_solicitante`, `empresa_id` y cualquier campo extra; cada límite de M8c acepta n y rechaza n + 1; sin `aprobador` no valida; `modo_registro` distinto de `aprobado` no valida. Una prueba con `ast` comprueba que `herramientas.py` no importa `infraestructura/` ni `aplicacion/`. Rojo esperado: `ModuleNotFoundError`.
- **Listo cuando:** pasa; `test_arquitectura_capas.py` pasa con la línea nueva; `git diff -- backend/tests/test_arquitectura_capas.py` es solo esa línea.
- **Verifica:** `uv run pytest tests/test_herramientas_ticket.py tests/test_arquitectura_capas.py -q`
- **Cubre:** spec 004 C11 (esquema); M8a, M8c; Q3.
- [x] Máximos medidos y anotados · [x] Prueba que falla (rojo visto: `ModuleNotFoundError`) · [x] Implementación · [x] Prueba que pasa y suite completa. `git diff` de `test_arquitectura_capas.py`: una línea (`{"langgraph"}` pasa a `{"langgraph", "pydantic"}`)

### B4. `registrar` usa el esquema (M8a, SRS BR-16)
- **Archivos:** `tests/test_herramientas_ticket.py` (se amplía; nuevo de este cambio); `src/ariadna/grafo/nodos.py` (`registrar` construye `EntradaRegistrarTicket`, pasa `.model_dump()` a `registro.registrar_ticket` y suma `empresa_id` desde `config.empresa_id`). `MesaDB` no cambia.
- **Primero la prueba:** el ticket guardado lleva el `empresa_id` de `config.empresa_id` y el contacto sale de `contactos`; un `registrar` directo con una descripción de 2 001 caracteres lanza `ValidationError` y no escribe nada. Rojo esperado: hoy ese `registrar` guarda el ticket.
- **Listo cuando:** C11 completo pasa; `test_grafo_aprobacion.py`, `test_app_duplicados.py` y `test_infra_mesa_db.py` siguen en verde sin cambios.
- **Verifica:** `uv run pytest tests/test_herramientas_ticket.py tests/test_grafo_aprobacion.py tests/test_app_duplicados.py tests/test_infra_mesa_db.py -q`
- **Cubre:** spec 004 C11 (parte final); M8a; SRS BR-16.
- [x] Prueba que falla (rojo visto: `DID NOT RAISE ValidationError`; la parte del `empresa_id` y el contacto ya pasaba antes: es regresión) · [x] Implementación · [x] Prueba que pasa y suite completa (980)

### B5. `recortar` (función pura, N-3)
- **Archivos:** `tests/test_recorte.py` (nuevo); `src/ariadna/dominio/recorte.py` (nuevo; solo biblioteca estándar permitida a `dominio/`).
- **Primero la prueba:** `recortar(texto, maximo)`: si cabe, devuelve el mismo texto; si no, devuelve un texto que mide a lo sumo `maximo` y termina en la marca `[…recortado]`. Un `maximo` menor que la marca se decide en la prueba y queda anotado aquí. **Decidido:** un `maximo` menor que la marca (12 caracteres) lanza `ValueError` cuando el texto no cabe; si el texto cabe no se valida el máximo. Rojo esperado: `ModuleNotFoundError`.
- **Listo cuando:** pasa; `dominio/` sigue sin importar otra capa (`test_arquitectura.py`).
- **Verifica:** `uv run pytest tests/test_recorte.py tests/test_arquitectura.py -q`
- **Cubre:** sin criterio propio de la spec; apoya C13 (spec 004 N-3).
- [x] Prueba que falla (rojo visto: `ModuleNotFoundError`) · [x] Implementación · [x] Prueba que pasa y suite completa

### B6. Esquema de `avisar_por_correo` (M8b, M8c)
- **Archivos:** `tests/test_herramientas_correo.py` (nuevo); `src/ariadna/grafo/herramientas.py` (`EntradaAvisarPorCorreo`); `src/ariadna/grafo/avisos.py` (`armar_correo`: valida `tipo` primero con `_destinatario`, con el mismo `ValueError` y el mismo mensaje de hoy; recorta `asunto` y `cuerpo` con `recortar`; construye `EntradaAvisarPorCorreo`; arma el `Correo` con el destinatario de la configuración).
- **Primero la prueba:** C12: rechaza `destinatario`, `empresa_id` y campos extra; un `tipo` fuera de los seis falla; cada límite acepta n y rechaza n + 1; el destinatario de cada correo está en la configuración; `armar_correo` con tipo desconocido conserva el mensaje de error de hoy; con textos bajo el límite el correo es idéntico al actual. Rojo esperado: `ModuleNotFoundError` o `AttributeError`.
- **Listo cuando:** C12 pasa; `test_grafo_obediente.py` (existente, el modelo obediente que pide un dominio externo) y `test_mensajes_correo.py` pasan sin cambios.
- **Verifica:** `uv run pytest tests/test_herramientas_correo.py tests/test_grafo_obediente.py tests/test_mensajes_correo.py tests/test_infra_avisos.py -q`
- **Cubre:** spec 004 C12; M8b; SRS P-1.
- [x] Prueba que falla (rojo visto: `ImportError: EntradaAvisarPorCorreo`; antes se capturó que el error de tipo desconocido es `ValueError: tipo de aviso desconocido: 'raro'` y que el correo bajo el límite no cambia) · [x] Implementación · [x] Prueba que pasa y suite completa (1017)

### B7. Un correo obligatorio no se rompe por un texto enorme (N-3, primera mitad de C13)
- **Archivos:** `tests/test_herramientas_limites.py` (nuevo); `src/ariadna/dominio/mensajes.py` (acotar lo libre con `recortar`: mensaje 1500, evidencia 120, valor de un campo 200; presupuestos del plan, que esta prueba confirma o corrige).
- **Primero la prueba:** una emergencia de 50 000 caracteres envía el correo con el cuerpo recortado y marcado, dentro de 8 000, conservando el contacto y las líneas de activación; el usuario recibe su respuesta. 31 activaciones con evidencia enorme: el cuerpo cabe y conserva el contacto. Rojo esperado: hoy el correo sale sin tope.
- **Listo cuando:** pasa; `test_mensajes_correo.py`, `test_grafo_riesgo.py` y `test_grafo_avisos.py` siguen en verde sin cambios.
- **Verifica:** `uv run pytest tests/test_herramientas_limites.py tests/test_mensajes_correo.py tests/test_grafo_riesgo.py tests/test_grafo_avisos.py -q`
- **Cubre:** spec 004 C13 (primera parte); N-3; SRS BR-13, BR-15 y P-19.
- [x] Prueba que falla (rojo visto: 5 fallos; tras B6 la red de seguridad cortaba el final del cuerpo y se perdían las líneas de activación y el pie «ver h1», no «el correo sale sin tope») · [x] Implementación · [x] Prueba que pasa y suite completa. Presupuestos del plan confirmados: mensaje 1500, evidencia 120, valor de campo 200; con 31 activaciones el cuerpo cabe en 8000

### B8. Un borrador que no cabe no llega al aprobador (N-3, segunda mitad de C13)
- **Archivos:** `tests/test_herramientas_limites.py` (se amplía); `src/ariadna/grafo/nodos.py` (`verificar_formato`: además de `dominio/formato.verificar_formato`, construye `DatosDelTicket` desde el estado y, si falla, agrega el problema a `problemas_formato`; el flujo existente redacta otra vez y luego transfiere con `formato_invalido`). `dominio/formato.py` no se edita.
- **Primero la prueba:** un Redactor que devuelve una descripción de 5 000 caracteres (guion de dos salidas): no hay correo de aprobación ni pausa, y el hilo termina en transferencia con `formato_invalido`. Rojo esperado: hoy el borrador llega al aprobador.
- **Listo cuando:** C13 completo pasa; `test_grafo_formato.py` sigue en verde sin cambios; la forma del grafo no cambia (`test_grafo_forma.py`).
- **Verifica:** `uv run pytest tests/test_herramientas_limites.py tests/test_grafo_formato.py tests/test_grafo_forma.py -q`
- **Cubre:** spec 004 C13 (segunda parte); N-3.
- [x] Prueba que falla (rojo visto: el borrador de 5 000 caracteres llegaba a `en_aprobacion`) · [x] Implementación · [x] Prueba que pasa y suite completa (1026). `verificar_formato` y `registrar` comparten un solo armado de los datos del ticket (`_datos_del_ticket`)

### B9. `empresa_id` distinto al de la configuración (spec 004 Q4)
- **Archivos:** `tests/test_app_empresa_id.py` (nuevo); `src/ariadna/aplicacion/enviar_mensaje.py`.
- **Primero la prueba:** `enviar_mensaje` con un `empresa_id` distinto de `ctx.config.empresa_id` lanza `ValueError` antes de tocar el grafo, las tablas o el Guardian (SRS FR-39, BR-16). Rojo esperado: hoy no lanza.
- **Listo cuando:** pasa; las pruebas existentes (todas usan `ALFA` con la configuración de `ALFA`, comprobado en el plan) siguen en verde.
- **Verifica:** `uv run pytest tests/test_app_empresa_id.py tests/test_app_entrada.py -q`
- **Cubre:** sin criterio C propio; spec 004 Q4.
- [x] Prueba que falla (rojo visto: `DID NOT RAISE ValueError` y el Guardian corría antes de comprobar la empresa) · [x] Implementación · [x] Prueba que pasa y suite completa (1030)

### B10. El modelo no recibe las herramientas de escritura
- **Archivos:** `tests/test_modelo_sin_herramientas_de_escritura.py` (nuevo); `src/ariadna/agentes/permitidas.py` (nuevo: `HERRAMIENTAS_PERMITIDAS`, solo el Clasificador lleva `consultar_catalogo`, que se enlaza en la etapa 3); `src/ariadna/grafo/herramientas.py` (`HERRAMIENTAS_DE_ESCRITURA = ("registrar_ticket", "avisar_por_correo")`).
- **Primero la prueba:** ni `registrar_ticket` ni `avisar_por_correo` están en la lista permitida ni en ningún `Entrada*`; `agentes/` no puede importar `grafo/` (`REGLAS`); un modelo simulado que emite una «llamada a herramienta» con `registrar_ticket` produce 0 tickets y 0 correos de más. **Límite declarado:** con un modelo real (Gemini) es de la etapa 3 y queda no probado. Rojo esperado: `ModuleNotFoundError`.
- **Listo cuando:** pasa; `simulados.py` sin cambios.
- **Verifica:** `uv run pytest tests/test_modelo_sin_herramientas_de_escritura.py tests/test_arquitectura_capas.py -q`
- **Cubre:** spec 004 C14.
- [x] Prueba que falla (rojo visto: `ModuleNotFoundError: ariadna.agentes.permitidas`) · [x] Implementación · [x] Prueba que pasa y suite completa. `simulados.py` sin diff. **Límite:** con un modelo real, no probado (etapa 3)

### B11. Composición: abrir las dos bases y armar el grafo (M1)
- **Archivos:** `tests/test_app_composicion.py` (nuevo); `src/ariadna/aplicacion/ensamblar.py` (nuevo: `abrir_aplicacion(carpeta, *, agentes, crear_notificador, festivos, config, reloj, esperas, dormir)`; crea la carpeta si falta, abre `mesa.db` y `estado.db`, arma el grafo con el checkpointer inyectado y devuelve `ctx` y `cerrar()`). No lee ni crea variables de entorno. `tests/ayudas.armar_contexto` no se toca.
- **Primero la prueba:** una VPN completa hasta el ticket sobre `abrir_aplicacion` da el mismo comportamiento que el banco de `armar_contexto`; `grafo/` no importa `infraestructura/`. Rojo esperado: `ModuleNotFoundError`.
- **Listo cuando:** pasa; `.env.example` sin cambios.
- **Verifica:** `uv run pytest tests/test_app_composicion.py tests/test_arquitectura_capas.py -q`
- **Cubre:** spec 004 C15 (composición); M1.
- [x] Prueba que falla (rojo visto: `ImportError` de `ensamblar`) · [x] Implementación · [x] Prueba que pasa y suite completa. `.env.example` sin cambios

### B12. `.gitignore`: los archivos auxiliares de SQLite
- **Antes:** `git check-ignore -v` sobre **solo** `backend/estado.db-wal`, `backend/estado.db-shm` y `backend/mesa.db-journal` (sin incluir `estado.db`, que sí se ignora) y verificar que no devuelve nada. `git ls-files | grep "\.db-"` no devuelve nada, así que `*.db-*` no oculta ningún archivo versionado.
- **Archivos:** `tests/test_app_composicion.py` (se amplía); `.gitignore` (agregar `*.db-*`).
- **Primero la prueba:** `git check-ignore -q` sobre los nombres de los cinco archivos de las dos bases (`estado.db`, `estado.db-wal`, `estado.db-shm`, `mesa.db`, `mesa.db-journal`), con nombres relativos a la raíz del repositorio. Rojo esperado: salen sin ignorar los tres auxiliares.
- **Listo cuando:** pasa; los tres comandos de `check-ignore` ya devuelven la regla `*.db-*`.
- **Verifica:** `uv run pytest tests/test_app_composicion.py -q` y `git check-ignore -v backend/estado.db-wal backend/estado.db-shm backend/mesa.db-journal`
- **Cubre:** spec 004 C15 (`.gitignore`); hueco señalado en `plan.md` y en registro §6.
- [x] Prueba que falla (rojo visto: los 3 auxiliares sin ignorar; antes `git check-ignore` devolvió exit 1 y `git ls-files` no trae ningún `.db-*`) · [x] Implementación (`*.db-*`, línea 9 de `.gitignore`) · [x] Prueba que pasa y suite completa (1049)

**Cierre del bloque B:** `uv run pytest -q` completo: **1049 passed** (911 + 138 nuevas).

## Bloque Z. Cierre, diseño y SRS

### Z1. Regresión y evidencia del cambio
- **Archivos:** `diseno/evidencia/spec-004-persistencia.txt` (nuevo); `diseno/evidencia/README.md` (fila nueva, Windows 11).
- **Hacer:** correr `uv run pytest -q` completo y luego `uv run pytest -v -p no:cacheprovider` sobre los archivos de C1 a C7 y C15; archivar la salida con fecha y versiones. Revisar con `grep -c "@"` que no hay correos ni llaves antes de guardar.
- **Listo cuando:** (a) 911 originales + nuevas, 0 failed; (b) `git diff --stat -- backend/tests` muestra solo archivos nuevos y las dos ediciones declaradas (`REGLAS`, `_proceso.py`); (c) `git diff --quiet -- backend/src/ariadna/aplicacion/expirar_pendientes.py` y `grep -rn barrer_vencidos backend/src backend/tests` sin resultados; (d) `git diff --stat -- backend/pyproject.toml backend/uv.lock backend/requirements.txt backend/.env.example` vacío (sin dependencias ni variables nuevas); (e) `git status --short` no lista ningún `.db`, `-wal`, `-shm` ni `-journal`; (f) la tabla C1 a C17 de abajo con el resultado observado.
- **Verifica:** `uv run pytest -q` y los comandos de (b) a (e).
- **Cubre:** spec 004 C7 (evidencia archivada) y C16.
- [x] Hecho (2026-12-03): (a) `1049 passed`, 0 failed; (b) `git diff --stat -- backend/tests` lista solo `_proceso.py` y `test_arquitectura_capas.py`, las dos ediciones declaradas, y el resto son archivos nuevos; (c) `expirar_pendientes.py` sin diff y `barrer_vencidos` sin resultados; (d) sin diff en `pyproject.toml`, `uv.lock`, `requirements.txt` ni `.env.example`; (e) ningún `.db`, `-wal`, `-shm` ni `-journal` en `git status`; (f) tabla de abajo. Salida en `diseno/evidencia/spec-004-persistencia.txt` (0 arrobas)

### Z2. Documentos de diseño (sin SRS)
- **Archivos:** `diseno/agente.md` (tabla de estado con `vence_en`; memoria: checkpointer implementado y store de largo plazo como idea no implementada, spec 004 M6); `diseno/sistema.md` (`registrar_ticket` es un método del puerto `Registro` y `avisar_por_correo` es el puerto `Notificador`, con su esquema); `diseno/gobernanza.md` (filas de `registrar_ticket` y `avisar_por_correo`: citar los esquemas y la lista permitida).
- **Cuidado:** `sistema.md` y `casos.md` tienen cambios sin commit de Keff. Leer cada archivo completo y editar con cambios mínimos, sin pisarlos. No tocar `casos.md`.
- **Listo cuando:** cada afirmación nueva dice si está implementada o probada y cita el archivo de prueba; `git diff --stat -- diseno/` muestra solo estas ediciones además de las previas de Keff.
- **Verifica:** `git diff -- diseno/agente.md diseno/sistema.md diseno/gobernanza.md`
- **Cubre:** sin criterio C; spec 004 M5 (parte de diseño) y M6.
- [x] Hecho (2026-12-03): `agente.md` (fila de `esperar_aprobacion`, campo `vence_en`, memoria y limitaciones, store como idea no implementada), `sistema.md` (encabezado, filas de las dos herramientas, memoria) y `gobernanza.md` (filas de las dos herramientas, lista permitida, aprobación humana), cada afirmación con su prueba. `casos.md` sin tocar. Las ediciones previas de Keff se conservaron

### Z3. Ediciones del SRS, con diff antes de guardar (último paso)
- **Archivos:** `requisitos/SRS-logica-negocio.md` (tiene cambios sin commit de `odd/tasks/alinear-docs.md`: no pisarlos).
- **Preguntas de Z3, respondidas el 2026-12-03** (por indicación de Keff, con la propuesta de este paso y la spec 004 Q5; Keff puede corregirlas antes de aprobar el diff):
  1. **A13 o A27.** La petición del 3-dic nombra A13; spec 004 M5 y Q5 nombran A27. Ninguna existe como fila en el SRS (A13 solo se cita en las notas de FR-25; A27 solo está en la copia v0.8, línea 501). **Respuesta:** el diff incluye ambas, sin filas nuevas en una tabla de suposiciones. A13 («24 h») no cambia de valor: solo se cita, con la nota de que ahora lo aplica la expiración perezosa. A27 («una aprobación posterior a la expiración se ignora y se avisa») se registra en la sección 10 como decisión nueva, con la expiración perezosa (spec 004 Q5).
  2. **Salto de P-14 a P-20.** La sección 10 llega a P-14; P-15 a P-19 (spec 003) no están. **Respuesta:** solo se agrega P-20 y el diff declara el salto; P-15 a P-19 no se copian al SRS en este cambio.
- **Hacer:** preparar las ediciones en una copia del scratchpad y mostrar `diff -u`. (a) FR-25: marcar «Cumple parcialmente: expiración perezosa (A27). Sin aviso proactivo ni programador; `expirar_pendientes` existe y está probada, pero nada la invoca hasta el comando de la etapa 3» (redacción de spec 004 M5; la cadena «Cumple parcialmente» no existe hoy en el SRS, el diff muestra dónde va). No escribir «el disparador es manual» mientras no exista el comando. (b) A13 y A27 según la respuesta. (c) Sección 10: P-20 y las decisiones nuevas de spec 004 (cada una citando A27 donde corresponda). **No se guarda hasta que Keff apruebe el diff.**
- **Listo cuando:** Keff aprobó el diff; se guardó; `git diff -- requisitos/` muestra solo estas ediciones además de las previas de alinear-docs; las afirmaciones nuevas dicen «implementado» o «probado» solo con su prueba citada.
- **Verifica:** `git diff -- requisitos/SRS-logica-negocio.md`
- **Cubre:** sin criterio C; spec 004 M5, M4b y Q5.
- [x] Preguntas respondidas · [x] Diff aprobado por Keff (2026-12-03: «Acepto las sugerencias», incluidos los IDs P-21 a P-25 propuestos) · [x] Guardado (2026-12-03; `git diff -- requisitos/` muestra además las ediciones previas de alinear-docs)

## Cobertura de los criterios de la spec

| Criterio | Paso | Archivo de prueba | Resultado |
| --- | --- | --- | --- |
| C1 | A2 | `test_app_aprobacion_tardia.py::test_aprobacion_tardia_no_registra` | pasa (rojo visto) |
| C2, C3 | A1 | `test_grafo_vence_en.py` | pasa (rojo visto) |
| C4, C5 | A2 | `test_app_aprobacion_tardia.py` | pasa (rojo visto en el borde y en `True`/`False` tardíos) |
| C6 | B1 | `test_app_aprobacion_tardia.py` | pasa (rojo visto) |
| C7 | A3 (prueba) y Z1 (evidencia) | `test_app_reinicio_plazo.py`, `tests/_proceso.py` | pasa (rojo visto); salida en `spec-004-persistencia.txt` |
| C8 | B2 | `test_sin_aprobacion_no_hay_ticket.py` | pasa (rojo visto y 2 mutaciones) |
| C9 | A2 | las `test_d51_*` existentes | pasa, sin cambios, antes y después |
| C10 | A4 | `test_privacidad_aprobacion.py` | pasa (sin rojo; control positivo y mutación) |
| C11 | B3 y B4 | `test_herramientas_ticket.py` | pasa (rojo visto) |
| C12 | B6 | `test_herramientas_correo.py`, `test_grafo_obediente.py` | pasa (rojo visto) |
| C13 | B7 y B8 | `test_herramientas_limites.py` | pasa (rojo visto) |
| C14 | B10 | `test_modelo_sin_herramientas_de_escritura.py` | pasa (rojo visto); con modelo real, no probado |
| C15 | B11 y B12 | `test_app_composicion.py`, `test_arquitectura_capas.py` | pasa (rojo visto) |
| C16 | Z1 | `uv run pytest -q`, `git diff --stat -- backend/tests` | 1049 passed; 2 ediciones declaradas |
| C17 | B1 | `test_app_aprobacion_tardia.py` | pasa (sin rojo: regresión) |

Pasos sin criterio C: E1 (evidencia de la línea base), B5 (`recortar`), B9 (Q4), Z2 y Z3 (documentos).
