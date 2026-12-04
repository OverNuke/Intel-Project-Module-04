# Spec: persistencia de la aprobación y registro (expiración perezosa y esquemas de entrada)
**Estado:** aprobada por Keff el 2026-12-02, con los valores por defecto de Q2 a Q5 (Q1 y Q6 ya estaban resueltas). Compuerta 1 de `sdd/README.md` cumplida. `plan.md` aprobado el 2026-12-02 (compuerta 2). `tareas.md` aprobado el 2026-12-03 (compuerta 3). Siguiente: implementación y evidencia (compuerta 4).

## Problema
La etapa 2 (spec 003) dejó el grafo con pausas, SQLite y registro sin duplicados. Al revisar el código para esta spec aparecen cuatro huecos:

1. **Una aprobación tardía registra un ticket.** `esperar_aprobacion` y `decidir_aprobacion` no comparan ningún plazo: un `True` que llega después de las 24 h pasa. El plazo (`vence_en`) solo vive en `mesa.db` y solo lo usa `expirar_pendientes`, un barrido que nadie programa. El SRS (A27) pide que una aprobación posterior a la expiración se ignore y se avise al usuario.
2. **El estado no sabe cuándo vence la aprobación.** `vence_en` no está en el estado del grafo.
3. **Las herramientas de escritura no tienen un esquema de entrada.** `registrar_ticket` valida solo que las columnas existan (`ValueError`) y `Correo` es una dataclass sin límites. Nada impide un campo extra ni un texto de cualquier tamaño.
4. **No hay quien ensamble la persistencia fuera de las pruebas.** Solo `tests/ayudas.armar_contexto` abre `estado.db` y `mesa.db` y arma el grafo con el checkpointer.

Todo con modelos y correo simulados y datos sintéticos (BR-12). Sin red ni llaves.

## Estado actual comprobado
Categorías del proyecto: **documentado**, **diseñado**, **implementado**, **probado**. "Probado" exige una salida o un archivo que se pueda volver a abrir. Comprobado el 2026-12-02 en Windows, Python 3.13, `langgraph 1.2.24`, `langgraph-checkpoint-sqlite 3.1.3`.

| Asunto | Cómo está hoy | Categoría y evidencia |
| --- | --- | --- |
| Checkpointer SQLite persistente | `infraestructura/checkpointer.py`: `abrir_checkpointer` (`SqliteSaver`, `estado.db`) y `cerrar_checkpointer` | **Implementado; pruebas en archivo, salida sin archivar.** Declarado: `uv run pytest -q` en `backend/`: 911 passed (55,9 s); `tests/test_app_reinicio.py`: 7 passed, con `subprocess` real. La evidencia es solo salida de terminal: `diseno/evidencia/etapa-2-pytest.txt` no existe; lo crea `tareas.md` E1. La comprobación del 30-nov (`diseno/evidencia/pausa.py`) se corrió solo en Linux y con un grafo mínimo |
| Inyección del checkpointer | `construir_grafo(..., checkpointer=...)` lo recibe como parámetro; `grafo/` no importa `infraestructura/` (vigilado por `tests/test_arquitectura_capas.py`) | **Implementado; pruebas en archivo, salida sin archivar.** Falta una función de `aplicacion/` que abra las dos bases y arme el grafo: hoy solo lo hace `tests/ayudas.armar_contexto` |
| Archivos `.db` fuera de git | `.gitignore` ya trae `*.db` y `*.sqlite*` | **Implementado** |
| `vence_en` | Solo en `mesa.db`, tabla `aprobaciones` (`abrir_aprobacion` hace `INSERT OR IGNORE`). La vigencia de 24 h está fija en `grafo/nodos.py:62`. **No está en el estado** (`grafo/estado.py`) | **Implementado** (tabla); ausente del estado |
| Reloj por puerto | Puerto `Reloj` (`grafo/puertos.py`), `RelojFijo` y `RelojSistema` (`infraestructura/reloj.py`); los nodos llaman `reloj.ahora()` | **Implementado.** No hay puerto nuevo que crear |
| Expiración | Solo `expirar_pendientes(ctx, ahora)`: barrido que reanuda con `decision=None`. Nada lo programa. `esperar_aprobacion` (`nodos.py:318-333`) y `decidir_aprobacion` (`aplicacion/decidir_aprobacion.py:31-44`) no leen ningún plazo | **Implementado el barrido.** El hueco de la aprobación tardía lo deduje **leyendo el código; no lo he ejecutado**. Lo demuestra la primera prueba roja (C1) |
| `registrar_ticket` | Método del puerto `Registro`; lo implementa `MesaDB.registrar_ticket` (`BEGIN IMMEDIATE`, folio dentro de la transacción, `UNIQUE (empresa_id, id_mensaje)`). Lo llama el nodo `registrar`, al que solo se llega desde `esperar_aprobacion` con la decisión `aprobado`. Valida solo la lista de columnas (`COLUMNAS_TICKET`); no hay tipos ni largos | **Implementado; pruebas en archivo, salida sin archivar** (`test_infra_mesa_db.py`, `test_app_duplicados.py`, `test_app_reinicio.py`) |
| `avisar_por_correo` | No existe con ese nombre. En el código: puerto `Notificador`, `armar_correo` y `enviar_aviso_unico` (`grafo/avisos.py`). El destinatario sale de `Configuracion` (`_destinatario`). `Correo` no valida largos | **Implementado sin esquema** |
| El modelo no recibe herramientas de escritura | Los agentes solo reciben su `Entrada*` (pydantic). No hay herramientas enlazadas a ningún modelo. La lista permitida ("el modelo solo recibe `consultar_catalogo`") está en `diseno/gobernanza.md` | **Diseñado.** Cierto hoy por estructura; con un modelo real, **no probado** (etapa 3) |

