# Tareas: tope de preguntas de seguimiento configurable (cambio 005)

**Estado:** plan aprobado por Keff el 2026-12-03 (compuerta 2). Keff pidió empezar la implementación en el mismo mensaje (compuertas 1 a 4 cumplidas; Z3 aprobado y guardado el 2026-12-03), así que estas tareas se escribieron y se ejecutaron sin una aprobación aparte de `tareas.md` (compuerta 3): dilo si prefieres revisarlas antes. **Spec:** `spec.md` (aprobada). **Plan:** `plan.md`. **Registro de decisiones:** v1.3, leído completo. Sin commit ni push.

Reglas para todos los pasos:
- Primero la prueba, ejecutada y vista fallar **por la razón correcta**; después lo mínimo; después verde. Si el rojo es por otro motivo, avisar.
- No se cambia ni se borra una prueba existente para que pase. **Única edición autorizada (spec 005 Q3):** las tres pruebas de T-05 de `test_grafo_preguntas.py` arman el banco con `max_preguntas=3`.
- Comandos de `uv run pytest` desde `backend/`. Línea base: 1049 passed (cambio 004, sin commit todavía).
- Sin dependencias ni variables de entorno nuevas. Solo datos sintéticos. Archivos con LF, salvo `datos/empresas.csv`, que conserva su CRLF.
- Sin commit ni push.

## A. Dominio: `max_preguntas` como parámetro (C2)
- **Archivos:** `tests/test_completitud_max_preguntas.py` (nuevo); `src/ariadna/dominio/completitud.py`.
- **Primero la prueba:** con `max_preguntas=N`, `preguntas_hechas < N` y faltantes pregunta; `preguntas_hechas == N` transfiere con `preguntas_agotadas`; sin el parámetro el tope es 3. Rojo esperado: `TypeError: ... unexpected keyword argument 'max_preguntas'`.
- **Listo cuando:** pasa; `test_completitud.py` sin cambios y en verde.
- **Verifica:** `uv run pytest tests/test_completitud_max_preguntas.py tests/test_completitud.py -q`
- [x] Rojo visto (`ImportError` de las constantes nuevas y, aparte, `TypeError: unexpected keyword argument 'max_preguntas'`) · [x] Implementación · [x] Verde (52 passed con `test_completitud.py`) y suite completa

## B. Configuración por empresa (C1, C5)
- **Archivos:** `tests/test_config_max_preguntas.py` (nuevo); `src/ariadna/grafo/puertos.py`; `src/ariadna/infraestructura/semillas.py`; `datos/empresas.csv`.
- **Primero la prueba:** ALFA y BETA traen 7; 0, 16, `"x"`, vacío, `"7.5"` y la columna ausente lanzan `ValueError` que nombra la empresa; 1 y 15 se aceptan. Rojo esperado: `AttributeError: 'Configuracion' object has no attribute 'max_preguntas'`.
- **Listo cuando:** pasa; `test_datos.py` y `test_infra_semillas.py` en verde.
- **Verifica:** `uv run pytest tests/test_config_max_preguntas.py tests/test_datos.py tests/test_infra_semillas.py -q`
- [x] Rojo visto (16 fallos: `AttributeError` en los valores válidos y `DID NOT RAISE ValueError` en los inválidos; mi primer helper de CSV daba un rojo por otra razón y se corrigió antes de implementar) · [x] Implementación · [x] Verde (46 passed con `test_datos.py` y `test_infra_semillas.py`) y suite completa (1078)

