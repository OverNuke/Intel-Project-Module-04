# Plan: persistencia de la aprobación y registro (expiración perezosa y esquemas de entrada)
**Spec:** `sdd/cambios/004-persistencia-y-registro/spec.md` (aprobada por Keff el 2026-12-02). **Estado del plan:** aprobado por Keff el 2026-12-02, eligiendo editar `tests/_proceso.py` (opción A) y que `abrir_aprobacion` devuelva el valor guardado (opción X). Compuerta 2 de `sdd/README.md` cumplida. Siguiente: `tareas.md`, con su aprobación. No se escribe código de producto antes de esa compuerta.

## Contexto y comprobaciones previas
Hechas hoy, solo de lectura, en `backend/`:
- `uv run pytest -q`: 911 passed. `tests/test_app_reinicio.py`: 7 passed (con `subprocess`).
- **`.gitignore` tiene un hueco.** `git check-ignore` ignora `estado.db` y `mesa.db`, pero **no** `estado.db-wal` ni `estado.db-shm`. `SqliteSaver.setup()` ejecuta `PRAGMA journal_mode=WAL` (`langgraph/checkpoint/sqlite/__init__.py:146`), así que esos archivos aparecen junto a `estado.db`. `mesa.db` usa el modo por defecto y deja `mesa.db-journal` durante una transacción.
- `Registro` solo lo implementa `MesaDB`; ninguna prueba define otro. Cambiar un método del puerto afecta a un solo implementador.
- Todas las pruebas existentes que llaman `enviar_mensaje` usan `empresa_id="ALFA"` con `cargar_configuracion("ALFA")`; ninguna depende de un `empresa_id` distinto (Q4 no las rompe).
- `pydantic.ValidationError` hereda de `ValueError`, así que una prueba existente que espere `ValueError` sigue pasando si el esquema lo lanza.
- Ninguna prueba existente llama al nodo `esperar_aprobacion` directamente; solo pasa por el grafo con `Command(resume=...)`.

## Diseño (estado, nodos, aristas, herramientas)
**No cambia la forma del grafo:** mismos nodos, mismas aristas. `tests/test_grafo_forma.py` lo vigila.

### 1. Estado y expiración perezosa (M4, N-1, N-2, N-4)
| Pieza | Cambio |
| --- | --- |
| `grafo/estado.py` | Campo `vence_en: str \| None` (texto ISO con zona, DP-7) |
| `grafo/puertos.py` y `MesaDB.abrir_aprobacion` | Pasa de devolver `None` a devolver el `vence_en` vigente: tras el `INSERT OR IGNORE` hace un `SELECT` de esa fila y lo devuelve. Así el estado copia el valor que ya está en la tabla aunque el nodo corra dos veces con el reloj movido (N-1). No se agrega `leer_aprobacion` al puerto |
| `avisar_aprobador` | Escribe `vence_en` en el estado con lo que devuelve `abrir_aprobacion` |
| `esperar_aprobacion` | **Única autoridad del plazo.** Tras el `interrupt` pide `reloj.ahora()`; si `vence_en` falta o `ahora >= vence_en`, la decisión es `expirado` sea cual sea el valor recibido (N-2, N-4). Si no, sigue la regla de D-51 (`is True`, `is False`, lo demás expira). `decidido_en` es la hora en que se detecta, `aprobador_rol` es `None` si expira |
| `enviar_mensaje` | Agrega `"vence_en": None` a `_REINICIO` (DP-14) |
| `decidir_aprobacion` | No compara fechas. Tras reanudar lee el estado: si mandó `True` o `False` y el resultado fue `expirado`, devuelve `aplicada=False`, `motivo="expirada"` y el aviso en `respuesta` (M8d). Una decisión que no es `True` ni `False` sigue dando `aplicada=True` y `expirado`, como hoy (la prueba existente lo exige) |
| `expirar_pendientes` | Sin cambios. Su borde (`vence_en <= ahora`) ya es el de N-2 |

