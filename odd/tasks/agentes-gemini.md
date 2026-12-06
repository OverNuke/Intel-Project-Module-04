# Agentes reales sobre Gemini (Enrutador, Validador, Clasificador, Redactor)
**Estado:** en curso (código y pruebas con modelo falso hechos; falta probar con llave) · **Fecha:** 2026-12-06 · rama `odd/agentes-gemini` · sin commit (regla del repo)

## Objetivo y límite
Hoy ningún agente llama a Gemini. Crear los adaptadores reales de los cuatro agentes detrás del puerto `Agente`, **sin tocar el grafo**, el estado, un BR, la aprobación, el registro ni un envío externo. Dependencias nuevas: ninguna (`langchain_core` se importa directo pero ya llega con `langchain-google-genai`; avisado).

## Requisitos que cubre (BR/FR/NFR)
BR-9 (sin PII al modelo), BR-10 (texto del usuario = dato), BR-3 (el modelo no propone prioridad ni SLA), NFR-36 (el Enrutador no recibe catálogos), FR-8, FR-9, FR-13, FR-18, FR-27 (con `max_retries=1`), FR-47 (señal con cita literal), D-03/C14 (lista permitida de herramientas).

## Pasos
- [x] Línea base: 1348 passed, 1 deselected (Linux, 2026-12-06)
- [x] Pruebas primero, en rojo por `ImportError` (`ariadna.infraestructura.prompts` no existía)
- [x] `infraestructura/prompts.py` y `infraestructura/agentes_gemini.py` (`construir_agentes`, `PuenteCatalogo`, `crear_modelo_gemini`)
- [x] Prueba `en_linea` preparada, sin correr: `tests/test_agentes_gemini_en_linea.py`
- [x] `.env.example`: IDs de modelo vacíos con comentario
- [ ] Con llave: listar modelos y fijar los tres IDs; correr la prueba `en_linea`
- [ ] Con llave: comprobar que Gemini acepta herramientas + `response_json_schema` en la misma llamada
- [ ] Componer los agentes reales en la raíz de composición (hoy nadie lee las variables `ARIADNA_MODELO_*`): es otro cambio

## Cómo se comprueba
`cd backend && uv run pytest -q` (sin red). Con llave y OK de Keff: `uv run pytest -m en_linea tests/test_agentes_gemini_en_linea.py -q` (1 llamada del modelo principal).

## Decisiones y hallazgos mientras se hacía
- **H1 (a, código instalado, langchain-google-genai 4.5.4).** `with_structured_output(Modelo, method="json_schema")` = `self.bind(response_mime_type="application/json", response_json_schema=Modelo.model_json_schema())` + `PydanticOutputParser`. `function_calling` está desaconsejado en su docstring.
- **H2 (b).** `with_structured_output` devuelve una cadena (`RunnableSequence`): no admite `.bind_tools` después. Se arma a mano `modelo.bind_tools([...]).bind(**formato)`; la librería no lo impide. **Que el servidor de Gemini lo acepte: NO VERIFICADO** (necesita llave). Alternativa si lo rechaza: herramienta primero, esquema después = 2 llamadas siempre.
- **H3 (decisión de Keff pendiente).** El grafo ya entrega el catálogo en `EntradaClasificador.catalogo`; `consultar_catalogo` no aporta datos nuevos y cada uso cuesta una llamada de las 20 diarias. Se implementó como pide el diseño (herramienta enlazada, solo al Clasificador) y el prompt dice "úsala solo si dudas de un nombre". Alternativa: quitarla y dejar la lista permitida vacía.
- **H4.** `traducir_errores` solo se aplicaba en pruebas (`envolver` de `tests/ayudas.py`); ahora lo aplica `construir_agentes` a los 8 agentes.
- **H5.** Puente síncrono: hilo propio con su bucle y la sesión del cliente abierta (`PuenteCatalogo`); `asyncio.run` por llamada falla si quien llama ya tiene un bucle. Probado con un cliente asíncrono falso, **no** con `ClienteMesa` real.
- **H6.** El Clasificador tiene tope de una vuelta de herramienta; la segunda llamada va sin herramientas (máximo 2 llamadas por corrida).
- **H7.** Cambios a los prompts de U3: `null` en lugar de "NINGUNA"/"NINGUNO"; señal de escalamiento en el Enrutador (tipo ∈ perdida/laboral/legal, cita literal de 3 a 20 palabras, `criterio` null); se quitó la línea "Corrige el borrador anterior" (el grafo reintenta con la misma entrada, no manda esa indicación); el texto del usuario va en `<mensaje_usuario>` y no puede cerrar la etiqueta.
- **H8.** Valores de `.env.example` mutilados (`gemini3.1flashlite`…): se vaciaron. Los IDs exactos salen de `models.list` con la llave.

## Evidencia (prueba, traza o salida)
- `tests/test_agentes_gemini.py` (+ `ayudas_modelos.py`) y la extensión de `test_modelo_sin_herramientas_de_escritura.py`.
- Llamadas medidas con el contador del modelo falso: Enrutador 1 · Validador 1 · Redactor 1 · Clasificador 1 (sin herramienta) o 2 (con ella, más 1 consulta al catálogo).
- Mutaciones comprobadas (el defecto hace fallar la prueba esperada): `max_retries=6`, ejecutar la herramienta sin revisar la lista, catálogo dentro del prompt del Enrutador.
- Suite completa: 1427 passed, 2 deselected.
