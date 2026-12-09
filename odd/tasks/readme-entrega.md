# readme-entrega
**Estado:** hecha · **Fecha:** 2026-12-07 · rama `odd/readme-entrega` (sale de `origin/main` en `8e09a72`) · solo documentos

## Objetivo y límite
Reescribir `README.md` para el estado real del código (registro D8). No cambia código, pruebas, dependencias ni reglas.

- **S1.** «qué es Ariadna, requisitos, instalación paso a paso, variables de backend/.env.example (solo nombres), cómo arrancar la consola, la API y el frontend, y cómo correr las pruebas».
- **S2.** «Verifica cada comando contra el código y pruébalo desde un clon limpio, con agentes simulados».
- **S3.** «Declara los límites: correo simulado y MCP en línea no demostrado, salvo que lo compruebes».
- **S4.** «Guarda la salida en diseno/evidencia/readme-limpio.txt, sin secretos».
- **S5.** «Trabaja en un worktree nuevo desde origin/main, sin tocar mis cambios sin confirmar».
- **S6.** «Haz commit y luego haz mergo con la rama main».

## Requisitos que cubre (BR/FR/NFR)
Ninguno nuevo. El README cita BR-3, BR-5, BR-9, BR-10, BR-11, BR-12, FR-25 y los hallazgos H-6 y H-12 del SRS.

## Pasos
Ruta: directa (sin delegación): un solo documento y su evidencia.
- [x] T1 · Reescribir `README.md` (S1, S3) · `8839e50`, `2bcde56`
- [x] T2 · Probar cada comando desde un clon limpio y guardar la salida (S2, S4) · sobre `2bcde56`
- [x] T3 · Commit y merge a `main` sin tocar los cambios sin confirmar (S5, S6) · merge `--no-ff` pedido por Keff el 2026-12-08; el contraste con `backend/.env.example` queda abierto

## Cómo se comprueba
Se clona la rama en una carpeta vacía y se ejecutan las órdenes del README. La salida va a `diseno/evidencia/readme-limpio.txt`.

## Decisiones y hallazgos mientras se hacía
- Una regla de permisos de Claude Code bloquea leer `backend/.env.example`. No se rodeó: la lista de variables del README sale de lo que lee el código. **Pendiente:** contrastarla con el archivo.
- `consola.py` no lee `ARIADNA_AGENTES`: la consola exige Gemini. Con agentes simulados solo corre la API.

## Evidencia (prueba, traza o salida)
`diseno/evidencia/readme-limpio.txt` (clon nuevo de `2bcde56`): 37 comprobaciones OK y 1 con falla.
- `uv run pytest`: 1805 passed, 2 deselected.
- `npm test`: 480 passed, **26 failed**, todas de `visual.spec.ts`. No se arregla aquí: este cambio es solo de documentos y la causa no está diagnosticada.
- `generar_secretos` respondió «generado» para `MESA_TOKEN` y las tres `ARIADNA_CLAVE_*`: esas cuatro están en la plantilla, vacías. El resto de la lista de variables no se contrastó con el archivo.
- No probado: Gemini, `pytest -m en_linea`, MCP en línea, correo real, Linux/macOS.

Los commits posteriores a `2bcde56` solo cambian prosa del README (ninguna orden), así que la corrida sigue valiendo.

Riesgo: none (solo documentos).

## Integración (2026-12-08)
- Keff pidió usar el README más completo y descartar el otro (cambios sin confirmar en `main`).
- Antes del merge se agregó el correo real (SDD 010) a la tabla de variables y a «Límites conocidos». La cifra de 1805 pruebas sigue siendo la del clon limpio del 2026-12-07.
- **Abierto:** la tabla de variables se contrastó con el código, no con `backend/.env.example` (S1): la regla de permisos sigue bloqueando su lectura.

## Log
- L1 (2026-12-07), pedido original: «ODD: readme-entrega. Trabaja en un worktree nuevo desde origin/main, sin tocar mis cambios sin confirmar. Reescribe README.md para el estado real del código: qué es Ariadna, requisitos, instalación paso a paso, variables de backend/.env.example (solo nombres), cómo arrancar la consola, la API y el frontend, y cómo correr las pruebas. Verifica cada comando contra el código y pruébalo desde un clon limpio, con agentes simulados. Declara los límites: correo simulado y MCP en línea no demostrado, salvo que lo compruebes. Guarda la salida en diseno/evidencia/readme-limpio.txt, sin secretos. Haz commit y luego haz mergo con la rama main.»