El camino de salida de una decisión tardía es el existente: `esperar_aprobacion` → `responder_sin_registro` → aprobación `expirada` con fecha, texto de `mensajes.sin_respuesta_24h()` (Q2) → `medir` con `decision_aprobacion=expirado`.

### 2. Registro: guarda de aprobación
`registrar` se niega (`RuntimeError`) si `estado["decision"] != "aprobado"`. La arista ya lo impide; la guarda es la segunda línea de defensa de C8. Arma sus datos con el esquema de abajo, con `empresa_id` tomado de `config.empresa_id`.

### 3. Esquemas de las herramientas de escritura (M8, N-3)
Módulo nuevo `grafo/herramientas.py` (Q3). Importa solo `pydantic`, la biblioteca estándar y `ariadna.dominio`. Necesita **una** edición autorizada a `tests/test_arquitectura_capas.py`: agregar `pydantic` a los terceros permitidos de `grafo` en `REGLAS`.

| Clase | Campos |
| --- | --- |
| `DatosDelTicket` | Lo que se sabe antes de la aprobación: `mesa`, `tipo`, `resumen`, `descripcion`, `categoria`, `subcategoria`, `impacto`, `urgencia`, `prioridad`, `sla_horas`, `fecha_limite_sla`, `nota_sla`, `estado`, `canal`, `id_hilo`, `id_mensaje`, `politica_aplicada`, `recibido_en` |
| `EntradaRegistrarTicket(DatosDelTicket)` | Agrega `aprobador` (obligatorio, no vacío), `aprobado_en` (obligatorio) y `modo_registro` (solo `aprobado`). Sin `empresa_id`, `folio` ni `contacto_solicitante` |
| `EntradaAvisarPorCorreo` | `tipo` (`Literal` de los seis valores), `id_hilo`, `asunto`, `cuerpo`. Sin `destinatario` ni `empresa_id` |

Todas con `extra="forbid"`. Límites de M8c: `resumen` 100, `descripcion` 2000, `categoria` y `subcategoria` 64, `tipo`, `impacto`, `urgencia` y `prioridad` 16, `id_hilo` e `id_mensaje` 128, `asunto` 200, `cuerpo` 8000. Los valores que faltan en M8c (`nota_sla`, `canal`, fechas, `mesa`, `aprobador`, `politica_aplicada`) se fijan en la tarea con el máximo real medido, nunca por debajo de lo que hoy produce el código.

**Dónde se aplican**
- `verificar_formato` (nodo existente): además de `dominio/formato.verificar_formato`, construye `DatosDelTicket` desde el estado. Si falla, agrega el problema a `problemas_formato` y el flujo existente (`redactar` otra vez, luego `transferir` con `formato_invalido`) lo resuelve. Así un borrador que no cabe **no llega al aprobador** (N-3). No se edita `dominio/formato.py`.
- `registrar`: construye `EntradaRegistrarTicket`, pasa `.model_dump()` a `registro.registrar_ticket` y le suma `empresa_id` desde la configuración. `MesaDB` no cambia.
- `grafo/avisos.armar_correo`: valida `tipo` primero con `_destinatario` (mismo `ValueError` y mismo mensaje de hoy), recorta, construye `EntradaAvisarPorCorreo` y arma el `Correo` con el destinatario de la configuración.

**Recorte (N-3).** Función pura nueva `dominio/recorte.py::recortar(texto, maximo)`: si cabe, lo devuelve igual; si no, lo corta y termina con la marca `[…recortado]`. Se usa en dos niveles: (a) las plantillas acotan lo libre antes de armar el correo, para que el contacto y las líneas de activación sobrevivan (presupuestos iniciales: mensaje 1500, evidencia 120, valor de un campo 200); (b) `armar_correo` recorta `asunto` y `cuerpo` como red de seguridad. Con textos bajo el límite el resultado es idéntico al actual, así que `test_mensajes_correo.py` no cambia. Los presupuestos son una propuesta: C13 los confirma o los corrige.