**Diferencia de `registrar_ticket` con `diseno/sistema.md`.** Los cambios sin commit del 2026-12-02 ya dicen "función local, la llama el código tras la aprobación": coincide con el código. Falta documentar dos cosas: (a) es un método del puerto `Registro` (P-20 de la spec 003), no una función suelta; (b) `avisar_por_correo` en el código es el puerto `Notificador`, sin esquema de entrada. `diseno/gobernanza.md` coincide con el código (`interrupt`, `is True`, llave única).

**Referencias del SRS.** A27 existe solo en la copia v0.8 de `banco-contexto/artefactos/ariadna-srs-v0.8-requisitos.md` (línea 501, `[PROPUESTA]`). P-20 existe solo en la spec 003. Ninguno está en `requisitos/SRS-logica-negocio.md`: "marcarlos" ahí significa agregarlos (Q5). FR-27 trata de los reintentos del modelo; para el registro sin duplicados la relevante es FR-26. Esta spec cita FR-26.

No hay contradicción entre la spec 003, el SRS y el diseño que impida escribir esta spec. Lo único que choca en el texto es que el mensaje de SRS 2.3 para "sin respuesta en 24 h" dice "sigue en revisión" (Q2).

## Requisitos afectados (BR/FR/NFR)
BR-9, BR-11, BR-13, BR-15, BR-16 · FR-22, FR-23, FR-25 (queda **parcial**), FR-26, FR-39, FR-40 · NFR-5, NFR-11 · A27 (SRS v0.8) · Rúbrica U4: secciones 2, 3 y 5 (ver "Relación con la rúbrica U4").
Decisiones que se respetan: D-02, D-03, D-51, D-52, D-53, P-1, P-3, P-8, P-19, P-20 (spec 003) y los DP-7 a DP-9 de la spec 003 (el estado solo lleva tipos primitivos).
**Toca** el contrato del estado (campo nuevo), la aprobación (plazo) y el registro y los envíos externos (esquemas de entrada): por eso es SDD.

## Decisiones (aprobadas por Keff el 2026-12-02)
Los identificadores M4, M8 y D1 son los de la petición; N-1 a N-5 y M6 son nuevos.

