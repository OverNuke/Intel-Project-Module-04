# Verificación en vivo (P8c)
**Fecha:** 2026-12-06 · Windows 11 · rama `odd/verificacion-en-vivo` (sale de `main` en `8805310`) · sin commit (regla del repo)
**Alcance:** probar con servicios reales lo que ya estaba escrito en `odd/tasks/agentes-gemini.md` y `odd/tasks/consola-y-composicion.md`. No agrega funcionalidad ni toca código de producto.
**Línea base:** `uv run pytest -q` desde `backend/`: **1478 passed, 2 deselected** en Windows, antes y después de este ODD (`linea-base-windows-pytest.txt` es la de después).

## Resultado en una línea
Probados con servicios reales: modelos y llave, Nager.Date, Enrutador, herramienta + esquema en la misma llamada (H2) y la sesión de consola de la Figura 9 de punta a punta. **NO probado: la integración MCP en línea (HTTP).** Hallazgo abierto: posible falso positivo del Enrutador en escalamiento (H6).

## Categorías (CLAUDE.md)
Documentado = está escrito en un documento. Diseñado = hay una decisión de diseño. Implementado = hay código. Probado = hay un archivo, traza o salida que se puede volver a abrir. «sí», «no», «parcial» o «n/a».

| # | Comprobación | Doc. | Dis. | Impl. | Probado | Evidencia y lo que NO prueba |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `.env` y variables definidas (solo sí/no) | sí | sí | sí | sí | `entorno-salida.txt`. Faltan `ARIADNA_LLAMADAS_POR_MINUTO` y `_POR_DIA` (no se usan aquí; son de P9). `LANGSMITH_TRACING` apagado. |
| 2 | Los tres IDs de modelo existen con `generateContent` | sí | sí | n/a | sí | `modelos-salida.txt` (script `listar_modelos.py`). La lista no prueba que haya cuota ni que el modelo admita herramientas + esquema. El ID del redactor (`gemini-3.5-flash`) lo propuse yo porque el original (`gemini3flashpreview`) no existe; Keff lo aceptó. |
| 3 | Nager.Date en línea, Windows | sí | sí | sí | sí | `nager-salida.txt`: 1 passed. Una petición con año y país; no prueba el comportamiento con el servicio caído (eso lo cubren pruebas con dobles). |
| 4 | `mesa` por stdio local ofrece solo `consultar_catalogo` | sí | sí | sí | sí | `mesa-salida.txt`. |
| 5 | `mesa` por HTTP en línea (MCP) | sí | sí | sí | **no** | `mesa-salida.txt`: `MESA_URL` es `http://` en localhost, el servidor no respondió (`RuntimeError`) y `elegir_mesa` cayó a stdio con `en_linea` False. **La integración MCP en línea NO está demostrada.** Falta un servidor `mesa` por HTTPS o corriendo en esa URL. El token no viaja en claro por red (host local). |
| 6 | Enrutador real devuelve una salida válida | sí | sí | sí | sí | `enrutador-en-linea-salida.txt` (salida **transcrita a mano**; repetible con 1 llamada). Antes dio 402 `RESOURCE_EXHAUSTED` por facturación del proyecto de Google Cloud; Keff activó el prepago. No prueba que la ruta sea la correcta, solo que la salida es válida. |
| 7 | H2: `bind_tools` + `response_json_schema` en la misma llamada | sí | sí | sí | sí (1 corrida) | `h2_clasificador_herramienta_y_esquema.py`, `h2-clasificador-salida.txt`. El servidor lo aceptó. No prueba que el esquema se respete si el modelo responde en texto en una llamada con herramientas (la 1.ª respuesta fue la herramienta). |
| 8 | H3: ¿el modelo usa `consultar_catalogo`? | sí | parcial | sí | **no** (observación) | Usó la herramienta en 2 de 2 corridas reales (bloque 5 y sesión 2), con el catálogo ya en el prompt. Son 2 muestras. Cada uso cuesta 1 llamada más. La decisión (dejarla o quitarla) sigue siendo de Keff. |
| 9 | H5: `PuenteCatalogo` con `ClienteMesa` real | sí | sí | sí | parcial | Por **stdio**: `sesion-consola-conteo.txt` (servidor `mesa` arrancó dos veces; una llamada a herramienta). El desglose por agente es inferido. Por HTTP: no probado (fila 5). |
| 10 | Sesión de consola de la Figura 9, de punta a punta | sí | sí | sí | sí | `sesion-consola-salida.txt`: `esperando_aprobacion` sin folio, `/aprobar`, folio `ALFA-TI-2026-000001`, resultado `registrado`. Correo **simulado**. `mesa` por stdio. |
| 11 | Señal de escalamiento del Enrutador real y transferencia (BR-18, FR-47) | sí | sí | sí | sí (1 corrida) | `sesion-consola-salida-1-escalamiento.txt`: cita literal válida, transferencia con motivo `escalamiento`, aviso simulado. |
| 12 | **H6** el Enrutador no escala un caso normal de VPN | sí | sí | sí | **no** (hallazgo abierto) | La misma frase que en la fila 11 («Me bloquea el trabajo de todo el equipo de ventas») se leyó como `perdida`. Con la frase quitada no escaló. Son 2 corridas: no generaliza. Ajustar el prompt toca BR-18/FR-47 = SDD; decidir en P9. |
| 13 | Ningún secreto en las salidas guardadas | sí | sí | sí | sí | `secretos-salida.txt` (script `revisar_secretos.py`): ni `GOOGLE_API_KEY`, `MESA_TOKEN` ni `LANGSMITH_API_KEY`, ni `AIza` ni `lsv2_`, ni caracteres invisibles, ni CRLF. |
| 14 | BR-9: ningún dato personal llega al modelo | sí | sí | sí | **no, aquí** | No se revisó lo que recibió el modelo en este ODD (rastreo apagado a propósito). Eso es del paso 4 de `arnes-casos`. |
| 15 | Fallback de `mesa` avisa con la línea exacta (D3) | sí | sí | sí | sí | `mesa-salida.txt` y `sesion-consola-salida.txt`: «la integración MCP en línea NO está demostrada en esta ejecución». |