**Lista permitida del modelo (C14).** Módulo nuevo `agentes/permitidas.py` con `HERRAMIENTAS_PERMITIDAS` (cada agente a su tupla; solo el Clasificador lleva `consultar_catalogo`, que se enlaza en la etapa 3) y `grafo/herramientas.py` con `HERRAMIENTAS_DE_ESCRITURA = ("registrar_ticket", "avisar_por_correo")`. `agentes/` no puede importar `grafo/` (`REGLAS` solo le permite `ariadna.agentes`), así que el lado del modelo no puede referirse a los esquemas de escritura.

### 4. Composición (M1) y `.gitignore`
- `aplicacion/ensamblar.py`: `abrir_aplicacion(carpeta, *, agentes, crear_notificador, festivos, config, reloj, esperas, dormir)` crea la carpeta si falta, abre `mesa.db` y `estado.db` (nombres fijos), arma el grafo con el checkpointer inyectado y devuelve un objeto con `ctx: Contexto` y `cerrar()`. `crear_notificador` es una función que recibe la `MesaDB` y el reloj, porque el notificador simulado guarda en esa base. No lee variables de entorno ni crea ninguna.
- `.gitignore`: agregar `*.db-*` (cubre `-wal`, `-shm` y `-journal`). Es un ajuste pequeño a la configuración, dentro del punto 1 de la petición.
- `tests/ayudas.armar_contexto` no se toca. La prueba de composición verifica que `abrir_aplicacion` da el mismo comportamiento que ese banco.

### 5. Q4
`enviar_mensaje` lanza `ValueError` si `empresa_id != ctx.config.empresa_id`, antes de tocar el grafo, las tablas o el Guardian.

## Alternativa descartada y por qué
| Decisión | Alternativa descartada | Por qué |
| --- | --- | --- |
| Plazo comprobado en el nodo `esperar_aprobacion` | Comprobarlo en `decidir_aprobacion` | El nodo es el único camino común: `decidir_aprobacion`, `expirar_pendientes` y un `Command(resume=...)` directo pasan por él. Comprobarlo en la función dejaría abierto el segundo y el tercero |
| `abrir_aprobacion` devuelve el `vence_en` vigente (decidido por Keff, 2026-12-02) | Agregar `leer_aprobacion` al puerto `Registro`; o conservar el `vence_en` del estado sin tocar el puerto | Una llamada en vez de dos y un método menos en el contrato. Costo: cambia el tipo de retorno de un método del puerto (un solo implementador). La segunda alternativa no cubre una caída antes del checkpoint: el estado aún no tiene valor y calcularía otro |
| Esquemas en `grafo/herramientas.py` (Q3) | `agentes/contratos.py` | Mezclaría los esquemas de escritura con lo que ve el modelo y debilitaría C14 |
| Recortar y luego validar | Rechazar el correo si no cabe | Rechazarlo dejaría una emergencia sin correo ni respuesta (BR-13, BR-15, P-19). Costo: un correo puede llegar con texto recortado y marcado |
| Validar el borrador en `verificar_formato` | Validar solo en `registrar` | Después de la aprobación un fallo deja el hilo a medias. Costo: el nodo hace una comprobación más |
| C7: editar `tests/_proceso.py` (decidido por Keff, 2026-12-02) | Crear helpers nuevos (`_proceso_plazo.py`, `ayudas_plazo.py`) | Un solo helper y sin código repetido. Costo: es una edición a un archivo de pruebas existente (autorizada, N-5), así que el plan la hace aditiva: un tercer argumento opcional con la hora; sin él, el hijo se comporta igual que hoy. Limitación: el hijo sigue armando con `armar_contexto`, no con `abrir_aplicacion`; `abrir_aplicacion` se prueba en C15 dentro de un solo proceso |
| Expiración solo perezosa | Un programador de avisos a las 24 h | Fuera de alcance por tiempo; FR-25 queda parcial |

