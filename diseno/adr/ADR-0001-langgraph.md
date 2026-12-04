# ADR-0001: LangGraph para orquestar Ariadna

**Estado:** aceptada por Keff el 2026-11-30 · **Fecha:** 2026-11-30

## Contexto
El flujo de Ariadna mezcla pasos fijos y llamadas a modelos en un orden que importa:

| Necesidad | Requisito |
| --- | --- |
| Reglas deterministas antes y después de los modelos | BR-3, BR-14, FR-47 |
| Preguntar y reanudar, hasta el máximo de preguntas de la empresa (`max_preguntas`, spec 005), sin perder el contexto | FR-10, FR-11 |
| Detenerse hasta que una persona apruebe | BR-5, FR-20, FR-25 |
| Reintentos y falla recuperada | FR-27, FR-28, NFR-4 |
| Una sola escritura de ticket | BR-7, FR-26, NFR-5 |
| Ver qué camino siguió cada solicitud | FR-30, NFR-12, NFR-36 |

## Decisión
LangGraph para el flujo, usando componentes de LangChain (modelo, salida estructurada, herramientas MCP) dentro de los nodos. No es "uno u otro".

## Alternativas descartadas
- **Agente de LangChain (`create_agent`)**: menos código y corre sobre LangGraph, pero el modelo decide el siguiente paso. Aquí el orden lo deben fijar las reglas.
- **Deep Agents**: orientado a tareas abiertas y largas; no es el caso.
- **Python sin framework**: posible, pero habría que construir la persistencia, la pausa y las trazas, y el curso pide elegir entre LangChain y LangGraph.

## Costos y límites
- Más código y conceptos que aprender (estado, nodos, aristas, checkpointer).
- Al reanudar un `interrupt`, el nodo se ejecuta otra vez desde el inicio: los efectos van en nodos separados o son idempotentes.
- El checkpointer no evita tickets duplicados: eso lo da una llave única en la base.
- El plazo de 24 h de la aprobación necesita lógica propia en este diseño.

## Fuentes
- https://docs.langchain.com/oss/python/langgraph/overview
- https://docs.langchain.com/oss/python/concepts/products
- https://docs.langchain.com/oss/python/langgraph/interrupts
- Evidencia local: `../evidencia/README.md`

## Cuándo revisar
Si el alcance se reduce a un agente conversacional sin pausas ni compuertas.