| ID | Decisión | Motivo |
| --- | --- | --- |
| M4 | `vence_en` pasa al estado como texto ISO con zona. Lo escribe `avisar_aprobador` y se agrega a `_REINICIO` de `enviar_mensaje`. **Expiración perezosa:** cuando llega una decisión, `esperar_aprobacion` compara `reloj.ahora()` con `vence_en`; si `ahora >= vence_en`, la decisión se ignora, el resultado es `expirado` y sigue el camino existente `responder_sin_registro` (aprobación `expirada`, sin ticket ni folio, aviso al usuario). `decision is True` sigue siendo la **única** aprobación; desde ahora es necesaria, no suficiente | A27 y D-51. El estado solo lleva primitivos (DP-7) |
| M4b | FR-25 queda **parcial**: no hay aviso proactivo a las 24 h y no se agrega ningún programador. `expirar_pendientes` se conserva tal cual, sin programador | `diseno/agente.md` y `sistema.md` ya declaran la limitación |
| N-1 | **Un solo `vence_en`.** Hoy `avisar_aprobador` pide `reloj.ahora()` cada vez que corre, pero `abrir_aprobacion` ignora el segundo insert: una repetición del nodo dejaría en el estado un valor distinto al de la tabla. Invariante: estado y tabla guardan el mismo `vence_en` aunque el nodo corra dos veces con el reloj movido. El plan decide el cómo (por ejemplo leer la fila ya abierta; el puerto `Registro` hoy no tiene `leer_aprobacion`) | Evitar dos fuentes de verdad |
| N-2 | **Borde del plazo:** expira cuando `vence_en <= ahora`, el mismo borde que ya usa `expirar_pendientes` | Una sola regla |
| D1 | `registrar_ticket` sigue siendo una función local que llama el código tras la aprobación, a través del puerto `Registro`. No cambia de lugar. Se corrige la documentación (ver arriba) | Es lo que ya hace el código |
| M8a | **Esquema de `registrar_ticket`** (pydantic, `extra="forbid"`, límites de largo). Campos: los de `COLUMNAS_TICKET` salvo `empresa_id`, `folio` y `contacto_solicitante`. `empresa_id` lo inyecta el código desde `config.empresa_id` (BR-16) y no es un campo; el folio lo toma la transacción (P-3) y el contacto se lee de su tabla (FR-19). `aprobador` es obligatorio y no vacío (un rol, D-52), `aprobado_en` es obligatorio y `modo_registro` es fijo `aprobado`: sin aprobación el esquema ni valida (D-03) | M8, BR-16, D-03 |
| M8b | **Esquema de `avisar_por_correo`** (pydantic, `extra="forbid"`, límites). Campos: `tipo` (los seis valores existentes: `emergencia`, `perdida`, `laboral`, `legal`, `transferencia`, `aprobacion`), `id_hilo`, `asunto`, `cuerpo`. **Sin** `destinatario` ni `empresa_id`: el destinatario sale solo de `Configuracion` (P-1) y la empresa la inyecta el código | M8, P-1 |
| M8c | **Límites** `[PROPUESTA]`; el plan los fija midiendo los datos. `resumen` ≤ 100 (FR-18, ya vigente); `descripcion` ≤ 2000; `categoria` y `subcategoria` ≤ 64 (máximo real en `catalogo_servicios.csv`: 43); `tipo`, `impacto`, `urgencia` y `prioridad` ≤ 16 (máximos reales: 9, 5, 5 y 7); `id_hilo` e `id_mensaje` ≤ 128; `asunto` ≤ 200; `cuerpo` ≤ 8000 | Acotar sin rechazar datos reales |
| N-3 | **Los límites no pueden romper una ruta obligatoria.** `transferir` pone texto del usuario, sin tope, en el correo de emergencia y solo atrapa `ErrorDeEnvio`: un `ValidationError` ahí dejaría sin correo y sin respuesta (BR-13, BR-15, P-19). Por eso el código **recorta** el texto con una marca visible antes de validar. Y un borrador que no cabe en el esquema del ticket **no llega al aprobador**: se detecta antes de `avisar_aprobador`, por la vía existente de `formato_invalido`. Así nadie aprueba algo que no se puede registrar y el hilo no queda a medias después de la aprobación | BR-13, BR-15, P-19 |
| M8d | **Contrato de `decidir_aprobacion` ante una decisión tardía:** `aplicada=False`, `motivo="expirada"` y el aviso al usuario en `respuesta`. Hoy `aplicada=True` significa "reanudó el hilo". El plan revisa qué aserta hoy `test_grafo_aprobacion.py` antes de tocar nada. La entrega del aviso al canal del usuario es de la etapa 3, igual que hoy el rechazo | La mesa debe saber que su aprobación se ignoró |
| M1 | **Composición:** una función de `aplicacion/` abre `estado.db` y `mesa.db` en una carpeta recibida por parámetro y arma el grafo con el checkpointer inyectado (el grafo no importa `infraestructura/`, P-20). Esta spec **no** crea ninguna variable de entorno; si el plan la necesita, actualiza `.env.example` | Hoy solo las pruebas lo ensamblan |
| M5 | **SRS, en la implementación y con el diff antes de guardar:** FR-25 → «Cumple parcialmente: expiración perezosa (A27). Sin aviso proactivo ni programador; `expirar_pendientes` existe y está probada, pero nada la invoca hasta el comando de la etapa 3»; A27 con expiración perezosa; P-20 y las decisiones nuevas en la sección 10. También `diseno/agente.md` (tabla de estado: `vence_en`) y el encabezado de `diseno/sistema.md` | Dónde registrar cada cosa: Q5 |
| N-4 | **Toda decisión posterior al plazo se ignora** (`True`, `False` o cualquier valor): la aprobación queda `expirada` y el usuario recibe el aviso de la expiración. **Decidido por Keff el 2026-12-02 (era Q1).** Costo declarado: un rechazo humano que llega tarde no se guarda como rechazo, así que BR-11 ("el rechazo queda guardado con fecha") vale solo para rechazos dentro del plazo | Una sola regla, fácil de probar y de explicar |
| M6 | **Memoria.** Corto plazo: el checkpointer SQLite (`estado.db`), ya implementado. Largo plazo: un **store** de LangGraph, **no se implementa por tiempo**. Intención de Keff: guardar en él situaciones como una aprobación expirada o un aviso que no se pudo entregar, para que el sistema vuelva a enviar el mensaje. Esa idea no tiene diseño detallado ni prueba: es **diseñada como idea, no implementada**. Se declara como limitación en `diseno/agente.md` y `diseno/sistema.md` al implementar (M5) | La rúbrica (sección 2) pide documentar el tipo de memoria, corto con checkpointer y largo con store |
| N-5 | **C7 se prueba editando `tests/_proceso.py`:** un tercer argumento opcional con la hora del reloj del proceso hijo. Sin ese argumento, el hijo se comporta como hoy. **Autorizado por Keff el 2026-12-02**; es la segunda edición declarada a una prueba existente (la primera es la de Q3). Corrige la contradicción entre C7 y C16 de la versión anterior | Un solo helper de proceso y sin código repetido |
| N-6 | **El barrido es `expirar_pendientes`; no se crea `barrer_vencidos`, ni comando, ni puerto de aviso al usuario.** Registro de decisiones v1.3 D10 (reemplazada en v1.2) y M4b. El listado sale de `mesa.db` (`aprobaciones_pendientes`), no del checkpointer, así que no hace falta comprobar que LangGraph liste hilos pausados. El aviso es el valor de retorno (`AvisoDeExpiracion.respuesta`, texto de `mensajes.sin_respuesta_24h()`); `Notificador` es el correo a la mesa (P-1). El comando de consola que invoca el barrido y la entrega al canal son de la etapa 3. **Decidido por Keff el 2026-12-03** | No duplicar una función probada ni inventar un puerto sin canal |

