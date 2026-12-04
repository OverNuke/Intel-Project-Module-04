# Spec: tope de preguntas de seguimiento configurable (cambio 005)
**Estado:** aprobada por Keff el 2026-12-03 (compuerta 1 de `sdd/README.md` cumplida): Q1 valor inicial 7 y rango hasta 15; Q2 a Q5 como se proponían. Siguiente: `plan.md` (compuerta 2). Pedido por Keff el 2026-12-03: «subirlo a un valor configurable», porque tres preguntas «no parece realista en un ambiente real». **Registro de decisiones:** v1.3 (3-dic), leído completo. Q1 a Q5 resueltas (ver el final).

## Problema
El tope de **3 preguntas** de seguimiento es una constante del dominio (`MAX_PREGUNTAS = 3`, `dominio/completitud.py:14`). Viene de U3 (SRS D-02, «máximo 3 preguntas») y está repetido en el SRS, el diseño y las pruebas. Keff lo considera corto para un uso real y quiere un valor **configurable**, sin quitar el freno: sin tope, un Validador que nunca completa preguntaría sin fin.

## Estado actual comprobado
Categorías: **documentado**, **diseñado**, **implementado**, **probado**. Leído el 2026-12-03 en `backend/` y `requisitos/`.

| Asunto | Cómo está hoy | Categoría |
| --- | --- | --- |
| El tope | `MAX_PREGUNTAS = 3`; `evaluar_completitud` transfiere con `preguntas_agotadas` cuando `preguntas_hechas >= MAX_PREGUNTAS` (`completitud.py:147`). `completitud` es un nodo del grafo que le pasa `estado["num_preguntas"]` (`nodos.py`) | **Implementado y probado** (`test_completitud.py`, `test_grafo_preguntas.py`) |
| De dónde sale la configuración de una empresa | `Configuracion` (`grafo/puertos.py`), armada por `cargar_configuracion` desde los CSV de `backend/datos/` (`empresas.csv` trae `umbral_perdida_mxn`, `numero_emergencias`, etc., una fila por empresa: ALFA y BETA) | **Implementado** |
| `recursion_limit` | Constante `RECURSION_LIMIT = 40` (`enviar_mensaje.py:19`). El plan de la spec 003 lo justifica así: el tramo más largo entre dos pausas es de 13 nodos y el bucle de preguntas queda acotado por `MAX_PREGUNTAS` | **Diseñado.** El supuesto de que el contador de pasos se reinicia en cada pausa **lo deduzco leyendo; no lo he ejecutado**. La prueba C4 lo comprueba |
| Costo en cuota | Con el tope en 3, un caso que agota las preguntas llama al Validador 4 veces (`test_grafo_preguntas.py`: `llamadas("validador") == (4, 0)`). Por la estructura del grafo, el modelo principal recibe `2N + 3` llamadas en ese caso (Enrutador 1, Validador N + 1, Clasificador N + 1) | **Calculado, no medido** con un modelo real (la fórmula para el Clasificador la deduzco del grafo) |

## Requisitos afectados (BR/FR/NFR)
- **SRS:** BR-14(b) (L101), FR-10 (L208), FR-48 (L211, «cuenta entre las 3 de FR-10»), D-02 (L377), H-2 (L434), P-12 (L455), y las etiquetas «3 preguntas agotadas» de L27 y L73. **Toca una regla del negocio**: por eso es SDD.
- **Diseño:** `agente.md:118`, `gobernanza.md:37` («Tope de pasos»), `sistema.md:122` y `casos.md:16` (caso L1 = T-05).
- **Registro de decisiones** (M2 cuota, M3 `recursion_limit`): ver Riesgos.
- **Tensión con BR-15.** BR-14 termina con «Regla inmutable (BR-15)», pero la lista de BR-15 no incluye el tope de preguntas (solo emergencia, escalamiento, prioridad crítica, transferencia pedida, Guardian y áreas sensibles). Esta spec propone que lo inmutable sea «al agotar el máximo, se transfiere» y que el número sea configurable (Q4).
- Reglas del producto que se respetan: BR-3, BR-5 y BR-11 no cambian. **Sin datos personales nuevos** (BR-9) y solo datos sintéticos (BR-12).

## Decisiones propuestas
| ID | Decisión | Motivo |
| --- | --- | --- |
| M1 | `max_preguntas` pasa a ser un dato **por empresa**: una columna nueva de `empresas.csv` (ALFA y BETA) que `cargar_configuracion` lee como entero y expone en `Configuracion.max_preguntas` (BR-16: los datos de una empresa viven en su configuración). Sin variable de entorno nueva: `.env.example` no cambia | Es el mismo lugar de los demás valores por empresa; se cambia sin tocar código |
| M2 | **Rango válido: de 1 a 15** (Keff, Q1). Fuera del rango, no entero o ausente, `cargar_configuracion` lanza `ValueError` que nombra la empresa. **No existe «sin tope»**: el techo mantiene el freno y 0 equivaldría a no preguntar nunca | BR-14(b): al agotar el máximo se transfiere, siempre |
| M3 | `evaluar_completitud` recibe `max_preguntas` como parámetro con **valor por defecto 3**; el nodo `completitud` le pasa `config.max_preguntas`. `MAX_PREGUNTAS` se conserva como ese valor por defecto | Las pruebas de dominio existentes siguen valiendo sin editarlas |
| M4 | **Valor inicial de ALFA y BETA: 7** (Keff, Q1) | Más del doble del actual; el costo en cuota se declara en Riesgos y Q2 |
| M5 | `recursion_limit`: la prueba C4 decide. Si el contador se reinicia por pausa, `RECURSION_LIMIT = 40` no cambia; si no, el plan lo recalcula en función del techo (registro M3) | No se fija a ojo |
| M6 | Textos: `mensajes.preguntas_agotadas` y el motivo «No se completaron los datos tras las preguntas de seguimiento» **no mencionan el 3**; no cambian | Comprobado en `mensajes.py` |