## Conteo de llamadas de generación (entrada de P9)
Cuenta del código y de los scripts, no de AI Studio: **no pude ver AI Studio → uso**, así que esa cifra no está contrastada.

| Modelo (ID) | Llamadas que generaron | Dónde | Notas |
| --- | --- | --- | --- |
| Principal `gemini-3.1-flash-lite` | **7 medidas o por diseño, más 1 sin medir = hasta 8** | bloque 4: 1 (una llamada por diseño de la prueba, no medida); bloque 5: 2 (contador, exacto); sesión 2: 4 (contador, exacto); sesión 1: 1 sin medir (el flujo terminó en el Enrutador por escalamiento; no verifiqué que el Validador no corriera) | Además **2 intentos rechazados con 402** antes del prepago: no generaron; no sé si cuentan contra la cuota. |
| Redactor `gemini-3.5-flash` | **1** | sesión 2 (contador, exacto) | Sesión 1: 0 por el flujo (sin medir). |
| Respaldo `gemini-3.5-flash-lite` | **0** | no hubo fallo del principal | |

El contador por modelo solo cubre la sesión 2 y el bloque 5; antes de la sesión 2 no había contador. Para P9 el runner debe contar por modelo desde el principio. La cuota de 20 al día era la del nivel gratuito; el proyecto pasó a prepago el mismo día y no sé qué límites tiene ahora.

## Pendientes y decisiones de Keff
1. **MCP en línea (fila 5):** levantar un servidor `mesa` por HTTP(S) y repetir `elegir_mesa` y la sesión.
2. **H3:** decidir si `consultar_catalogo` se queda (2 de 2 corridas la usan, +1 llamada cada una) o se quita.
3. **H6:** decidir en P9 si el prompt del Enrutador necesita ajuste (SDD si toca BR-18 o FR-47).
4. **Cuota:** informar el límite real de cada modelo tras el prepago, y `ARIADNA_LLAMADAS_POR_MINUTO` / `_POR_DIA` para P9.

## Archivos de esta verificación (`diseno/evidencia/`)
`entorno-salida.txt`, `modelos-salida.txt`, `mesa-salida.txt`, `nager-salida.txt`, `enrutador-en-linea-salida.txt`, `h2-clasificador-salida.txt`, `sesion-consola-salida.txt`, `sesion-consola-salida-1-escalamiento.txt`, `sesion-consola-conteo.txt`, `secretos-salida.txt`, `linea-base-windows-pytest.txt`. Scripts de un solo uso: `comprobar_entorno.py`, `listar_modelos.py`, `probar_mesa.py`, `revisar_secretos.py`, `h2_clasificador_herramienta_y_esquema.py`, `sesion_consola_con_conteo.py`. Guion: `sesion-consola.txt` (se quitó una frase tras la 1.ª corrida; ver su cabecera).