## Comportamiento esperado
**Entra:**
- `grafo/estado.py`: campo `vence_en: str | None`. `grafo/nodos.py`: `avisar_aprobador` lo escribe; `esperar_aprobacion` lo compara con el reloj al recibir la decisión; `registrar` se niega si `decision != "aprobado"` y arma sus datos con el esquema de M8a.
- Esquemas de M8a y M8b y el recorte de N-3 (ubicación: Q3).
- `aplicacion/`: función de composición (M1); `decidir_aprobacion` con el contrato de M8d; `enviar_mensaje` agrega `vence_en` a `_REINICIO`.
- `tests/_proceso.py` recibe el reloj para poder probar la persistencia con una hora posterior.
- Evidencia del reinicio archivada en `diseno/evidencia/`.

**No cambia:** el barrido `expirar_pendientes`; `decision is True` como única aprobación; la llave única y el folio dentro de la transacción (P-3); el destinatario fijado por configuración (P-1); `dominio/` de las etapas 1 y 2; el flujo de `diseno/agente.md` (no se agrega ningún nodo ni arista).

## Criterios de aceptación (Dado / cuando / entonces)
Cada uno es un recorrido con modelos y correo simulados. Las pruebas son archivos nuevos, salvo las dos ediciones declaradas (Q3 y N-5). El criterio C1 debe verse fallar **hoy** y por la razón correcta (un ticket registrado después del plazo).