## Comportamiento esperado
**Entra:** columna `max_preguntas` en `datos/empresas.csv`; `Configuracion.max_preguntas`; parámetro `max_preguntas` en `evaluar_completitud`; el nodo `completitud` lo pasa; validación en `cargar_configuracion`; pruebas nuevas; ediciones del SRS y del diseño (con el diff antes de guardar, como en el cambio 004).
**No cambia:** la forma del grafo (mismos nodos y aristas); una sola pregunta por mensaje (FR-10); la regla de la pregunta del Validador (D-30); D-63; el estado (`num_preguntas` ya existe); `medicion.preguntas_seguimiento`.

## Criterios de aceptación (Dado / cuando / entonces)
Todo con modelos y correo simulados.

| # | Dado / cuando / entonces | Prueba (archivo nuevo) |
| --- | --- | --- |
| C1 | **Carga.** ALFA y BETA traen `max_preguntas` válido en `Configuracion`. Un valor 0, 16, `"x"`, vacío o una columna ausente lanza `ValueError` que nombra la empresa (los CSV de prueba van en un directorio temporal); el rango es de 1 a 15, así que 0 y 16 fallan | `test_config_max_preguntas.py` |
| C2 | **Dominio.** Con `max_preguntas=N`: con `preguntas_hechas < N` y faltantes, pregunta; con `preguntas_hechas == N`, transfiere con `preguntas_agotadas`. Sin el parámetro, el tope es 3 | `test_completitud_max_preguntas.py` |
| C3 | **Grafo.** Con la configuración en N (1, 3 y 6) y un Validador que nunca completa: se hacen exactamente N preguntas, la solicitud N + 1 transfiere con `preguntas_agotadas`, el Validador recibe N + 1 llamadas, `medicion.preguntas_seguimiento == N` y no hay ticket ni Redactor | `test_grafo_max_preguntas.py` |
| C4 | **`recursion_limit`.** Con el techo (15) y un Validador que nunca completa, no hay `GraphRecursionError` | `test_grafo_max_preguntas.py` |
| C5 | **Sin «sin tope».** No hay forma de configurar un tope infinito: lo prueba C1 y que `Configuracion` exige un entero | `test_config_max_preguntas.py` |
| C6 | **Regresión.** Las 1049 pruebas actuales siguen pasando. Solo se edita lo que Q3 autoriza (las pruebas de T-05 de `test_grafo_preguntas.py`) | `uv run pytest -q` |
| C7 | **Higiene.** `.env.example` y las dependencias sin diff; los CSV siguen siendo sintéticos | `git diff --stat` |

## Fuera de alcance
- Quitar el tope por completo (descartado, M2).
- Subir o bajar el número de reintentos del modelo, de formato o de la pregunta del Validador.
- Un tope distinto por categoría o por mesa.
- Cambiar los 9 casos más allá de la etiqueta de L1 (ver Q2).
- Modelos reales (etapa 3).

## Riesgos
| Riesgo | Tratamiento |
| --- | --- |
| **Cuota (registro M2).** El caso L1 (T-05) con el modelo real cuesta `2N + 3` llamadas al modelo principal: 9 con N = 3 y **17 con N = 7**, de un límite de 20 por día por modelo | Q2: L1 con el modelo real se corre con N = 2 (7 llamadas) |
| Tres pruebas existentes de T-05 asumen el tope de 3 con la configuración de ALFA (ahora 6) y fallarían | Q3: edición mínima declarada, nunca borrar ni cambiar lo que afirman |
| Un valor alto cansa al usuario: cada pregunta es un mensaje más | Techo de 15 y valor inicial 7; se ajusta en el CSV |
| El supuesto del `recursion_limit` es falso | C4 y M5 |
| BR-14 se declara inmutable | Q4 |

## Preguntas (todas resueltas el 2026-12-03)
1. **Q1. Resuelta (Keff): valor inicial 7 y rango de 1 a 15** (la propuesta era 6 y de 1 a 10).
2. **Q2. Resuelta (valor por defecto): T-05 (L1) con el modelo real se corre con `max_preguntas` reducido a 2 por configuración** (7 llamadas en vez de 17), se declara en el reporte y el valor real (7) se prueba con modelos simulados. El texto de L1 pasa a «se agotan las preguntas (tope configurable)». La corrida con el modelo real es de la etapa 3; este cambio solo deja el mecanismo.
3. **Q3. Resuelta (Keff autoriza):** editar `test_grafo_preguntas.py` solo en sus tres pruebas de T-05, para que armen el banco con `max_preguntas=3`. Nada más se edita ni se borra.
4. **Q4. Resuelta (Keff aprueba):** lo inmutable es «al agotarse el máximo, se transfiere»; el número es configurable dentro del rango. Se escribe en el SRS (nueva fila de la sección 10) con el diff antes de guardar.
5. **Q5. Resuelta (Keff: «sirve»):** el valor vive en `empresas.csv` (M1).
