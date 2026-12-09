# Tareas: correo real para la demostración (010)
**Estado:** aprobadas (Keff, 2026-12-08)

Todo el trabajo ocurre en el worktree `correo-real` (rama `sdd/correo-real`). Comandos desde `backend/`. Sin commit ni push hasta que Keff lo pida.

- [x] **T1. Línea base.** `uv run pytest` antes de cambiar nada; se anota el resultado y cualquier falla previa.
- [x] **T2. Pruebas que fallan del adaptador** (`tests/test_infra_notificador_smtp.py`, transporte falso): CA-4, CA-5, CA-6, CA-7, y conexión con tiempo límite y verificación de certificado. Se comprueba que fallan porque el módulo no existe o no hace lo pedido.
- [x] **T3. Adaptador** `infraestructura/notificador_smtp.py`. Las pruebas de T2 pasan.
- [x] **T4. Pruebas que fallan de la composición y los mensajes** (`tests/test_composicion_correo.py`): CA-1, CA-2, CA-3, CA-8, CA-9, enmascarado en la salida y textos veraces en modo real.
- [x] **T5. Composición y consola** (`composicion.py`, `consola.py`). Las pruebas de T4 pasan y los textos del modo simulado no cambian.
- [x] **T6. Suite completa y evidencia.** `uv run pytest` completo, sin modificar pruebas existentes; salida guardada en `diseno/evidencia/010-correo-real-pytest.txt`, revisada para que no contenga direcciones reales ni claves.
- [ ] **T7. Documentación:** `README.md` (sección «Configuración»), SRS (excepción a BR-12 y precisión a P-1) y `diseno/sistema.md` (SMTP decidido).
- [ ] **T8. Prueba real (CA-10), con Keff.** Keff pone `ARIADNA_CORREO=real` y provoca una solicitud crítica sintética con `--env-file` apuntando al `.env` del árbol principal. Evidencia con la dirección enmascarada. Después, volver a `simulado`.

## Evidencia
- T1: 1805 passed, 2 deselected, antes del cambio.
- T2 y T4: en rojo antes del código (módulo inexistente; 23 fallas en la composición).
- T6: 1841 passed, 2 deselected (`diseno/evidencia/010-correo-real-pytest.txt`). Ninguna prueba existente modificada.
- T7 parcial: SRS (P-27) y `diseno/sistema.md` hechos. `README.md` queda pendiente: el de esta rama es anterior al que está sin commit en `main`; se agrega al integrar este texto bajo «Configuración»:
  «**Correo real (solo demostración):** en `backend/.env`, `ARIADNA_CORREO=real` con `ARIADNA_SMTP_USUARIO`, `ARIADNA_SMTP_CLAVE` (contraseña de aplicación) y `ARIADNA_CORREO_DEMO`. Con `simulado` (por defecto) no se envía nada. «Enviado» significa aceptado por el servidor, no entregado.»

## Verificación independiente (2026-12-08)
CA-1 a CA-9 cumplen; sin fugas ni segundo destinatario. Corregido: `/correos` en modo real, límite «enviado no es entregado» y un fallo de `anotar` que podía dejar una emergencia sin respuesta (`test_correo_real_verificacion.py`).

Pendiente de decisión de Keff:
- El aviso del modo simulado cambió (decía que no se había decidido Gmail ni SMTP), contra lo que decía T5.
- Comportamiento previo que ahora importa: si falla el envío de una solicitud crítica, el hilo se cierra sin reintento; si falla el de una aprobación, el usuario no se entera.

## Revisión nativa (2026-12-08)
Aprobada y confirmada (`review-7e2e9e356a74a910`; lentes de riesgo, resiliencia y fiabilidad). Suite tras las correcciones: 1847 passed, 2 deselected.
Hallazgos no bloqueantes, para trabajo posterior:
- R1-001: sin límite de volumen de correos (riesgo ya declarado en la spec).
- R3-001 y R4-001: fallo de envío en crítica o aprobación, sin reintento ni aviso, y sin prueba de esos dos caminos.
- R3-002: la aserción de CA-9 sobre el dominio externo debe mirar el contenido decodificado, no `as_string()`.
- R3-003: confirmar el nuevo texto del modo simulado.
- R4-002: el aviso de fallo no dice el tipo de aviso ni el hilo.

## Prueba real (T8)
- 2026-12-08, declarado por Keff: la solicitud se transfiere y el correo real llega a TI. 
- **Probado (parcial):** una emergencia en modo real termina transferida y el servidor acepta el aviso (`diseno/evidencia/010-correo-real-consola.txt` y `.png`).
- Falta para cerrar T8: captura del correo recibido con las direcciones tapadas y la salida de una solicitud de prioridad crítica.

**Riesgo del cambio:** item 2 (credenciales) y envío externo. T3 y T5 llevan verificación independiente antes de dar el cambio por terminado.

**Pendiente de Keff antes de integrar:** confirmar que `backend/.env.example` no tiene valores reales; ese cambio está sin commit en el árbol principal.
