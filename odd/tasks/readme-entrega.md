# readme-entrega
**Estado:** en curso · **Fecha:** 2026-12-07 · rama `odd/readme-entrega` (sale de `origin/main` en `8e09a72`) · solo documentos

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
- [ ] T1 · Reescribir `README.md` (S1, S3)
- [ ] T2 · Probar cada comando desde un clon limpio y guardar la salida (S2, S4)
- [ ] T3 · Commit y merge a `main` sin tocar los cambios sin confirmar (S5, S6)

## Cómo se comprueba
Se clona la rama en una carpeta vacía y se ejecutan las órdenes del README. La salida va a `diseno/evidencia/readme-limpio.txt`.

## Decisiones y hallazgos mientras se hacía
- Una regla de permisos de Claude Code bloquea leer `backend/.env.example`. No se rodeó: la lista de variables del README sale de lo que lee el código. **Pendiente:** contrastarla con el archivo.
- `consola.py` no lee `ARIADNA_AGENTES`: la consola exige Gemini. Con agentes simulados solo corre la API.

## Evidencia (prueba, traza o salida)
Pendiente.

## Log
- L1 (2026-12-07), pedido original: «ODD: readme-entrega. Trabaja en un worktree nuevo desde origin/main, sin tocar mis cambios sin confirmar. Reescribe README.md para el estado real del código: qué es Ariadna, requisitos, instalación paso a paso, variables de backend/.env.example (solo nombres), cómo arrancar la consola, la API y el frontend, y cómo correr las pruebas. Verifica cada comando contra el código y pruébalo desde un clon limpio, con agentes simulados. Declara los límites: correo simulado y MCP en línea no demostrado, salvo que lo compruebes. Guarda la salida en diseno/evidencia/readme-limpio.txt, sin secretos. Haz commit y luego haz mergo con la rama main.»
