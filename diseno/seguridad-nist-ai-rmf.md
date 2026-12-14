# Ariadna · seguridad y gobernanza mapeadas contra NIST AI RMF 1.0

**Estado:** documento de trabajo, 2026-12-11. Es una **autoevaluación** hecha por el equipo del proyecto: Ariadna está **mapeada contra** AI RMF 1.0 y el perfil de IA generativa AI 600-1. Ninguna persona ajena al proyecto la evaluó, NIST no la reconoce de ninguna forma y este documento **no declara** que Ariadna satisfaga ninguno de los dos marcos: solo muestra qué controles existen, en qué estado están y qué falta.

Fuentes: [NIST AI 100-1 (AI RMF 1.0)](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf), tablas 1 a 4 (copia en [AIRC](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/)), y [NIST AI 600-1](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf), sección 2. Los textos de «qué pide» son un resumen propio del original en inglés; los identificadores se comprobaron contra esos PDF.

## Alcance y límites declarados

- **Qué es Ariadna:** un asistente de práctica para ingresar solicitudes de TI. **Solo datos sintéticos** (BR-12). No es un sistema en producción con usuarios reales.
- **Una persona** lleva el proyecto, lo opera y es la dueña de los riesgos que quedan. No hay revisión independiente.
- **Qué significa cada estado:**
  **probado** = hay una prueba o una salida que se puede volver a abrir;
  **implementado** = está en el código, sin una prueba que lo pruebe directamente;
  **diseñado** = está en un documento de diseño o en una especificación en revisión;
  **documentado** = está escrito, sin mecanismo;
  **no atendido** = no existe.
- **Qué no cubre:** no se midió con el modelo real de Gemini en esta auditoría (las pruebas usan modelos falsos y datos inventados), no se evaluó la carga ni el uso real por personas, y las mediciones detalladas de esta revisión están en un informe **privado**. Aquí solo se publican los límites que no ayudan a atacar el servicio.
- **Fuera del repositorio** quedan los documentos de proceso (requisitos, diseño del agente, bitácora de decisiones): varias filas de abajo se apoyan en ellos y por eso dicen «documentado» y no «probado».

## Qué cambió con esta revisión

| Cambio | Estado |
| --- | --- |
| El límite de intentos de acceso cuenta la IP que agrega el proxy y no la que escribe el cliente (`ARIADNA_PROXY_SALTOS`) | **Probado** en pruebas automáticas y con un servidor real, en el código del repositorio |
| El chat recuerda no escribir datos personales: una línea fija y un aviso al abrir, una vez al día (se guarda solo la fecha en el navegador) | **Probado** con pruebas de navegador; sin comprobar contra los tableros de diseño |
| El aviso «ya avisé a una persona» solo se dice si el correo se entregó (especificación 012) | **Probado** en pruebas automáticas, con una comparación contra el código anterior y una revisión independiente, en el código del repositorio |
| La detección de emergencia debe cubrir formulaciones que hoy no reconoce, sin quitar ninguna detección (especificación 013): una negación de «simulacro» o «ejemplo» de una lista cerrada ya no excluye | **Probado** en pruebas automáticas, con una comparación contra el código anterior (0 detecciones perdidas) y una revisión independiente, en el código del repositorio |

## Mapeo de AI RMF 1.0

