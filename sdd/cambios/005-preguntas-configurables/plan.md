# Plan: tope de preguntas de seguimiento configurable
**Spec:** `sdd/cambios/005-preguntas-configurables/spec.md` (aprobada por Keff el 2026-12-03). **Estado del plan:** borrador, falta aprobar (compuerta 2 de `sdd/README.md`). **Registro de decisiones:** v1.3 (3-dic), leído completo.

## Contexto y comprobaciones previas
Hechas hoy, solo de lectura, en `backend/`:
- `Configuracion` (`grafo/puertos.py`) se construye en **un solo lugar**: `infraestructura/semillas.py:48`, con argumentos con nombre. Agregar un campo no rompe ningún otro constructor.
- `tests/test_datos.py::test_columnas_esperadas` comprueba que las columnas esperadas **estén contenidas** en el encabezado (`<=`): una columna nueva en `empresas.csv` no la rompe.
- `evaluar_completitud` tiene 4 parámetros posicionales; `test_completitud.py` los pasa posicionalmente. Un quinto parámetro **con valor por defecto** no las afecta.
- `armar_contexto` ya acepta `config=`, y varias pruebas existentes usan `dataclasses.replace(base, ...)` sobre la configuración (`test_grafo_aprobacion.py:138`, `test_grafo_categoria.py:21`, `test_grafo_modo.py:61`). Es el patrón para Q3.
- `backend/datos/empresas.csv` termina cada línea en CRLF (lo comprobé con `od -c`). Se conserva ese final de línea para no ensuciar el diff; los archivos de Python y de documentos nuevos van con LF.
- Prueba de T-05 afectadas por Q3: tres en `test_grafo_preguntas.py` (`test_tres_preguntas_sin_respuesta_util_transfieren_sin_cuarta_pregunta`, `test_las_preguntas_agotadas_avisan_a_ti_con_el_motivo`, `test_un_validador_que_nunca_completa_no_provoca_graph_recursion_error`). Las demás pruebas de ese archivo usan una sola pregunta.

## Diseño
**No cambia la forma del grafo** (`test_grafo_forma.py` lo vigila).

| Pieza | Cambio |
| --- | --- |
| `dominio/completitud.py` | Se agregan `MAX_PREGUNTAS_MINIMO = 1` y `MAX_PREGUNTAS_TECHO = 15`; `MAX_PREGUNTAS = 3` se conserva como valor por defecto. `evaluar_completitud(..., preguntas_hechas, max_preguntas: int = MAX_PREGUNTAS)` compara `preguntas_hechas >= max_preguntas`. El dominio no valida el rango: lo valida quien carga la configuración |
| `grafo/puertos.py` | `Configuracion.max_preguntas: int` (último campo) |
| `infraestructura/semillas.py` | `cargar_configuracion` lee `empresa["max_preguntas"]` con una función `_max_preguntas(empresa_id, texto)`: `int(texto)`; si falla o está fuera de 1 a 15 lanza `ValueError("max_preguntas de la empresa 'X' debe ser un entero de 1 a 15, no ...")`. Una columna ausente da el mismo error |
| `datos/empresas.csv` | Columna nueva `max_preguntas` al final: ALFA 7 y BETA 7 |
| `grafo/nodos.py` | El nodo `completitud` pasa `max_preguntas=config.max_preguntas` |

`num_preguntas` (estado) y `medicion.preguntas_seguimiento` no cambian: ya cuentan las preguntas hechas.

## Alternativas descartadas
| Decisión | Alternativa descartada | Por qué |
| --- | --- | --- |
| Valor por empresa en `empresas.csv` (Q5, Keff) | Variable de entorno o constante en un módulo | Es dato de la empresa (BR-16) y no cambia `.env.example`. Costo: hay que tocar un CSV de datos |
| Parámetro con valor por defecto 3 en el dominio | Parámetro obligatorio | Un parámetro obligatorio obligaba a editar `test_completitud.py`, que Q3 no autoriza |
| El dominio no valida el rango; lo valida el cargador | Validar en `evaluar_completitud` | El dominio recibe un número ya validado; un único punto de validación (el borde) evita dos reglas que se separen |
| Rango de 1 a 15, sin «sin tope» (Keff) | Aceptar 0 o vacío como «sin límite» | BR-14(b): al agotar, se transfiere; sin techo el bucle no termina |

