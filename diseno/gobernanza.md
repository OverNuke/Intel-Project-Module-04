# Gobernanza y riesgos de Ariadna

**Estado:** diseño. Las etapas 1 y 2 ya tienen código, pero este documento no verifica qué controles de la matriz están implementados ni probados: hasta que cada fila cite una prueba o una traza, todo lo descrito cuenta como diseñado. La matriz usa el formato del Tema 4.3; el marco general es NIST AI RMF como guía, sin afirmar cumplimiento.

## NIST AI RMF
| Función | En Ariadna | Evidencia que habrá que mostrar |
| --- | --- | --- |
| Govern | Responsable (Keff), reglas inmutables (BR-15), decisiones registradas | `CLAUDE.md`, SRS, bitácora |
| Map | Uso, límites, flujo de datos y frontera de confianza | SRS, `diagramas/` |
| Measure | 9 casos, ataques sin modelo, casos de trabajo normal (falsos positivos) | `pytest`, trazas |
| Manage | Controles en código, aprobación, auditoría, incidente convertido en caso de prueba | Código y matriz |

Referencias: AI RMF 1.0 (en revisión) https://www.nist.gov/itl/ai-risk-management-framework · perfil de IA generativa NIST AI 600-1.

## Herramientas por nivel de permiso (Tema 4.3)
Niveles: 1 lectura · 2 cambio acotado y reversible · 3 efecto externo o que no se deshace.

| Herramienta | Nivel | ¿La puede pedir el modelo? | Control |
| --- | --- | --- | --- |
| `consultar_catalogo` | 1 | Sí (Clasificador) | Solo lectura |
| `consultar_festivos` | 1 | No | Se leen solo fechas |
| `registrar_ticket` | 3 (D-03) | No | `interrupt`, solo `decision is True` dentro del plazo, llave única (P-3). Esquema `EntradaRegistrarTicket`: sin `aprobador` no valida, campos extra prohibidos (`grafo/herramientas.py`; probado: `test_herramientas_ticket.py`, `test_sin_aprobacion_no_hay_ticket.py`). No está en la lista permitida (`test_modelo_sin_herramientas_de_escritura.py`) |
| `avisar_por_correo` | 3 | No | Destinatario de configuración (P-1), texto armado por código (D-53). Esquema `EntradaAvisarPorCorreo`: sin `destinatario` ni `empresa_id`, largos acotados y texto recortado con marca visible (probado: `test_herramientas_correo.py`, `test_herramientas_limites.py`). No está en la lista permitida |

### Excepción que hay que justificar (H-11)
El Tema 4.3 dice que una acción de nivel 3 siempre pasa por una persona. En Ariadna, los correos de emergencia, escalamiento, transferencia, aviso al aprobador y error salen **sin aprobación**: el aviso es lo que llama a la persona, y una emergencia no puede esperar (D-03, BR-13).
Controles que lo compensan: el modelo no tiene la herramienta, destinatarios fijos, contenido armado por código y registro de cada envío.
También: un correo por hilo y tipo (P-8). Falta: abrir hilos nuevos todavía permite repetirlos (H-8), y con P-5 un texto con inyección también puede disparar correos de escalamiento.

## Mecanismos de control
| Mecanismo (Tema 4.3) | En Ariadna |
| --- | --- |
| Lista permitida | El modelo solo recibe `consultar_catalogo`. `agentes/permitidas.py` la declara (solo el Clasificador); hoy ningún modelo tiene herramientas enlazadas, así que es cierta por estructura (probado: `test_modelo_sin_herramientas_de_escritura.py`). Con un modelo real, **no probado** (etapa 3) |
| Niveles de permiso | Tabla anterior |
| Revisión de cada llamada | La herramienta pedida se compara con la lista permitida antes de ejecutarla |
| Aprobación humana | `interrupt` antes de registrar. Una decisión posterior al plazo de 24 h se ignora (probado: `test_app_aprobacion_tardia.py`) |
| Tope de pasos | `recursion_limit`, tope de preguntas por empresa (1 a 15; 7 hoy; probado: `test_grafo_max_preguntas.py`), 1 reintento de formato |
| Redacción de datos | Guardian antes de guardar estado o trazas (P-2) |
| Auditoría | Tabla `auditoria` en `mesa.db`: veredicto (permitir, denegar, escalar), motivo, hilo y hora, sin datos personales |

## Matriz de tres riesgos (riesgos aceptados por Keff; celdas por demostrar en código)
Categorías: las de la sesión (basadas en OWASP). "Cómo se manifestó" recoge lo observado en U3; se actualiza con las pruebas en código.

| Riesgo | Cómo se manifestó | Prevención | Detección | Recuperación |
| --- | --- | --- | --- | --- |
| Inyección de instrucciones | En U3 una paráfrasis no se bloqueaba (D-77) | Guardian; el modelo no escribe; prioridad por matriz | Bandera "bloqueado" y auditoría | No se crea ticket; el ataque pasa a ser caso de prueba |
| Fuga de datos | En U3 se filtraban en parte claves con puntos o espacios (D-77, D-82); antes de la spec 011 también «Mi contraseña es: X» | Enmascarar antes de guardar y advertir al usuario (BR-8); contacto en tabla aparte; datos sintéticos; correo corto (P-6) | Pruebas del Guardian y revisión de trazas | Borrar el hilo y sus trazas `[por comprobar en LangSmith]` |
| Acciones inseguras | No hubo incidente. En U3, al vencer el plazo la respuesta no traía `approved` (D-51): aprobar por omisión era el riesgo | `interrupt`; `decision is True`; el modelo no registra | Auditoría; 0 tickets sin aprobador (NFR-11) | Lo no aprobado vence sin ticket; el reintento no duplica (P-3) |

**Límites abiertos:** el Guardian es por patrones (H-6): con 44 frases sintéticas escritas sin ver el código ocultó la contraseña en 37 (`diseno/evidencia/claves-despues.txt`); el límite de avisos es solo por hilo (H-8); no hay anulación de un ticket aprobado por error.

Nivel gratuito de Gemini: sus términos indican que el contenido se usa para mejorar productos y que revisores humanos pueden leerlo; piden no enviar datos personales (https://aistudio.google.com/docs/terms, versión vigente desde el 2026-03-23; consultados el 2026-11-30). Por eso, solo datos sintéticos (BR-12).

**Dato de contacto que sale de la PC:** el correo de emergencia lo lleva (P-7). Es sintético, y hay que declararlo en el reporte.

## Cómo se prueba (etapas 1, 2 y 5)
1. Política sin modelo: casos de ataque **y** de trabajo normal.
2. Modelo simulado que obedece cualquier instrucción: mide el control, no la suerte.
3. Mismo ataque antes y después del control, con traza.