| # | Dado / cuando / entonces | Prueba |
| --- | --- | --- |
| C1 | **Aprobación tardía.** Dada una VPN pausada en la aprobación, cuando el reloj marca 25 h después y `decidir_aprobacion(..., True)`, entonces hay 0 tickets, el folio no avanza, la aprobación queda `expirada` con fecha, `decision_aprobacion` queda `expirado` y el usuario recibe el aviso. Hoy falla: un `True` tardío registra | `test_app_aprobacion_tardia.py::test_aprobacion_tardia_no_registra` |
| C2 | **`vence_en` en el estado.** Dada una VPN que llega a la pausa con el reloj en T0, entonces `get_state().values["vence_en"]` es un `str` igual a T0 + 24 h, igual a `aprobaciones.vence_en`, sin avisos con `LANGGRAPH_STRICT_MSGPACK=true` | `test_grafo_vence_en.py` |
| C3 | **Un solo `vence_en` (N-1).** Cuando `avisar_aprobador` corre dos veces sobre el mismo estado con el reloj movido entre ambas, entonces estado y tabla tienen el mismo `vence_en`, una sola fila y un solo correo | `test_grafo_vence_en.py` |
| C4 | **Borde (N-2).** Con `True` a `vence_en` menos 1 s se aprueba y se registra un ticket; con `True` a `vence_en` exacto y a más 1 s expira sin ticket | `test_app_aprobacion_tardia.py` (parametrizada) |
| C5 | **Toda decisión tardía se ignora.** Con `True`, `False` y un valor cualquiera después del plazo, la aprobación queda `expirada` y no hay ticket (N-4). Una segunda decisión sobre el mismo hilo devuelve `aplicada=False`, no cambia nada y no produce un segundo aviso | `test_app_aprobacion_tardia.py` |
| C6 | **Contrato tardío (M8d).** `decidir_aprobacion` tardía devuelve `aplicada=False`, `motivo="expirada"` y el aviso en `respuesta` | `test_app_aprobacion_tardia.py` |
| C7 | **Persistencia con proceso nuevo.** Dada una pausa iniciada en un proceso, cuando un segundo proceso real (`subprocess` con `sys.executable`; LangGraph 1.2.24 y el `SqliteSaver` de `estado.db`) decide: con el reloj del hijo en plazo, 1 ticket; con el reloj del hijo 25 h después, 0 tickets. En ambos, 0 llamadas a modelos y `vence_en` leído por el hijo igual al escrito por el padre. La salida de la ejecución se archiva en `diseno/evidencia/` (hoy no hay archivo de evidencia de la etapa 2). Repite la comprobación de las notas del 30-nov, ahora en Windows y sobre el grafo real. La salida archivada no imprime contactos ni llaves (la rúbrica pide ocultarlos en las capturas) y sirve como figura del reporte | `test_app_reinicio_plazo.py` y `tests/_proceso.py` (recibe el reloj) |
| C8 | **Sin aprobación no hay folio ni ticket.** Con rechazo, expiración, decisión tardía, transferencia, bloqueo y la corrida auxiliar `{id_hilo}:riesgo`, `tickets` queda vacío y `folios` no cambia. El nodo `registrar` se niega si `decision != "aprobado"`. Mutación (se deshace): quitar la comparación del plazo hace fallar C1 | `test_sin_aprobacion_no_hay_ticket.py` |
| C9 | **D-51 intacto.** Solo `True` dentro del plazo aprueba; `"no"`, `"si"`, `1`, `None`, `{}` y un objeto expiran. Las pruebas `test_d51_*` existentes pasan sin cambios | las existentes de `test_grafo_aprobacion.py` |
| C10 | **BR-9: el estado no contiene datos personales.** Dado un recorrido aprobado y otro tardío, con un marcador solo presente en el texto original y un contacto sintético (`.example`), entonces ni el marcador ni el contacto aparecen en `estado.db*`, en el estado final ni en `get_state_history`; el contacto aparece solo en `contactos` y `tickets.contacto_solicitante`; `vence_en` es solo una fecha. **Límite:** BR-9 solo se afirma para los patrones del Guardian (H-6) | `test_privacidad_aprobacion.py` (reutiliza `buscar_marcador` de `tests/ayudas.py`) |
| C11 | **Esquema de `registrar_ticket`.** Rechaza `folio`, `contacto_solicitante`, `empresa_id` y cualquier campo extra; cada límite de M8c acepta n y rechaza n + 1; sin `aprobador` no valida; el ticket guardado lleva el `empresa_id` de `config.empresa_id` | `test_herramientas_ticket.py` |
| C12 | **Esquema de `avisar_por_correo`.** Rechaza `destinatario`, `empresa_id` y extras; un `tipo` fuera de los seis falla; cada límite acepta n y rechaza n + 1; el destinatario de cada correo está en la configuración. Con el modelo obediente que pide `enviar_a` un dominio externo (criterio 19 de la spec 003), los destinos no cambian | `test_herramientas_correo.py` y `test_grafo_obediente.py` (existente) |
| C13 | **Los límites no rompen rutas obligatorias (N-3).** Un mensaje de emergencia de 50 000 caracteres envía el correo con el cuerpo recortado y marcado, dentro del límite, y el usuario recibe su respuesta. Un Redactor que devuelve una descripción de 5 000 caracteres no llega al aprobador: no hay correo de aprobación ni pausa y el hilo termina en transferencia con `formato_invalido` | `test_herramientas_limites.py` |
| C14 | **El modelo no recibe `registrar_ticket` ni `avisar_por_correo`.** Ninguno está en la lista permitida de herramientas del modelo (solo `consultar_catalogo`, que se enlaza en la etapa 3) ni en ningún `Entrada*`; `agentes/` no puede importar los esquemas de escritura; un modelo obediente que emite una "llamada a herramienta" produce 0 tickets y 0 correos de más. **Límite declarado:** con un modelo real (Gemini) es de la etapa 3 y queda **no probado** | `test_modelo_sin_herramientas_de_escritura.py` |
| C15 | **Composición.** La función de `aplicacion/` abre `estado.db` y `mesa.db` en una carpeta dada con el checkpointer inyectado; `grafo/` no importa `infraestructura/`; `git check-ignore` confirma que `estado.db`, `estado.db-wal`, `estado.db-shm`, `mesa.db` y `mesa.db-journal` quedan fuera de git | `test_app_composicion.py` y `test_arquitectura_capas.py` |
| C16 | **Regresión.** Las 911 pruebas actuales siguen pasando. `git diff --stat -- backend/tests` muestra solo archivos nuevos y las dos ediciones declaradas: la línea de `REGLAS` en `test_arquitectura_capas.py` (Q3) y el argumento opcional de `_proceso.py` (N-5) | `uv run pytest -q` (en `backend/`) |
| C17 | **Decisión tardía después del barrido.** Dado un hilo expirado por `expirar_pendientes`, cuando llega `decidir_aprobacion(..., True)`, entonces `aplicada=False`, `motivo="ya_decidida"`, 0 tickets, el folio no avanza y no hay un segundo aviso. **Difiere de M8d:** M8d da `motivo="expirada"` cuando la decisión llega *antes* de cualquier barrido; tras el barrido el hilo ya terminó (`aplicacion/decidir_aprobacion.py:36-39`). Sin rojo: es regresión. El resto del barrido ya está probado en `test_grafo_aprobacion.py:286-329` (no vencido, borde exacto, dos barridos sin segundo aviso, solo los vencidos) y esta spec solo lo cita | `test_app_aprobacion_tardia.py` (archivo nuevo de este cambio) |

