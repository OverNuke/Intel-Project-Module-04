# Spec: etapa 1, reglas de dominio en Python
**Estado:** aprobada por Keff el 2026-11-30. Siguiente: `plan.md`.

## Problema
Las reglas de negocio están en JavaScript dentro de n8n. Hay que portarlas a Python sin modelo, red ni llaves.

## Requisitos afectados (BR/FR/NFR)
BR-3, BR-9, BR-10, BR-13, BR-18, FR-7, FR-47, FR-48, NFR-14, NFR-15.

## Comportamiento esperado
`backend/src/ariadna/dominio/`:
| Módulo | Qué hace | Referencia U3 |
| --- | --- | --- |
| `guardian.py` | Enmascara y marca bloqueo | `nodo_guardian.js` |
| `riesgo.py` | Listas de emergencia y escalamiento, precedencia, validación de la señal | `evaluar_escalamiento.js` |
| `prioridad.py` | Matriz impacto × urgencia | `nodo_prioridad_sla.js` |
| `sla.py` | Fecha límite en horas hábiles; los festivos llegan como parámetro | `nodo_prioridad_sla.js` |
| `completitud.py` | Faltantes, pregunta válida, máximo 3 | `nodo_completitud.js` |

Las semillas CSV se copian a `backend/datos/`. Dependencias: biblioteca estándar, `tzdata` (Windows no trae la base de zonas horarias) y `pytest`.

## Criterios de aceptación (Dado / cuando / entonces)
- Dados los casos de las pruebas de U3 que cubren estas reglas, cuando corren en `pytest`, entonces dan el mismo resultado; toda diferencia se documenta.
- Las 9 combinaciones de la matriz devuelven prioridad y horas (NFR-14).
- La fecha límite es correcta en el mismo día, cruzando fin de semana y cruzando festivo (NFR-15).
- Los criterios de `001-avisos-y-escalamiento` sobre precedencia pasan sin modelo.
- Hay casos de ataque y casos de trabajo normal.
- Una prueba falla si `dominio/` importa LangChain, LangGraph, SQLite u otra capa.
- Los datos de prueba usan dominios `.example`.
- Los límites conocidos del Guardian (H-6) quedan escritos como pruebas.

## Fuera de alcance
Grafo, modelos, SQLite, correo, Nager.Date, MCP, Docker.

## Preguntas abiertas
Ninguna que bloquee. Riesgo a vigilar en el plan: las expresiones regulares de JavaScript y Python no tratan igual los acentos en `\b` y `\w`.
