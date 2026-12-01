# SDD (desarrollo guiado por especificación) — versión manual

Para cambios que tocan un BR, el contrato del estado, la forma del grafo, la aprobación, el registro o un envío externo.
gentle-ai retiró su flujo SDD en la v4.0.0 (según sus notas de versión) y Keff usa la 5.0.0, así que aquí es un proceso manual con plantillas, sin herramienta. No se ha comprobado en la instalación local.

Por cada cambio: `sdd/cambios/NNN-nombre/` con `spec.md`, `plan.md` y `tareas.md` (plantillas en `plantillas/`).

Compuertas, en orden y con aprobación de Keff en cada una:
1. `spec.md`: qué y por qué, con criterios de aceptación.
2. `plan.md`: cómo, riesgos y pruebas.
3. `tareas.md`: pasos pequeños y verificables.
4. Implementación y evidencia. Si cambia un requisito, se actualiza el SRS.

Un cambio usa ODD **o** SDD, nunca los dos.