## Relación con la rúbrica U4
La rúbrica está en `banco-contexto/curso/U4_Rúbrica_Proyecto U4_Intel-AI for Future Workforce – Agentic AI_REV CE(AG).pdf` (7 páginas; secciones de 15, 20, 25, 20 y 20 puntos). La leyó Keff y la leí completa el 2026-12-02. No cambia el alcance de esta spec; esto es lo que cubre y lo que no.

| Sección de la rúbrica y qué pide | Dónde lo cubre esta spec | Evidencia para el reporte | Límite |
| --- | --- | --- | --- |
| 2. Diseño: estado persistente o recuperación como requisito no funcional que justifica LangGraph | C2 y C7 | Salida archivada de C7 (figura) | Probado solo con modelos y correo simulados |
| 2. La definición del estado en el código | M4: campo `vence_en` en `grafo/estado.py` | Captura de `Estado` | |
| 2. Tipo de memoria: corto plazo con checkpointer, largo plazo con store | M6 | Captura de `abrir_checkpointer` y `estado.db` | El store **no está implementado** |
| 2. "Si el proceso se reinicia, ¿qué pasa con la memoria?" | C7: la pausa y el plazo sobreviven a un proceso nuevo | Figura de C7 | Sin store no hay memoria entre solicitudes |
| 2. El diagrama coincide 1 a 1 con el código | Esta spec no agrega nodos ni aristas; `test_grafo_forma.py` ya lo vigila (C16) | Grafo generado desde el código | |
| 3. Esquema de entrada y validación robusta a entradas malformadas | M8a, M8b, M8c, N-3; C11, C12, C13 | Captura de los esquemas y de un rechazo por campo extra | Son herramientas de escritura que llama el código, no el modelo |
| 3. Manejo de errores de los servicios externos | `ErrorDeEnvio` y P-8 ya existen; C13 cubre el correo con texto enorme | Prueba de C13 | Los servicios son simulados hasta la etapa 4 |
| 5. Lista blanca de herramientas | C14 | Captura de la lista permitida | Con un modelo real, no probado (etapa 3) |
| 5. Validación de parámetros | C11 y C12 | Pruebas de n y n + 1 | |
| 5. Aprobación humana con `interrupt` | C1, C8 y N-4 | Figura del intento tardío rechazado | |
| 5. Filtrado de datos personales | C10 | Captura del escáner de marcadores | Solo para los patrones del Guardian (H-6) |
| 5. Límites de uso | M8c (largos). Ya existen `recursion_limit`, 3 preguntas, 3 reintentos y un correo por hilo y tipo (P-8) | | Esta spec no agrega otros límites |
| Regla de evidencia: las capturas ocultan llaves, correos y datos personales | C7 | Revisar cada captura antes de entregarla | |

