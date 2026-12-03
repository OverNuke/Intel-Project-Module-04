# Alinear documentos con el registro de decisiones v1.2
**Estado:** hecho, pendiente de revisión de Keff · **Fechas:** 2026-12-02 (primera pasada, v1.1) y 2026-12-03 (alineación a v1.2)

## Objetivo y límite
Aplicar D1, D2, D3 y D11 a D13 del registro v1.2 (`banco-contexto/fuentes/Ariadna U4 · Registro de decisiones-v-1.2.md`) a `diseno/sistema.md`, `diseno/agente.md`, `diseno/gobernanza.md`, `diseno/casos.md` y `requisitos/SRS-logica-negocio.md` (solo la tabla de verificación de NFR, sección 6.1).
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
- [ ] 7. Keff revisa el diff y decide el commit.

## Cómo se comprueba
- `git diff` de los archivos tocados: solo cambian las líneas descritas.
- Archivos con LF (contar `b'\r'` con Python) y sin caracteres Cf.
- Sin direcciones de correo reales ni llaves en lo añadido.
- No se ejecuta código ni pruebas: el cambio es solo texto.

## Decisiones y hallazgos mientras se hacía
- El protocolo de la herramienta (gentle-ai) dice que el trabajo pequeño no crea archivo de seguimiento; `CLAUDE.md` del proyecto pide `odd/tasks/<nombre>.md`. Se sigue el proyecto.
- La primera pasada (2026-12-02) se hizo con el registro v1.1: por eso `casos.md` y el SRS 6.1 citaban v1.1, T-01 para N1 y NFR-32. Corregido el 2026-12-03.
- El SRS del repo no tiene tabla de casos T-xx: su sección 0 remite al v0.7, que sigue sin estar en `banco-contexto/fuentes/` (el manifest lo lista como «pendiente»). Los T-xx no se pueden verificar contra el SRS.
- Las pruebas de `backend/tests` llaman `T-01` a su caso de VPN completa; falta confirmar si usan el mensaje literal (parcial, D-64) o el de T-01b.
- La fila U4-3 del SRS dice «El docente no lo ha confirmado» sobre el MCP propio, y el registro D1 dice que el docente confirmó que se necesita un MCP en línea. No se editó: manda el SRS hasta que Keff confirme de dónde sale esa confirmación.
- Choques de IDs: C1 y C2 (ataques) con los criterios C1 a C16 del SDD 004 y los tramos C1 y C2 de D-36; R1 a R3 con R-1 a R-3 del v0.8. ATQ-n no choca con el SRS del repo.

## Pendiente de Keff
- Q33 (FR-36 y FR-43 siguen «sin confirmar»; afecta a L2).
- NFR-4: leer «cola de revisión manual» como transferencia con `falla_modelo`.
- NFR-12 y NFR-36: basta medir lo que recibe el modelo falso, con 1 caso en la traza de LangSmith.
- NFR-13: marcar «V2 ≥ V1» como «No aplica».
- ID de E3 (T-38) y a qué aviso se refiere («Gmail rechaza el aviso»: aprobación, transferencia o emergencia).
- Copiar el v0.7 (y, si quiere, el plan y el reporte de U3) a `banco-contexto/fuentes/` y completar `fecha_copia` y `sha256` en el manifest.
- Fila U4-3 del SRS (confirmación del docente).

## Evidencia (prueba, traza o salida)
- Ver la verificación final: CR = 0, sin caracteres Cf, sin correos reales y `git diff --stat` de los archivos tocados.
- `diseno/evidencia/etapa-2-pytest.txt` no existe: las 911 pruebas del spec 004 son una afirmación declarada, no probada.