## Riesgos y cómo volver atrás
| Riesgo | Tratamiento | Detección |
| --- | --- | --- |
| Una prueba existente falla por el campo nuevo o por el cambio de tipo de retorno | Se detiene el trabajo y se avisa a Keff; **no** se edita una prueba para que pase | `uv run pytest -q` completo al cerrar cada tarea |
| `esperar_aprobacion` con `vence_en` ausente (hilo creado antes del cambio) | Se trata como expirado, nunca como aprobado | Prueba con un estado sin `vence_en` |
| Comparar fechas con y sin zona (`TypeError`) | El reloj exige zona y `vence_en` lleva offset | C4 con `RelojFijo` |
| Los presupuestos de recorte no bastan y el cuerpo de emergencia pasa de 8000 | Red de seguridad en `armar_correo` | C13 con 31 activaciones de evidencia enorme y un mensaje de 50 000 caracteres: el cuerpo cabe y conserva el contacto |
| Editar `tests/_proceso.py` rompe las 2 pruebas de reinicio que hoy pasan | El argumento nuevo es opcional y aditivo; sin él, el hijo hace lo mismo que hoy. Se ejecuta `test_app_reinicio.py` (7 passed) antes y después de editarlo | Las 7 pruebas de `test_app_reinicio.py` |
| La edición a `REGLAS` abre la puerta a otros imports | Se agrega solo `pydantic`; una prueba nueva comprueba que `grafo/` sigue sin importar `infraestructura/` ni `aplicacion/` | `test_arquitectura_capas.py` |
| `.gitignore` no cubre los archivos de WAL | `*.db-*` | `git check-ignore` sobre `estado.db-wal`, `-shm` y `mesa.db-journal` (C15) |
| Dos procesos sobre las mismas bases | Sin prueba de concurrencia (fuera de alcance); espera por defecto de 5 s | Declarado |
| Observado, fuera de alcance: `decidir_aprobacion` recibe `empresa_id` pero no lo usa, y `thread_id` es el `id_hilo` sin la empresa | No se toca; se anota para la etapa de segunda empresa | Documentado, no probado |

**Cómo volver atrás.** Todo el código nuevo está en archivos nuevos (`grafo/herramientas.py`, `dominio/recorte.py`, `agentes/permitidas.py`, `aplicacion/ensamblar.py`, las pruebas y la evidencia). Los cambios a archivos existentes son pocos y acotados: `grafo/estado.py`, `grafo/nodos.py`, `grafo/avisos.py`, `grafo/puertos.py`, `infraestructura/mesa_db.py` (`abrir_aprobacion`), `aplicacion/decidir_aprobacion.py`, `aplicacion/enviar_mensaje.py`, `dominio/mensajes.py` (acotar lo libre), `.gitignore` y dos ediciones autorizadas a pruebas (una línea de `tests/test_arquitectura_capas.py` y un argumento opcional en `tests/_proceso.py`). Con un commit por tarea, `git revert` de esos commits deja la etapa 2 como estaba.

## Pruebas
Primero la prueba, ejecutada y vista fallar **por la razón correcta**; después la implementación mínima; después la prueba pasando. Las pruebas son archivos nuevos en `backend/tests/` y se ejecutan desde `backend/` con `uv run pytest`. Solo hay **dos ediciones autorizadas a archivos de pruebas existentes** (Q3 y N-5): una línea de `REGLAS` en `test_arquitectura_capas.py` y un argumento opcional con la hora en `tests/_proceso.py`. Para mover el reloj no hacen falta ayudas nuevas: `armar_contexto` ya acepta `reloj` y `RelojFijo` tiene `avanzar`.