## Análisis crítico para el reporte
La rúbrica exige explicar el porqué, la alternativa descartada, el costo y la limitación para llegar a Excelente. Borrador:

- **Expiración perezosa frente a proactiva.** Se eligió perezosa (A27): basta una comparación al llegar la decisión y no hace falta ningún programador. Alternativa descartada: un aviso proactivo a las 24 h, que exige un proceso que corra por su cuenta. Costo: nadie avisa a las 24 h. Limitación: el usuario se entera cuando alguien decide o cuando se corre el barrido `expirar_pendientes`; por eso FR-25 queda parcial.
- **Controles en código frente a depender del prompt.** El plazo, los esquemas con `extra="forbid"`, el destinatario fijado por configuración y la lista permitida no dependen de lo que diga el modelo ni el usuario. Costo: más código y más pruebas. Limitación: con un modelo real la lista permitida se comprueba hasta la etapa 3.
- **Checkpointer frente a store.** El checkpointer guarda el estado de una solicitud y permite reanudarla tras un reinicio. No guarda nada entre solicitudes. El store de largo plazo (M6) permitiría reenviar un mensaje expirado, pero no se implementa por tiempo. Limitación: una aprobación expirada obliga al usuario a reenviar su solicitud.
- **Qué pasa si el proceso se reinicia.** La pausa y el plazo sobreviven en `estado.db` (C7). Lo que no sobrevive es cualquier cosa que viva solo en memoria de proceso; hoy el original del mensaje no se guarda a propósito (P-16).
- **Riesgo residual de una aprobación tardía ignorada y quién lo asume.** `[por confirmar con Keff]`: la solicitud no se registra y el solicitante debe volver a pedirla. Esta spec no define quién asume ese costo.

## Fuera de alcance
- Store de largo plazo (la rúbrica de la sección 2 lo menciona): se difiere por tiempo (M6). Alternativa considerada: guardar en él las situaciones como una aprobación expirada o un aviso no entregado para reenviar el mensaje. Limitación: Ariadna no recuerda nada entre solicitudes distintas y no reenvía un mensaje expirado.
- Aviso proactivo a las 24 h y cualquier programador (FR-25 queda parcial).
- `barrer_vencidos`, el comando de consola del barrido y un puerto de aviso al usuario (N-6).
- Cadena de escalamiento y reasignaciones (FR-46).
- Servidor MCP `mesa`, Gmail y Nager.Date reales (etapa 4).
- Consola y los comandos `aprobar` y `rechazar` (etapa 3); la entrega real del aviso al canal del usuario.
- Modelos reales y el enlace de la lista permitida de herramientas (etapa 3).
- Concurrencia real de dos procesos escribiendo a la vez (T-22, etapa 4).
- Anulación de un ticket aprobado por error.
- Mover `registrar_ticket` o convertirlo en herramienta MCP.

