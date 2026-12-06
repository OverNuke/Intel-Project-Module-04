# Consola y composición real (P8b)
**Estado:** en curso (código y pruebas sin red hechos; faltan la sesión con Gemini real y la comprobación de Nager.Date) · **Fecha:** 2026-12-06 · rama `odd/consola-y-composicion` (sale de `odd/agentes-gemini`, que NO está en `main`) · sin commit (regla del repo)

## Objetivo y límite
Que el agente corra de punta a punta con servicios reales (Gemini, MCP `mesa`, Nager.Date) desde una consola (Figuras 9 a 12), y que P9 y P10 reutilicen la misma composición. Sin tocar el grafo, el estado, un BR, la aprobación, el registro ni un envío externo. Dependencias nuevas: ninguna. El correo sigue **simulado** (límite declarado: el diseño no decidió Gmail ni SMTP).

## Requisitos que cubre (BR/FR/NFR)
BR-9 (la consola no muestra el contacto ni repite texto de excepciones), BR-12 (contacto sintético por defecto), FR-25 (`/expirar`), D-03 (aprobar y rechazar como comandos; el rol lo pone el código), FR-27 (esperas reales de `ESPERAS_MODELO`), Figura 12 (nada de llaves, tokens o correos reales en pantalla, código o git).

## Pasos
- [x] Base: rama `odd/consola-y-composicion` desde `odd/agentes-gemini`; línea base 1427 passed, 2 deselected
- [x] Pruebas primero (rojo por `ModuleNotFoundError`): `test_composicion.py`, `test_consola.py`, `test_higiene_secretos.py`
- [x] `composicion.py`: `crear_aplicacion(entorno, carpeta, *, agentes, festivos, reloj)`, `elegir_mesa`, `avisos_de_entorno`
- [x] `consola.py`: `python -m ariadna.consola` con `--hilo`, `--guion`, `--carpeta`, `--contacto`; stdin como guion
- [x] `diseno/evidencia/sesion-consola.txt` preparado, sin correr
- [ ] Con llave y OK de Keff: correr la sesión de la Figura 9 con agentes reales
- [ ] Con red: `uv run pytest -m en_linea tests/test_festivos_nager.py` (aquí el proxy lo bloqueó)
- [ ] Con MESA_URL https real: demostrar la integración MCP en línea

## Cómo se comprueba
`cd backend && uv run pytest -q` (sin red). Corrida local sin Gemini: `uv run python -m ariadna.consola` con una llave falsa solo para armar los objetos y comandos locales (`/estado`, `/correos`, `/expirar`).

## Decisiones y hallazgos mientras se hacía
- **D1.** Dos módulos: `composicion.py` (reutilizable) y `consola.py` (REPL). P9 y P10 importan el primero sin arrastrar un REPL.
- **D2.** `/nuevo` (comando extra, acordado): un hilo terminado responde «cerrado»; sin `/nuevo` un guion no podría llevar dos solicitudes.
- **D3.** Si `MESA_TRANSPORT=http` y el servidor no responde, o falta `MESA_URL` o `MESA_TOKEN`, se usa stdio local y se escribe una línea exacta: «la integración MCP en línea NO está demostrada en esta ejecución». Riesgo aceptado: una URL mal escrita pasa por stdio si nadie lee el aviso. Si el servidor responde pero ofrece algo distinto de `consultar_catalogo`, es un **error** y no un fallback.
- **D4.** Aviso al arrancar si `MESA_URL` usa `http://` fuera de localhost (el token viaja en claro; en Cloud Run debe ser `https://`) y si `LANGSMITH_TRACING` está activo.
- **H1.** `langchain-google-genai` lee la llave de `os.environ`, no del mapping que se le pasa a `crear_aplicacion`. Se corrigió `crear_modelo_gemini` (P8a) con un parámetro `api_key` opcional (`SecretStr`, no sale en `repr`) y la composición lo pasa desde `entorno`.
- **H2.** `/estado` no muestra el contacto; `Salida.escribir` oculta los valores de `GOOGLE_API_KEY`, `MESA_TOKEN` y `LANGSMITH_API_KEY` (de 6 caracteres o más) en TODA salida, incluido el eco del guion. De una excepción inesperada solo se cita la clase.
- **H3.** `/expirar` con reloj real solo cierra lo vencido (≥ 24 h): en una sesión sale «0 avisos». Demostrar un vencimiento real exige las pruebas con reloj fijo (`test_consola.py`) o esperar un día. No se agregó un reloj adelantado.
- **H4.** Con Gemini real, un 429 hace dormir hasta 10, 30 y 60 s sin imprimir nada (esperas de `ESPERAS_MODELO`).
- **H5.** Nager.Date: la prueba `en_linea` falló aquí con `403 Forbidden (agent proxy: no rule or network setting allows this host)`: límite de red del entorno de la sesión. **No verificado.**

## Evidencia (prueba, traza o salida)
- Pruebas nuevas: `test_composicion.py`, `test_consola.py`, `test_higiene_secretos.py`, más una prueba en `test_agentes_gemini.py` para `api_key`.
- Mutaciones comprobadas: la salida sin ocultar secretos, un `print` suelto y un fallback a stdio sin aviso hacen fallar justo las pruebas esperadas.
- Corrida local (llave falsa, sin Gemini): `mesa` por stdio respondió con solo `consultar_catalogo`; código de salida 0. Sin variables: «Configuración inválida: faltan variables de entorno: …», código 2.
