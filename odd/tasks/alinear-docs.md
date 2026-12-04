# Alinear documentos con el registro de decisiones v1.3
**Estado:** hecho, pendiente de revisión y commit de Keff · **Fechas:** 2026-12-02 (primera pasada, v1.1) y 2026-12-03 (alineación a v1.2 y luego a v1.3)

## Objetivo y límite
Aplicar D1, D2, D3 y D11 a D20 del registro v1.3 (`banco-contexto/fuentes/Ariadna U4 · Registro de decisiones-v-1.3.md`) a `diseno/sistema.md`, `diseno/agente.md`, `diseno/gobernanza.md`, `diseno/casos.md` y `requisitos/SRS-logica-negocio.md` (solo la tabla de verificación de NFR, sección 6.1).
Límite: solo documentos. No se toca código, ni el spec ni el plan 004 (aprobados), ni el README. No se cambian FR-25 ni A27 (son del SDD 004). No hay commit ni push.
Regla de precedencia: si el registro y el SRS del repo difieren, manda el SRS y se avisa.

## Requisitos que cubre (BR/FR/NFR)
Ninguno de negocio nuevo. Trazabilidad de NFR-4, 10, 12, 13, 23 y 36 (D11) y de los casos de prueba (D12). NFR-32 se retiró (no está en el SRS del repo).
Rúbrica U4: secciones 2, 4 y 5.

## Pasos
- [x] 1. Leer el registro, `sistema.md`, `gobernanza.md`, `agente.md` y el SRS completos.
- [x] 2. Comparar `sistema.md` del árbol de trabajo con HEAD: D1, D2 y D3 ya estaban aplicados por Keff (sin commit).
- [x] 3. `sistema.md`: casos L3, E2 y E3, fila de la etapa 5 (D13) y la frase sobre el docente (D1).
- [x] 4. `diseno/casos.md`: tabla de casos (D12) y tabla de ataques.
- [x] 5. SRS: tabla de verificación de NFR (sección 6.1), marcada como nueva.
- [x] 6. Alineación a v1.2 (2026-12-03):
  - `banco-contexto/fuentes/`: se añade el registro v1.2; el v1.1 pasa a `obsoletos/` (con `mv`, sin borrar).
  - `casos.md`: N1 = T-01b (D-64); L2 con `motivo=prioridad_critica` y la dependencia de Q33; E2 termina en `falla_modelo`; E3 = T-38 (propuesto); referencias v1.1 → v1.2.
  - SRS 6.1: la fila de NFR-32 se sustituye por NFR-36; NFR-4 y NFR-13 se redactan como adaptación abierta; cita v1.2.
  - `sistema.md`: el estado ya no dice «Nada está implementado»; N1 con T-01b; MCP `mesa` con transporte configurable.
  - `agente.md`: se quita «cola manual (FR-28)».
  - `gobernanza.md`: se quita «Nada de lo descrito está implementado ni probado».
  - `criterios-tema-4.4.md`: se añade una nota (no se reescribe el resumen de la guía) sobre los 9 casos 3/3/3 de error.
  - `manifest.json`: entradas del v1.2 y del v1.1 obsoleto; sha256 de criterios actualizado.
- [x] 7. Alineación a v1.3 (2026-12-03, tras responder Keff las dudas):
  - Decididas: Q33 (D14), NFR-4 (D15), NFR-12 y NFR-36 (D16). Propuestas: NFR-13 (D17) y E3 = T-38 sobre el aviso de emergencia (D18).
  - El v0.7 no se copia (D19): el manifest ya no lista el v0.7, el plan ni el reporte de plan.
  - SRS: fila U4-3 actualizada (D20); Q33 pasa a «Confirmadas el 2026-12-03»; la sección 6.1 cita v1.3 y marca D15 y D16 como decididas y D17 como propuesta. FR-25, A13 y A27 no se tocaron.
  - `casos.md` y `sistema.md`: L2 sin dependencia de Q33; E3 = aviso de emergencia (T-38, propuesto); referencias a v1.3.
  - `banco-contexto/fuentes/`: se añade el registro v1.3; el v1.2 pasa a `obsoletos/` (con `mv`); `manifest.json` actualizado.
- [x] 8. Respuestas de Keff (3-dic, 17:30): D17 y D18 aprobadas; `ATQ-n` confirmado; N1 = T-01b; docente y límite de Gemini registrados (M1, M2: 20 llamadas por día por modelo); fila del registro añadida a la tabla de `CLAUDE.md`. Los cuatro agentes con modelo usarán Gemini (D21, según `diseno/agente.md` y SRS D-73). El registro sigue siendo v1.3, con nota de revisión.
- [ ] 9. Keff revisa el diff de las ediciones del 3-dic y decide el commit (la alineación a v1.2 ya está en un commit local, sin push).

## Cómo se comprueba
- `git diff` de los archivos tocados: solo cambian las líneas descritas.
- Archivos con LF (contar `b'\r'` con Python) y sin caracteres Cf.
- Sin direcciones de correo reales ni llaves en lo añadido.
- No se ejecuta código ni pruebas: el cambio es solo texto.

## Decisiones y hallazgos mientras se hacía
- El protocolo de la herramienta (gentle-ai) dice que el trabajo pequeño no crea archivo de seguimiento; `CLAUDE.md` del proyecto pide `odd/tasks/<nombre>.md`. Se sigue el proyecto.
- La primera pasada (2026-12-02) se hizo con el registro v1.1: por eso `casos.md` y el SRS 6.1 citaban v1.1, T-01 para N1 y NFR-32. Corregido el 2026-12-03.
- El SRS del repo no tiene tabla de casos T-xx: su sección 0 remite al v0.7, que no se copia al repo (registro D19). Los T-xx no se pueden verificar contra el SRS; se citan sus fuentes y lo que no conste se marca «propuesto».
- Las pruebas de `backend/tests` llaman `T-01` a su caso de VPN completa; falta confirmar si usan el mensaje literal (parcial, D-64) o el de T-01b.
- La fila U4-3 del SRS decía «El docente no lo ha confirmado» y el registro D1 decía lo contrario. Keff indicó que la confirmación viene de las respuestas del chat donde se creó el registro: la fila se actualizó (registro D20).
- Choques de IDs: C1 y C2 (ataques) con los criterios C1 a C16 del SDD 004 y los tramos C1 y C2 de D-36; R1 a R3 con R-1 a R-3 del v0.8. ATQ-n no choca con el SRS del repo.

## Pendiente de Keff
- Generar `diseno/evidencia/etapa-2-pytest.txt` con `uv run pytest | tee ...` desde `backend/` (las 911 pruebas pasan según Keff, pero no hay archivo).
- Hacer el commit de las ediciones del 3-dic (y el push, cuando quiera).

## Evidencia (prueba, traza o salida)
- Ver la verificación final: CR = 0, sin caracteres Cf, sin correos reales y `git diff --stat` de los archivos tocados.
- `diseno/evidencia/etapa-2-pytest.txt` no existe: las 911 pruebas del spec 004 son una afirmación declarada, no probada.
