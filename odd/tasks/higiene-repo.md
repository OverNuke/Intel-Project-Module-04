# Higiene del repositorio (entrega U4)
**Estado:** en curso · **Fecha:** 2026-12-02

## Objetivo y límite
Dejar el repositorio listo para la rúbrica de la U4 (entrega 2026-12-07): README que permita preparar el entorno, `.env.example`, requirements con versiones fijas y cero llaves en código e historial.
Límite: solo configuración y documentación. No se cambia código de dominio (ADR-0002), no se reescribe historial (D7), no se hace commit ni push.

## Requisitos que cubre (BR/FR/NFR)
Ninguno de negocio. Aplica la regla de producto 2 (BR-9, P-2: nada sensible en estado ni trazas) y la regla de seguridad de `CLAUDE.md` (llaves solo en `.env`).
Decisiones de Keff: D5 publicar `.env.example`; D6 requirements con versiones fijas; D7 no tocar historial.

## Pasos
- [x] 1. Estado actual con comandos (ver Evidencia).
- [x] 2. Búsqueda de llaves en árbol y en todo el historial (gitleaks): sin hallazgos.
- [x] 3. `.env.example`: se conserva el contenido (8 variables) y vive en `backend/` (ADR-0002). Ninguna variable nueva.
- [x] 4. Requirements: ya existía `backend/requirements.txt`; coincide con `uv export`. La raíz solo trae `pre-commit` y no se toca.
- [x] 5. `.gitignore`: `*.db` y `*.sqlite*` ya cubren `estado.db` y `mesa.db`. Sin cambios.
- [x] 6. README: sección de instalación y configuración que distingue los dos `requirements.txt`.
- [ ] 7. Keff revisa `git status`, el diff y decide el commit.

## Cómo se comprueba
- `gitleaks git --log-opts="--all"` y `gitleaks dir .`: sin leaks.
- `git check-ignore -v`: `.env` ignorado; `backend/.env.example` no ignorado.
- `uv export --frozen --no-hashes` a un archivo temporal y `diff` contra `backend/requirements.txt` (sin la cabecera): sin diferencias.

## Decisiones y hallazgos mientras se hacía
- `backend/requirements.txt` ya existía (commit `4e436a2`); el pedido asumía que faltaba.
- `.env.example` estaba en la raíz y ADR-0002 lo ubica en `backend/`: se movió a `backend/` (Keff). El archivo movido es idéntico al versionado (mismo hash).
- Ninguna de las 8 variables del `.env.example` se lee hoy en `backend/src`; son para la etapa con modelos reales. Los nombres de modelo (D-73) no se pudieron comprobar sin llave ni red.
- `sdd/cambios/003-etapa-2-grafo/spec.md` (P-16) dice que `.env.example` trae `LANGSMITH_TRACING=true`; el archivo trae `false`. No se editó el SDD.
- `.gitleaks.toml` allowlista un falso positivo del commit `e281d57` (`GOOGLE_API_KEY=` vacía junto a `LANGSMITH_TRACING=true`).
- No existe punto de entrada (`entradas/`, `__main__`): hoy no hay agente que correr; el README solo puede documentar instalación y pruebas.
- El estado del README (2026-11-30) dice que no hay grafo ni modelos y no hay evidencia de la etapa 2 en `diseno/evidencia/`. No se tocó; hay que actualizarlo al cerrar la etapa 2.

## Evidencia (prueba, traza o salida)
- gitleaks historial: 9 commits, 1.74 MB, "no leaks found" (2026-12-02).
- gitleaks árbol: 40.87 MB, "no leaks found" (2026-12-02).
- `git hash-object backend/.env.example` = `git rev-parse HEAD:.env.example` = `60a2ef8e40094bafe7a393d21efded10eb916a57`.
- `uv export --frozen`: 148 líneas, igual a `backend/requirements.txt` salvo la cabecera; `uv.lock` sin cambios.