## C. El grafo usa el tope de la empresa (C3, C4, C6)
- **Archivos:** `tests/test_grafo_max_preguntas.py` (nuevo); `src/ariadna/grafo/nodos.py`; `tests/test_grafo_preguntas.py` (**edición declarada Q3**, solo las tres pruebas de T-05).
- **Primero la prueba:** con la configuración en N (1, 3, 7) y un Validador que nunca completa: N preguntas, la solicitud N + 1 transfiere con `preguntas_agotadas`, el Validador recibe N + 1 llamadas, `medicion.preguntas_seguimiento == N`, sin ticket ni Redactor. C4: con N = 15, sin `GraphRecursionError`. Rojo esperado (campo ya agregado en B): el grafo sigue deteniéndose en 3 (N = 1 y N = 7).
- **Antes de editar `test_grafo_preguntas.py`:** con el nodo pasando el valor, las tres pruebas de T-05 deben **fallar** (ALFA en 7): eso justifica la edición.
- **Listo cuando:** pasan C3 y C4; las tres pruebas editadas pasan con `max_preguntas=3`; `git diff` de `test_grafo_preguntas.py` toca solo esas tres.
- **Verifica:** `uv run pytest tests/test_grafo_max_preguntas.py tests/test_grafo_preguntas.py tests/test_grafo_forma.py -q`, luego `uv run pytest -q`
- [x] Rojo visto (N = 1, N = 7, C4 y las semillas fallaban porque el grafo seguía parando en 3; N = 3 era el control y pasó) · [x] Implementación · [x] Fallo de T-05 visto antes de la edición (**solo 2 de las 3 fallaron**; la tercera, `test_un_validador_que_nunca_completa_no_provoca_graph_recursion_error`, pasaba pero con 7 ya no llegaba a agotar el tope, así que se editó igual) · [x] Edición Q3 (además de los 3 `config=CONFIG_T05`, un `import dataclasses` y la constante `CONFIG_T05`) · [x] Verde y suite completa (1083). **C4 confirmó el supuesto:** con 15 preguntas no hay `GraphRecursionError`, así que `RECURSION_LIMIT = 40` no cambia

## Z. Cierre
### Z1. Evidencia y regresión
- **Archivos:** `diseno/evidencia/spec-005-preguntas.txt` (nuevo); `diseno/evidencia/README.md` (fila).
- **Listo cuando:** (a) 1049 + nuevas, 0 failed; (b) `git diff --stat -- backend/tests` muestra solo archivos nuevos y la edición Q3 respecto a este cambio; (c) `.env.example`, `pyproject.toml`, `uv.lock` y `requirements.txt` sin diff nuevo; (d) 0 arrobas en la evidencia.
- [x] Hecho (2026-12-03): (a) `1083 passed` (1049 + 34), 0 failed; (b) la única prueba existente de este cambio que se editó es `test_grafo_preguntas.py`; (c) `.env.example`, `pyproject.toml`, `uv.lock` y `requirements.txt` sin diff; (d) 0 arrobas. Salida en `diseno/evidencia/spec-005-preguntas.txt`

### Z2. Diseño (sin SRS)
- **Archivos:** `diseno/agente.md:118`, `diseno/gobernanza.md:37`, `diseno/sistema.md:122`, `diseno/casos.md:16`. Cambios mínimos, cada afirmación con su prueba.
- [x] Corrección posterior (2026-12-03, a pedido de Keff y con su aprobación del diff): SRS líneas 23, FR-42 y FR-43 («las 3» pasa a «el máximo de la empresa, P-26») y `diseno/adr/ADR-0001-langgraph.md` línea 11. No se tocaron `prompts/etapa-1.md` (histórico) ni los comentarios de pruebas.
- [x] Hecho (2026-12-03): `agente.md` (grafo y límites), `gobernanza.md`, `sistema.md` y `casos.md` (L1); fila en `diseno/evidencia/README.md`

### Z3. SRS, con diff antes de guardar
- **Archivo:** `requisitos/SRS-logica-negocio.md`. Se prepara en una copia del scratchpad y se muestra el diff completo; **no se guarda hasta que Keff lo apruebe.**
- [x] Diff preparado (copia: `C:\Users\ksfga\AppData\Local\Temp\claude\s\757119763782\scratchpad\SRS.005.nuevo.md`; 9 cambios y la fila P-26) · [x] Aprobado por Keff (2026-12-03: «Lo apruebo los cambios como están») · [x] Guardado (2026-12-03)

## Cobertura de los criterios de la spec
| Criterio | Paso | Archivo de prueba | Resultado |
| --- | --- | --- | --- |
| C1, C5 | B | `test_config_max_preguntas.py` | pasa (rojo visto) |
| C2 | A | `test_completitud_max_preguntas.py` | pasa (rojo visto) |
| C3, C4 | C | `test_grafo_max_preguntas.py` | pasa (rojo visto; C4 confirma el supuesto) |
| C6 | C y Z1 | `uv run pytest -q` | 1083 passed |
| C7 | Z1 | `git diff --stat` | sin diff |