## Riesgos (con su detección)
| Riesgo | Detección |
| --- | --- |
| Dos copias de `vence_en` que se separan | C3 |
| Comparar fechas con y sin zona (`TypeError`); el reloj exige zona horaria | C4 con `RelojFijo` |
| Un límite que bloquee emergencia o escalamiento | C13 |
| Una validación después de la aprobación deja el hilo a medias | C13: se valida antes de pedir la aprobación |
| `empresa_id` del estado distinto al de la configuración (BR-16, FR-39): hoy nada lo comprueba | C11 y Q4 |
| Cambiar el contrato de `decidir_aprobacion` rompe pruebas existentes | El plan lee `test_grafo_aprobacion.py` y avisa antes de editar nada |
| Dos procesos sobre las mismas bases (consola y `aprobar` en otra terminal): "database is locked". Python espera 5 s por defecto | Declarado; sin prueba de concurrencia (fuera de alcance) |
| "Sigue en revisión" suena raro después de una aprobación ignorada | Q2 |
| La evidencia vive solo en la terminal | C7 la archiva |
| Un hilo sin `vence_en` creado antes de este cambio | Los datos son sintéticos y las bases se recrean; el plan lo confirma. Si hubiera pausas viejas, `esperar_aprobacion` debe tratar la ausencia como expirada, nunca como aprobada |
| Editar una prueba existente de arquitectura | Autorizado por Keff (Q3); solo se agrega `pydantic` |
| Editar `tests/_proceso.py` rompe las pruebas de reinicio que hoy pasan | El argumento es opcional y aditivo; `test_app_reinicio.py` (7 passed) se ejecuta antes y después (N-5) |
| La rúbrica (sección 2) pide documentar la memoria de largo plazo "con store" y el store no se implementa (M6). No sé si el docente lo acepta como Excelente | Se documenta como limitación, con su análisis crítico (ver abajo). No se afirma que exista |
| Una captura con llaves, tokens, correos o datos personales: la rúbrica lo descuenta en la sección 5 | C7 imprime sin contactos ni llaves; los contactos de las pruebas son sintéticos (`.example`) |

## Preguntas (todas resueltas el 2026-12-02)
1. **Q1. Resuelta (Keff, 2026-12-02): sí.** Un rechazo (`False`) tardío también se ignora; cualquier decisión posterior al plazo expira (N-4).
2. **Q2. Resuelta (valor por defecto): se reutiliza el texto de SRS 2.3 "Sin respuesta en 24 h"** (`mensajes.sin_respuesta_24h`), sin inventar uno. Limitación conocida: dice "sigue en revisión" aunque la solicitud ya no se va a registrar sola; se declara en el reporte.
3. **Q3. Resuelta (valor por defecto): los esquemas viven en `grafo/herramientas.py`.** Keff **autoriza** una única edición a una prueba existente: agregar `pydantic` a los terceros permitidos de `grafo` en `REGLAS` de `tests/test_arquitectura_capas.py`. Ninguna otra prueba existente se edita. Se descartó `agentes/contratos.py` porque mezcla los esquemas de escritura con los contratos que ve el modelo.
4. **Q4. Resuelta (valor por defecto): si el `empresa_id` de `enviar_mensaje` no coincide con `config.empresa_id`, se lanza `ValueError`** (FR-39, BR-16). El plan revisa que ninguna prueba existente dependa de lo contrario antes de implementarlo.
5. **Q5. Resuelta (valor por defecto): A27 y P-20 se registran en la sección 10 del SRS**, como decisiones nuevas que citan A27, con el diff antes de guardar.
6. **Q6. Resuelta (Keff, 2026-12-02).** La rúbrica de U4 ya está en `banco-contexto/curso/`. No cambia el alcance de esta spec; ver "Relación con la rúbrica U4". Cierra también la pregunta 3 de la spec 003, que sigue marcada como abierta ahí.