| Criterio | Archivo y prueba | Rojo esperado hoy |
| --- | --- | --- |
| C1 | `test_app_aprobacion_tardia.py::test_aprobacion_tardia_no_registra` | `len(tickets) == 1` en vez de 0: un `True` a +25 h registra |
| C2, C3 | `test_grafo_vence_en.py` | `KeyError: 'vence_en'` |
| C4, C5, C6 | `test_app_aprobacion_tardia.py` (parametrizadas) | Mismo motivo que C1; C6 falla por `aplicada=True` |
| C7 | `test_app_reinicio_plazo.py` (hijo: `tests/_proceso.py` con hora opcional como tercer argumento). Casos: aprobar en plazo registra 1 ticket; aprobar 25 h después registra 0 | El hijo no acepta hora; el caso tardío falla como C1 |
| C8 | `test_sin_aprobacion_no_hay_ticket.py` + mutación: quitar la comparación de plazo debe hacer fallar C1; quitar la guarda de `registrar` debe hacer fallar C8 | La guarda no existe |
| C9 | Las `test_d51_*` existentes, sin cambios | Verdes antes y después |
| C10 | `test_privacidad_aprobacion.py` (usa `buscar_marcador` de `ayudas.py`: marcador y contacto fuera de `estado.db*` y del historial; el contacto solo en `contactos` y `tickets`) | Verde desde el inicio: es regresión sobre el campo nuevo |
| C11 | `test_herramientas_ticket.py` | `ModuleNotFoundError` |
| C12 | `test_herramientas_correo.py` + `test_grafo_obediente.py` existente | `ModuleNotFoundError` |
| C13 | `test_herramientas_limites.py` (emergencia de 50 000 caracteres; Redactor con 5 000 caracteres de descripción y guion de dos salidas) | Hoy el correo sale sin tope y el borrador llega al aprobador |
| C14 | `test_modelo_sin_herramientas_de_escritura.py`: la lista permitida, los `Entrada*`, un modelo simulado que devuelve `tool_calls` con `registrar_ticket` | `ModuleNotFoundError` |
| C15 | `test_app_composicion.py` (VPN completa hasta el ticket sobre `abrir_aplicacion`; `git check-ignore` de los archivos de las dos bases) | `ModuleNotFoundError` |
| C16 | `uv run pytest -q` completo; `git diff --stat -- backend/tests` | — |

Más pruebas nuevas (no en la lista de la spec): `test_recorte.py` (función pura), un estado sin `vence_en` que expira, `enviar_mensaje` con otro `empresa_id` lanza `ValueError` (Q4, antes de tocar nada) y una de `armar_correo` con tipo desconocido que conserva el mensaje de error de hoy.

**Evidencia de C7.** Se archiva en `diseno/evidencia/spec-004-persistencia.txt` la salida de `uv run pytest -v` de los archivos de C1 a C7 y C15, con la fecha y las versiones (Python, `langgraph`, `langgraph-checkpoint-sqlite`). Esa salida solo imprime nombres de pruebas, sin contactos ni llaves. Se agrega una fila a `diseno/evidencia/README.md`.

**Documentación (al cerrar, con el diff antes de guardar donde se indica).**
- `requisitos/SRS-logica-negocio.md`, sección 10 (Q5): FR-25 → "parcial"; A27 con expiración perezosa; P-20 y las decisiones nuevas. **Diff antes de guardar.**
- `diseno/agente.md`: tabla de estado (`vence_en`) y la memoria, con la idea del store de largo plazo como no implementada (M6).
- `diseno/sistema.md`: encabezado ("Nada está implementado") y la nota de que `registrar_ticket` es un método del puerto `Registro` y `avisar_por_correo` es el puerto `Notificador`. Ambos archivos ya tienen cambios sin commit de Keff; las ediciones se hacen sobre ellos sin pisarlos.
- `diseno/gobernanza.md`: las filas de `registrar_ticket` y `avisar_por_correo` citan los esquemas y la lista permitida.

## Desviaciones y aclaraciones respecto a la spec
1. La spec decía que C7 "amplía `tests/_proceso.py`" y que C16 pedía solo archivos nuevos: se contradecían. Keff eligió editar `_proceso.py`; la spec se ajusta (N-5 y C16: dos ediciones declaradas, la de Q3 y esta).
2. `.gitignore` crece con `*.db-*`: la spec solo pide comprobar que los `.db` se ignoran, pero los archivos de WAL son parte de lo mismo.
3. `abrir_aprobacion` cambia de tipo de retorno (puerto `Registro`). No es una herramienta de escritura nueva, pero es un cambio de contrato interno.
4. El rojo de C10 no existe: es una prueba de regresión que hoy debería pasar. Se ejecuta antes y después para comprobarlo.
