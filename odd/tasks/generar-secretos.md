# Generar los secretos de la mesa
**Estado:** hecha (sin commit) · **Fecha:** 2026-12-07

## Objetivo y límite
Que `MESA_TOKEN` y `MESA_APROBADOR_CLAVE` se creen con `secrets` en vez de escribirlos a mano. No cambia cómo se validan (`mcp_mesa/servidor.py`, `ariadna/api/acceso.py`) ni se generan al arrancar: el servidor `mesa` y Ariadna son dos procesos que deben leer el mismo token.

Pedido de Keff: «el token que genera MESA_TOKEN, me gustaria que fuera generado por secrets mas que yo tener que dar uno». Diseño aprobado por Keff el 2026-12-07.

## Requisitos que cubre (BR/FR/NFR)
Ninguno nuevo del SRS. Sigue las reglas de seguridad de `CLAUDE.md`: llaves solo en `.env` y nunca impresas.

## Pasos
- [x] Pruebas con archivos temporales (rojo: `ImportError`, el módulo no existía).
- [x] `backend/scripts/generar_secretos.py`: llena los vacíos o ausentes; `--rotar` reemplaza los dos; no muestra valores.
- [x] Nota en `diseno/sistema.md`.

## Cómo se comprueba
`cd backend && uv run pytest -q tests/test_generar_secretos.py`

## Decisiones y hallazgos mientras se hacía
- Ante la duda no escribe: variable repetida, archivo que no es UTF-8, archivo inexistente o `*.example`.
- Escritura atómica con un temporal `.env.*` (ignorado por git).
- Respeta saltos de línea de Windows y la marca de orden del Bloc de notas.
- Claude no ejecutó el script sobre `backend/.env` (permisos): lo ejecuta Keff.

## Evidencia (prueba, traza o salida)
- 19 pruebas nuevas; suite completa: 1643 passed, 2 deselected.
- La orden `python -m scripts.generar_secretos --archivo <temporal>` se ejecutó dos veces: la segunda no cambió nada.
- Revisión nativa `review-a869e7a61c4110a6` (riesgo, resiliencia y fiabilidad): **aprobada** y acusada. Tres sugerencias que no bloquean, **aplicadas después** a pedido de Keff (2026-12-07), cada una con prueba en rojo primero:
  - R4-001: `flush` y `fsync` antes de `os.replace`.
  - R3-001: comillas con solo espacios cuentan como vacío.
  - R3-002: se conserva el comentario del final de la línea. Cambió una aserción de la prueba anterior, que exigía la línea sin comentario.
- Después de las sugerencias: 27 pruebas del script; suite completa: 1651 passed, 2 deselected. `uv --env-file` lee el valor sin el comentario.
- Segunda revisión (código ya con las sugerencias): Keff la omitió. Esa versión **no tiene revisión externa**; la cubren las pruebas.
