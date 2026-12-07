# Tareas: API HTTP y servidor web de Ariadna (006)

Cada tarea: prueba que falla → implementación → prueba que pasa → commit.

- [x] **T1** Dependencias `fastapi` y `uvicorn` exactas; `requirements.txt` regenerado.
- [x] **T2** `MesaDB`: migración idempotente, referencia `PROV-NNNN`, candado y WAL (spec §5, §7; A22). Puerto `abrir_aprobacion` y nodo `avisar_aprobador`.
- [x] **T3** Vista del hilo: `estado_de_hilo` por tabla, `fragmentos`, `ver_hilo`; `enviar_mensaje` guarda la conversación (spec §2.3, §4; A12).
- [x] **T4** Riesgo en hilo cerrado o a medias (spec §6; A13).
- [x] **T5** Mesa: listar, borrador, decidir, resultado; candado en `expirar_pendientes` (spec §2.4–2.7; A8–A11).
- [x] **T6** API: rutas, errores, autenticación, origen (spec §1–3; A1–A7, A20, A23).
- [x] **T7** Simultaneidad y esperas largas (spec §7, §8; A14–A19).
- [x] **T8** Estáticos, cabeceras, fábrica `crear_app`, modos de agentes y variables (spec §9, §10; A21).
- [x] **T9** Suite completa y evidencia `diseno/evidencia/api-pytest.txt`.
- [x] **T10** Humo con agentes simulados: `diseno/evidencia/api-humo.txt`.
- [ ] **T11** Una corrida real con Gemini.
- [x] **T12** `diseno/sistema.md` y estado final de este archivo.

## Evidencia

| Tarea | Commit | Rojo observado antes de implementar | Resultado |
| --- | --- | --- | --- |
| T1 | `a341ecf` | No aplica (dependencias) | `fastapi==0.165.2`, `uvicorn==0.55.0` |
| T2 | `3ec818f` | Faltaban columnas y métodos; 200 registros simultáneos dejaban solo 21 | 1485 passed |
| T3 | `deb7515` | `ModuleNotFoundError: ariadna.aplicacion.vista_hilo` | En verde |
| T4 | `ebc69fb` | Respondía `cerrado` en vez de `transferido` | 1529 passed |
| T5 | `bc6bb03` | `ModuleNotFoundError: ariadna.aplicacion.mesa` | 10 passed |
| T6–T8 | `f85d1c4`, `b3400c9` | `ModuleNotFoundError: ariadna.api` (rojo por módulo ausente, no regla por regla) | 1624 passed |
| T9 | cierre | — | `diseno/evidencia/api-pytest.txt`: 1624 passed, 2 deselected; 146 nuevas |
| T10 | cierre | — | `diseno/evidencia/api-humo.txt`: todo OK |
| T11 | cierre | — | **Incompleta**, ver abajo: `diseno/evidencia/api-gemini.txt` |
| T12 | cierre | — | `diseno/sistema.md` |

Desviaciones:

- T6, T7 y T8 se hicieron en un solo commit. Ese commit (`f85d1c4`) dejaba en rojo dos pruebas de higiene (`print` y `logging` en `src`); lo corrige `b3400c9`. Las pruebas existentes no se tocaron.
- Las pruebas de simultaneidad pasaron a la primera; se validan quitando cada candado (apartados 3 y 4 de la evidencia).
- Las corridas de humo usan `MESA_TRANSPORT=stdio` y el trazado de LangSmith apagado.

**T11, corrida real con Gemini (una sola).** Arrancó en modo `gemini`, el mensaje respondió en 23.7 s con 4 llamadas del modelo principal y Ariadna preguntó el tipo de conexión (Wi-Fi o cable): el mensaje de prueba no lo decía. No fue cuota ni red. No se contestó, porque pasaba del tope de 5 llamadas. **Con Gemini no quedaron probados** el borrador en la mesa, la aprobación ni el folio por HTTP.

CSP: comprobada en Chromium con el frontend compilado de esta rama (`/`, `/chat/nuevo`, `/mesa/solicitudes`): 0 violaciones y 0 errores. Ese frontend usa su API simulada: **no prueba la integración**. La comprobación no se guardó como archivo.

Pendiente de Keff: pegar en `backend/.env.example` (una regla de permisos impide editarlo):

```
MESA_APROBADOR_USUARIO=
MESA_APROBADOR_CLAVE=
ARIADNA_CONTACTO_SOLICITANTE=solicitante@alfa.example
ARIADNA_AGENTES=gemini
```
