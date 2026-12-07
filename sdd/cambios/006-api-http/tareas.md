# Tareas: API HTTP y servidor web de Ariadna (006)

Cada tarea: prueba que falla → implementación → prueba que pasa → commit.

- [ ] **T1** Dependencias `fastapi` y `uvicorn` exactas; `requirements.txt` regenerado.
- [ ] **T2** `MesaDB`: migración idempotente, referencia `PROV-NNNN`, candado y WAL (spec §5, §7; A22). Puerto `abrir_aprobacion` y nodo `avisar_aprobador`.
- [ ] **T3** Vista del hilo: `estado_de_hilo` por tabla, `fragmentos`, `ver_hilo`; `enviar_mensaje` guarda la conversación (spec §2.3, §4; A12).
- [ ] **T4** Riesgo en hilo cerrado o a medias (spec §6; A13).
- [ ] **T5** Mesa: listar, borrador, decidir, resultado; candado en `expirar_pendientes` (spec §2.4–2.7; A8–A11).
- [ ] **T6** API: rutas, errores, autenticación, origen (spec §1–3; A1–A7, A20, A23).
- [ ] **T7** Simultaneidad y esperas largas (spec §7, §8; A14–A19).
- [ ] **T8** Estáticos, cabeceras, fábrica `crear_app`, modos de agentes y variables (spec §9, §10; A21).
- [ ] **T9** Suite completa y evidencia `diseno/evidencia/api-pytest.txt`.
- [ ] **T10** Humo con agentes simulados: `diseno/evidencia/api-humo.txt`.
- [ ] **T11** Una corrida real con Gemini.
- [ ] **T12** `diseno/sistema.md` y estado final de este archivo.

## Evidencia

(se llena al cerrar cada tarea)