## Riesgos y cómo volver atrás
| Riesgo | Tratamiento | Detección |
| --- | --- | --- |
| Con ALFA en 7, las tres pruebas de T-05 fallan | Q3: se editan solo esas tres para armar el banco con `max_preguntas=3`; antes de editarlas se comprueba que **fallan** al pasar el tope por el grafo (eso demuestra por qué hace falta la edición) | `uv run pytest tests/test_grafo_preguntas.py` antes y después |
| El contador de pasos no se reinicia por pausa y 15 preguntas dan `GraphRecursionError` | C4 con el techo; si falla, el plan se reabre y `RECURSION_LIMIT` se recalcula en función del techo (registro M3) | C4 |
| Un CSV de otra empresa sin la columna | `ValueError` explícito al cargar | C1 |
| `datos/` se reutiliza en el servidor MCP `mesa` (etapa 4) | Se espera que lea las columnas por nombre y que una más no le afecte, pero **no está verificado**: el servidor no existe todavía | Declarado |
| Cuota: L1 con el modelo real y N = 7 cuesta 17 de 20 llamadas | Q2: se corre con N = 2 por `dataclasses.replace` en la etapa 3 | Declarado |

**Cómo volver atrás.** Cambios a archivos existentes: `dominio/completitud.py`, `grafo/puertos.py`, `grafo/nodos.py`, `infraestructura/semillas.py`, `datos/empresas.csv` y las tres pruebas de Q3. Todo lo demás son archivos nuevos. Con un commit por tarea, `git revert` deja el cambio 004 como estaba.

## Pruebas
Primero la prueba, ejecutada y vista fallar **por la razón correcta**; después lo mínimo; después verde. Archivos nuevos en `backend/tests/`, desde `backend/` con `uv run pytest`.

| Criterio | Archivo | Rojo esperado hoy |
| --- | --- | --- |
| C2 | `test_completitud_max_preguntas.py` | `TypeError: ... unexpected keyword argument 'max_preguntas'` |
| C1, C5 | `test_config_max_preguntas.py` (copia de `datos/` en un directorio temporal con `empresas.csv` editado) | `AttributeError: 'Configuracion' object has no attribute 'max_preguntas'` |
| C3 | `test_grafo_max_preguntas.py` (N en 1, 3 y 7; `dataclasses.replace(cargar_configuracion("ALFA"), max_preguntas=N)`) | Con el campo ya agregado, el grafo sigue deteniéndose en 3 preguntas, no en N (para N = 1 y N = 7) |
| C4 | `test_grafo_max_preguntas.py` (N = 15, Validador que nunca completa) | Verde desde el inicio si el supuesto es cierto; **no hay rojo** (es la comprobación del supuesto) |
| C6 | `uv run pytest -q` completo | — |
| C7 | `git diff --stat -- backend/.env.example backend/pyproject.toml backend/uv.lock backend/requirements.txt` | — |

C3 con N = 3 es un control: debe pasar antes y después.

**Evidencia.** `diseno/evidencia/spec-005-preguntas.txt`: salida de `uv run pytest -v` de los archivos nuevos y de `test_grafo_preguntas.py`, y la de `uv run pytest -q` completa, con fecha y versiones (mismo formato que `spec-004-persistencia.txt`, con el arroba enmascarado si aparece). Se agrega una fila a `diseno/evidencia/README.md`.

## Documentación (al cerrar, con el diff antes de guardar donde se indica)
- `requisitos/SRS-logica-negocio.md` (**diff antes de guardar**; tiene ediciones previas de Keff): BR-14(b) y FR-10 («máximo de preguntas por solicitud, configurable por empresa»); nota de FR-48 («cuenta entre las de FR-10»); etiquetas de L27 y L73; nueva fila en la sección 10 con la lectura de Q4 (inmutable: al agotar se transfiere; el número es configurable de 1 a 15, valor inicial 7); notas en D-02, H-2 y P-12 de que el 3 queda reemplazado por esa fila. No se reescribe la historia de D-02 ni de H-2.
- `diseno/agente.md:118`, `diseno/gobernanza.md:37` («Tope de pasos»), `diseno/sistema.md:122` y `diseno/casos.md:16` (L1 = T-05): cambios mínimos, sin pisar lo de Keff.
- `banco-contexto/fuentes/DECISIONES.md` y el registro de decisiones no se editan.

## Desviaciones y aclaraciones respecto a la spec
1. La spec propone que `MAX_PREGUNTAS` se «conserve como valor por defecto»: el plan lo hace explícito como el valor por defecto del parámetro del dominio, y los extremos del rango van como constantes del dominio.
2. El supuesto de `recursion_limit` (M5) se comprueba con C4 y no se asume; no hay rojo para C4.
3. La corrida con el modelo real de L1 con N = 2 (Q2) **no es parte de este cambio**: es de la etapa 3.