| Subcategoría | Qué pide (resumen) | Qué hay en Ariadna | Evidencia (archivos del repositorio, salvo que se indique) | Estado | Límite declarado |
| --- | --- | --- | --- | --- | --- |
| GOVERN 1.4 | Un proceso de gestión de riesgos transparente, con políticas y controles | Reglas que no se pueden desactivar (emergencia, escalamiento, aprobación) | `backend/tests/test_sin_aprobacion_no_hay_ticket.py` | Controles probados; proceso documentado | No está escrito quién revisa los riesgos ni cada cuánto |
| GOVERN 2.1 | Roles y responsabilidades documentados y claros | Tres roles (usuario, TI, supervisor) con permisos distintos | Pruebas de la API (`backend/tests/test_api_roles.py`) | Probado (acceso); responsabilidades documentadas | El rol supervisor aún no tiene función propia; los incidentes no tienen un responsable asignado |
| GOVERN 3.2 | Definir los roles de las personas frente a la IA y su supervisión | Una persona de TI aprueba antes de que exista un ticket | `test_sin_aprobacion_no_hay_ticket.py`, `test_app_aprobacion_tardia.py` | Probado | La atención de los avisos de emergencia y transferencia depende de que el correo llegue (ver 012) |
| GOVERN 6.1 | Políticas para los riesgos de terceros | Versiones fijas (`uv.lock`); términos de Gemini consultados | Archivos de dependencias | Documentado | No hay una política escrita ni una revisión periódica de términos |
| MAP 1.1 | Propósito, contexto, impactos y supuestos | Alcance y límites escritos | `README.md`, «Límites conocidos» | Documentado | No hay un análisis de impactos sobre las personas ni de la normativa aplicable |
| MAP 2.2 | Límites del conocimiento y supervisión de la salida | Lista de límites; el borrador lo revisa TI | `README.md`, «Límites conocidos» | Documentado | Quien aprueba no siempre sabe qué no se pudo comprobar |
| MAP 3.5 | Procesos de supervisión humana definidos y evaluados | Pausa obligatoria antes de registrar | `test_grafo_aprobacion.py` | Probado (la mecánica) | No se evaluó si quien aprueba detecta errores |
| MAP 5.1 | Probabilidad y magnitud de cada impacto | Tres riesgos nombrados | Documento de diseño `gobernanza.md` (fuera del repositorio) | **No atendido** | Hay riesgos, sin probabilidad ni magnitud |
| MEASURE 2.6 | Seguridad: evaluar, fallar de forma segura | Listas de emergencia y escalamiento; textos de falla | Pruebas de `backend/tests/` | Probado, con límites | Las listas son cerradas: no reconocen toda formulación; la especificación 013 cubre una lista cerrada de negaciones y el resto queda como límite declarado |
| MEASURE 2.7 | Seguridad y resiliencia evaluadas | Guardian, sesiones, cabeceras, el modelo sin herramientas de escritura | `test_modelo_sin_herramientas_de_escritura.py`, `test_reintentos.py` | Probado en parte | El Guardian es una barrera parcial, no completa |
| MEASURE 2.8 | Transparencia y rendición de cuentas | Tabla de auditoría con veredicto, motivo, hilo y hora | Código y pruebas de la mesa | Implementado en parte | La auditoría vive en el mismo disco efímero que el estado (ver «Límites del servidor» del `README.md`) |
| MEASURE 2.10 | Riesgo de privacidad examinado y documentado | Enmascarado antes del grafo, del estado y de las trazas; aviso al usuario | `backend/tests/test_guardian_claves.py`, pruebas del chat | Probado, con límites | El filtro cubre una lista de categorías; **no** todo dato personal. No hay borrado ni retención definidos |
| MANAGE 1.3 | Respuesta planificada a los riesgos prioritarios | Matriz de tres riesgos | Documento de diseño `gobernanza.md` (fuera del repositorio) | Diseñado | No dice qué riesgos se aceptan, cada uno con su prueba |
| MANAGE 1.4 | Documentar los riesgos residuales | «Límites conocidos» | `README.md` | Documentado | Esta autoevaluación aún no está integrada ahí |
| MANAGE 2.4 | Poder desactivar el sistema | Órdenes de Cloud Run documentadas | `README.md` | Documentado, **no probado** | Una sola persona; sin criterio escrito de cuándo apagar |
| MANAGE 3.1 | Vigilar los riesgos de terceros | Reintentos, modelo de respaldo, degradación sin festivos | `test_reintentos.py`, `test_festivos_nager.py` | Probado (fallas); no atendido (vigilancia) | No hay revisión periódica de dependencias |
| MANAGE 4.1 | Monitoreo tras el despliegue, apelación e incidentes | Alerta de solicitudes | `despliegue/app/alerta-entrada.json` | Implementado en parte | No hay canal de queja o apelación ni plan de incidentes |
| MANAGE 4.3 | Comunicar y seguir los incidentes y errores | — | — | **No atendido** | No hay registro de incidentes ni a quién avisar |

## Mapeo de AI 600-1 (riesgos de IA generativa)

| Riesgo | Cómo aparece en Ariadna | Control | Estado | Límite declarado |
| --- | --- | --- | --- | --- |
| Privacidad de datos | El texto libre llega a Gemini y se guarda | Enmascarado antes del grafo; datos sintéticos; aviso al usuario | Probado, con límites | El filtro es una lista de categorías. El proveedor del modelo aplica sus propios términos: según el responsable, el proyecto de la llave tiene facturación activa, por lo que aplican las condiciones del plan pagado (**declarado, no comprobado en este documento**) |
| Seguridad de la información | Superficie web e instrucciones dentro del texto | Roles, política de origen, cabeceras, modelo sin escritura | Probado, con límites | Hay mediciones privadas de esta revisión; el detalle no se publica |
| Confabulación | El Redactor puede inventar un dato | Catálogo cerrado, prioridad por matriz, formato validado, aprobación humana | Implementado; **la veracidad no se midió** | El texto del aviso afirmaba más de lo que ocurría en algunos modos (corregido en la especificación 012, en el código del repositorio) |
| Configuración humano-IA | Sesgo de automatización al aprobar | Aprobación explícita | Implementado en parte | No se evaluó cuánto aprueba una persona sin leer |
| Cadena de valor y componentes | Gemini, LangChain, Nager.Date, Cloud Run, correo | Versiones fijas, reintentos, degradación | Probado en parte | Una dependencia de terceros con avisos sin parche publicados; no hay evaluación al cambiar de modelo |

## Lo que sigue

1. Ampliar la lista de negaciones de la especificación 013 solo con una frase que falle de verdad y su prueba.
2. Medir el filtro de privacidad con el modelo real y decidir qué categorías faltan.
3. Escribir un plan de incidentes y un registro mínimo (MANAGE 4.1 y 4.3) y un criterio de apagado (MANAGE 2.4).
4. Volver a correr esta autoevaluación después de cada cambio de modelo o de proveedor.
