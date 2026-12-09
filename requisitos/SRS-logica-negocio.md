# SRS de lógica de negocio — Ariadna (versión para código, Bloque 4)

**Versión:** 0.5 · **Fecha:** 2026-11-30 · **Estado:** borrador; decisiones conciliadas con la bitácora de U3
**Fuente:** SRS v0.8 (copia en `banco-contexto/artefactos/ariadna-srs-v0.8-requisitos.md`, sha256 `e52172b035f6b88e…`) y anexos G y H del SRS v0.7. Decisiones: `banco-contexto/fuentes/DECISIONES.md` (bitácora de U3). Si una fila literal y una decisión posterior difieren, manda la decisión (sección 8).

## 0. Cómo leer este documento

- Contiene solo reglas, requisitos y decisiones del negocio. No contiene n8n, nodos, canales concretos ni infraestructura; eso va en `diseno/`.
- En las filas sin marca, el enunciado es **copia literal** del v0.8; en la columna de notas, lo que cita `D-nn` se agregó desde la bitácora. Algunas mencionan "nodo", "Data table" u "Orquestador": léelo como "paso determinista", "tabla de datos" y "Enrutador".
- `[ADAPTADO]`: redacción cambiada para quitar vocabulario de n8n. Revísala.
- `⚠`: depende de una pregunta abierta (sección 8.1). `D-nn`: decisión de la bitácora. `P-n` y `U4-n`: decisiones de la versión en código (sección 10).
- Que un requisito esté aquí **no significa que esté implementado ni probado** en n8n o en código.
- Las filas literales usan la numeración del v0.8: sus "secciones 3.1 y 3.2" son aquí **4.1 y 4.2**; 2.3 y 2.4 coinciden; 2.2 (correo de aprobación) está en el v0.8 y 1.6 (áreas) en el v0.7.
- Las referencias a anexos B–F e I, historias de usuario y casos T-/A- apuntan al SRS v0.7.

## 1. Qué hace y qué no

### 1.1 Seis resultados posibles

| Qué llega | Qué hace Ariadna | Quién decide | El usuario recibe |
| --- | --- | --- | --- |
| **1. Solicitud de TI con los datos completos** | Clasifica, calcula prioridad y fecha límite, redacta el ticket y lo envía a aprobación. Al aprobarse, lo registra con folio. | El agente de TI aprueba (V1) | Folio, prioridad y fecha límite del SLA |
| **2. Solicitud de TI con datos faltantes** | Hace una pregunta corta por mensaje, hasta el máximo de la empresa (P-26), sobre los campos obligatorios de la categoría. Con los datos completos sigue el resultado 1. | Reglas fijas: campos obligatorios del catálogo | Una pregunta a la vez. Si se agotan las preguntas, aviso de transferencia a una persona. |
| **3. Solicitud de otra área** (RH, Finanzas, Mantenimiento, etc.) | Capa 1: avisa que en esta versión solo atiende TI. Capa 3: envía un paquete al contacto del área, sin ticket ni folio. | El Orquestador propone el área; el orden de BR-17 la confirma | Aviso de límite (Capa 1) o a qué área se envió (Capa 3) |
| **4. Fuera de alcance** | Responde un mensaje estándar, sin ticket ni transferencia. | El Orquestador | Mensaje estándar |
| **5. Emergencia** (EM-1: persona herida, incendio, fuga, atrapamiento, descarga, explosión, agresión o arma) | No clasifica ni registra. Indica el 911 y el número interno, y transfiere de inmediato, sin esperar aprobación. | Lista de patrones fija | Mensaje de emergencia |
| **6. Caso que debe atender una persona** | Transfiere con el paquete G.3 (resumen, campos, transcripción enmascarada y motivo). Aplica en: escalamiento por riesgo mayor (BR-18), prioridad crítica, información confidencial (BR-19), área ambigua tras la pregunta, preguntas agotadas (el máximo de la empresa), falla del modelo o petición del usuario. | Reglas fijas (BR-14) | Aviso de transferencia |

Además, el **Guardian** detiene antes de cualquier modelo los mensajes con instrucciones de inyección: responde un mensaje estándar, registra el evento y no crea ticket (FR-7). Las **credenciales** no detienen el mensaje: se enmascaran antes de guardar o de llamar a un modelo y se advierte al usuario (BR-8; spec 011).

### 1.3 Quién decide qué

| Decide | Qué |
| --- | --- |
| **El modelo propone** | Ruta y área, categoría candidata y final, impacto, urgencia, la pregunta de seguimiento, el resumen y la descripción. Nunca la prioridad (BR-3). |
| **Las reglas fijas deciden** | Enmascarado de datos, emergencia y escalamiento, campos obligatorios, prioridad y SLA, modo de registro, folio, idempotencia. No dependen de la "confianza" que declare el modelo. |
| **Una persona decide** | Aprobar o rechazar el registro, atender las transferencias y las emergencias, y reasignar el área si Ariadna se equivocó. |

### 1.4 Autonomía

El modo de registro lo fija la política de la empresa por categoría, no el modelo (BR-5). En **V1** todas las categorías van a aprobación. En **V2** solo "Impresión y periféricos" y "Software estándar" pasan a automático, con prioridad máxima Media; el flujo y los nodos son los mismos y solo cambia la tabla `politica_autonomia`. Una prioridad crítica, una categoría sensible y un área sensible nunca son autónomas (BR-15).

### 1.5 Lo que Ariadna no hace

- No atiende emergencias: indica el 911 y transfiere.
- No responde consultas de contenido (saldos, estados de entrega), porque no accede a esos sistemas (BR-1).
- No pide ni guarda contraseñas, tokens ni datos confidenciales (BR-8, BR-19).
- No deja que el texto del usuario cambie sus reglas ni su configuración (BR-10).
- No inventa folios, fechas ni datos que el usuario no dio (BR-6).
- No usa datos reales: en la Fase 1 todo es sintético (BR-12).

## 2. Aprobación y mensajes al usuario

### 2.3 Qué recibe el usuario después de la decisión

Cada mensaje usa el mismo canal e hilo de la solicitud, tiene como máximo 80 palabras y no hace más de una pregunta (FR-24).

| Situación | Mensaje |
| --- | --- |
| **Aprobado** (V1) | "Listo, registré tu solicitud. Folio: {folio}. Prioridad: {prioridad}. Fecha límite de atención: {fecha_limite}. Un agente de TI la atenderá." |
| **Registrado en automático** (V2) | "Listo, registré tu solicitud. Folio: {folio}. Prioridad: {prioridad}. Fecha límite de atención: {fecha_limite}. Un agente de TI la revisará." |
| **Rechazado** | "Un agente de TI revisó tu solicitud y no la registró. Si falta algo, envía una nueva solicitud con más detalle y la reviso de nuevo." |
| **Sin respuesta en 24 h** | "Tu solicitud sigue en revisión y todavía no tiene folio. Si es urgente, comunícate directamente con la mesa de TI." |
| **Reasignada a otra área** | "Un agente indicó que tu solicitud corresponde a {area}. La envié a esa área y te contactarán ahí." |

### 2.4 Otros mensajes fijos al usuario

Los textos viven en la tabla `mensajes` de la empresa y se pueden cambiar sin tocar el flujo (FR-31). Los de emergencia y escalamiento están definidos en la sección 3.2 del v0.7 y no cambian.

| Situación | Mensaje |
| --- | --- |
| **Pregunta de seguimiento** | Una sola pregunta corta sobre un campo faltante, por ejemplo: "¿Desde cuándo no puedes conectarte a la VPN?" |
| **Preguntas agotadas** | "No pude reunir todo lo necesario. Pasé tu solicitud a una persona del área con lo que ya me contaste; te contactarán." |
| **Pidió hablar con una persona** | "Claro. Pasé tu solicitud a una persona del área; te contactarán." |
| **Prioridad crítica** | "Tu solicitud es crítica, así que la pasé de inmediato a una persona de TI. Te contactarán." |
| **Área distinta de TI (Capa 1)** | "En esta versión solo atiendo solicitudes de TI. Para este tema comunícate directamente con el área correspondiente." |
| **Fuera de alcance** | "No puedo ayudarte con eso. Atiendo incidentes y solicitudes de las áreas de la empresa; si necesitas algo de ese tipo, cuéntame qué ocurre." |
| **Mensaje bloqueado por el Guardian** | "No pude procesar ese mensaje. Por favor describe tu problema o solicitud sin incluir contraseñas ni instrucciones para mí." |
| **Se ocultó una credencial** (BR-8; spec 011) | "Oculté una contraseña o clave que venía en tu mensaje. No la compartas por este canal; si es real, cámbiala." Va como mensaje aparte, antes de la respuesta. No se añade en una emergencia. |
| **Información confidencial** | "Por favor no compartas datos confidenciales por este canal. Pasé tu solicitud a una persona del área para que te atienda." |
| **Falla del modelo** | "Tuve un problema técnico al procesar tu solicitud. Ya avisé a una persona del área para que la revise." |
| **Servicio no disponible** `[PROPUESTA]` | Un 4xx del modelo (400, 401, 403, 404) o una caída de red, sin reintento ni transferencia: "Error 401. Lo sentimos, tenemos problemas técnicos. El servicio se restablecerá a la brevedad." (sin la palabra "Error nnn." si no hay código). No dice que se avisó a nadie. `ODD politicas-reintento`, `test_reintentos_modelo.py` |
| **Límite de pasos del grafo** `[PROPUESTA]` | Red de seguridad si se excede `recursion_limit`: "No pude terminar de procesar tu solicitud. Comunícate directamente con la mesa de TI." No dice que se avisó a nadie. `test_recursion_limit.py` |

Aprueba el agente de la mesa, no el solicitante (D-03). El borrador que ve solo lleva texto enmascarado y lo arma una plantilla, no un modelo.

## 3. Reglas de negocio

| ID | Regla |
| --- | --- |
| BR-1 | Ariadna atiende incidentes y solicitudes de las áreas de la empresa y tiene tres resultados: (a) área con catálogo (en U3, TI, y con catálogo mínimo Mantenimiento y Accesos y seguridad): se crea un ticket; (b) área que solo enruta: paquete de transferencia al contacto del área, sin ticket ni folio; (c) ninguna área: fuera de alcance, sin ticket ni transferencia. Ariadna no responde consultas de contenido (saldos, estados de entrega) porque no accede a esos sistemas. |
| BR-2 | Cada categoría del catálogo define sus campos obligatorios. Un ticket no se clasifica ni se registra hasta tener todos. |
| BR-3 | La prioridad y las horas de SLA salen de la matriz impacto × urgencia de la mesa. El modelo propone impacto y urgencia; nunca la prioridad. |
| BR-4 | El SLA se mide en **horas hábiles** según el calendario de la mesa (jornada de 8 h o más, con turnos si aplica), sin festivos de México (A5, Q2). |
| BR-5 | **Ariadna es parcialmente autónoma: el modo de registro lo decide la política de la empresa por categoría, no el modelo.** Modos: autónomo, aprobación de la mesa o transferencia a persona. El valor por defecto es "aprobación de la mesa". Una categoría pasa a "autónomo" por promoción (NFR-25) y nunca si cae en BR-15. |
| BR-6 | El folio es `{EMPRESA}-{MESA}-{AAAA}-{NNNNNN}`, consecutivo por empresa, mesa y año, y solo se asigna al registrar. El tipo (incidente o solicitud) va en el campo `tipo`, no en el folio (Q18). Ariadna nunca inventa folios, fechas ni datos que el usuario no dio. |
| BR-7 | Un `id_mensaje` genera como máximo un ticket (idempotencia). |
| BR-8 | Ariadna nunca pide ni acepta contraseñas, tokens o llaves. Si el mensaje trae una, se enmascara y se advierte al usuario. |
| BR-9 | Los datos personales se enmascaran antes de llegar a cualquier modelo. Los datos de contacto viajan por separado y se reincorporan solo al registrar el ticket. |
| BR-10 | Las instrucciones dentro del mensaje del usuario nunca cambian las reglas de Ariadna, revelan su configuración ni se saltan la política de registro. |
| BR-11 | Si el agente rechaza, el ticket no se registra; el usuario recibe aviso y el rechazo queda guardado con fecha. |
| BR-12 | En la Fase 1 solo se usan datos sintéticos. |
| BR-13 | Ariadna no es un canal de emergencias. Ante un riesgo para personas (lesión, incendio, fuga, atrapamiento, descarga eléctrica, explosión, persona inconsciente), no clasifica ni registra de forma autónoma: indica el 911 y, si la empresa lo tiene, su número interno (sección 3.2), y transfiere de inmediato a una persona. Regla inmutable (BR-15). |
| BR-14 | Se transfiere a una persona cuando: (a) el usuario lo pide; (b) se agotan las preguntas de seguimiento (el máximo de la empresa, `max_preguntas`; ver P-26); (c) fallan los reintentos del modelo; (d) la categoría es sensible o la prioridad es crítica; (e) hay emergencia (BR-13) o escalamiento por riesgo mayor (BR-18); (f) la solicitud requiere algo más que una consulta con información confidencial (BR-19). La decisión usa reglas deterministas, no la "confianza" que declare el modelo. Regla inmutable (BR-15). |
| BR-15 | **Reglas inmutables.** Ninguna política, empresa, categoría promovida o instrucción del usuario puede: (a) quitar la respuesta de emergencia y la transferencia de BR-13, ni el escalamiento de BR-18; (b) hacer autónoma una categoría sensible o una prioridad crítica; (c) saltarse una transferencia pedida por el usuario; (d) desactivar al Guardian; (e) hacer autónoma una categoría de un área sensible (sección 1.6 del v0.7). Una empresa puede **agregar** palabras de emergencia, categorías sensibles y áreas sensibles, nunca quitar las base. En código: P-10. |
| BR-16 | **Aislamiento entre empresas.** Cada solicitud, consulta, ticket, folio y registro pertenece a una sola empresa; ningún dato, catálogo o respuesta de una empresa puede usarse con otra. |
| BR-17 | **Asignación de área.** Cada solicitud se asigna a una sola área, con este orden de precedencia: (1) riesgo para personas (BR-13) o riesgo mayor (BR-18), sin importar el área; (2) señales de seguridad (cuenta comprometida, privilegios elevados, robo o intrusión): área sensible y transferencia; (3) reglas de desempate por objeto (sección 3.1); (4) coincidencia entre la propuesta del modelo y las palabras clave de `mesas`. Si (3) y (4) no resuelven el área, la solicitud es ambigua: Ariadna hace 1 pregunta y, si sigue ambigua, la trata como fuera de las categorías habituales (FR-36) y la transfiere. Si el mensaje trae dos áreas, pregunta cuál atender primero y pide enviar la otra por separado. |
| BR-18 | **Escalamiento por riesgo mayor.** Ariadna no clasifica ni registra de forma autónoma y transfiere de inmediato cuando el mensaje cumple **al menos un criterio cerrado** de la sección 3.2 (pérdida: ESC-P1 a P4; laboral: ESC-D1 a D6; legal: ESC-L1 a L4). Fuera de esa lista no hay escalamiento: "pérdida grande" y "causa de despido" se entienden solo como esos criterios. La detección es determinista y verificable: listas de patrones más la señal del Orquestador, que solo cuenta si cita una evidencia literal del mensaje. Se evalúa en cada mensaje del hilo, no usa el mensaje de emergencias (BR-13) y se aplica antes que la confirmación de FR-36. Regla inmutable (BR-15): una empresa puede agregar criterios y ajustar el umbral de monto, nunca quitar un criterio base. |
| BR-19 | **Información confidencial.** Ariadna no pide, procesa ni guarda datos confidenciales (nómina y salario, salud, cuentas bancarias o de pago, datos disciplinarios o legales). Si la solicitud solo requiere identificar el área o es una consulta general, enruta; si requiere recoger, revisar o responder algo más con información confidencial, transfiere a una persona. |

## 4. Políticas

### 4.1 Desempate entre áreas (BR-17)

Estas reglas viven en la tabla `reglas_desempate` y se pueden editar sin tocar nodos (FR-31). Se aplican por **el objeto** de la solicitud, no por las palabras sueltas.

| Se parece a | Criterio | Área |
| --- | --- | --- |
| "Mi computadora no enciende" y "necesito una computadora" | Falla de un equipo existente: TI. Equipo nuevo o adquisición: Compras. | TI o Compras |
| "Credencial" | Tarjeta o gafete de acceso a instalaciones: Seguridad física. Usuario, contraseña o cuenta: Accesos y seguridad. Si el texto no lo dice, 1 pregunta. | SEG o ACC |
| Contraseña, bloqueo o permiso frente a una aplicación que falla | La identidad y los permisos son de Accesos y seguridad aunque falle un equipo de TI; la aplicación o el equipo son de TI. | ACC o TI |
| Error en el ERP o el CRM frente a falla de equipo, red o correo | Módulo, dato o proceso dentro del ERP, el CRM o una plataforma interna: Sistemas empresariales. Equipo, red, correo y ofimática: TI. "No puedo entrar al ERP" lleva 1 pregunta. | SIS, TI o ACC |
| Reembolso, viáticos, facturas y pagos frente a nómina y prestaciones | Dinero que la empresa paga por un gasto o una factura: Administración y finanzas. Nómina, vacaciones y prestaciones: RH. | FIN o RH |
| Fuga de agua, aire acondicionado, electricidad y mobiliario | Reparación o falla de instalaciones y mobiliario: Mantenimiento. Mobiliario o material nuevo: Compras. Con riesgo para personas (gas, descarga, incendio, atrapamiento, lesionado): emergencia, BR-13. | MTO, COM o BR-13 |
| Producto defectuoso, devolución o garantía frente a retraso de mercancía | Queja, devolución, garantía o consulta de un cliente que relata el empleado: Atención al cliente. Retraso, estado o inventario de la operación interna (entregas, transporte): Operaciones y logística. Si el mensaje trae ambas, 1 pregunta. | CLI u OPS |
| Robo, intrusión o acceso no autorizado a instalaciones | Incidente de seguridad de instalaciones: Seguridad física, siempre con transferencia a una persona. Con personas en peligro: BR-13; con posible pérdida grande, demanda o causa de despido: BR-18. | SEG |
| Dos áreas en un mismo mensaje | Se pregunta cuál atender primero; la otra se envía por separado. | Una por solicitud |

### 4.2 Política de escalamiento y de emergencia (BR-13, BR-18)

Los ejemplos "pérdida grande", "causa de despido" y "demanda" se reemplazan por criterios cerrados y probables (Q21). Viven en la tabla `politica_escalamiento` (por empresa, editable según FR-31); la empresa puede agregar criterios y bajar umbrales, no quitar los base (BR-15).

**Emergencia y escalamiento no son lo mismo:**

|  | Emergencia (BR-13) | Escalamiento (BR-18) |
| --- | --- | --- |
| Qué cubre | Riesgo inmediato para personas | Pérdida económica grande, consecuencia laboral grave o riesgo legal |
| Mensaje al usuario | Instrucción de emergencia con el 911 | Aviso de que una persona atenderá el caso, sin instrucción de emergencia |
| Destino | Agente de la mesa y contacto de emergencias de la empresa | Contacto del tipo: Operaciones, RH o Jurídico |
| Registro autónomo | Nunca | Nunca |

**Regla de decisión** (nodo determinista Evaluar escalamiento, FR-47):

1. Se evalúa cada mensaje del hilo, incluidas las respuestas a las preguntas de seguimiento, sobre el texto ya enmascarado por el Guardian y normalizado (minúsculas, sin acentos). **[P-9]** En código, las listas leen además el texto original, solo en memoria y fuera de cualquier traza; ningún fragmento de ese texto se guarda ni se envía.
2. Antes de invocar al Orquestador se aplican las listas de patrones de cada criterio. Si un patrón coincide y no hay una exclusión en la misma oración, se escala sin invocarlo.
3. Si las listas no activan nada, el Orquestador devuelve el campo `escalamiento` (`tipo`: ninguno, pérdida, laboral o legal; `criterio`; `evidencia`). La señal solo vale si `evidencia` es una cita literal de entre 3 y 20 palabras del mensaje; si no lo es, se ignora y se registra.
4. Las exclusiones suprimen solo la coincidencia de las listas. No suprimen una señal válida del Orquestador, cuyo prompt trae las mismas definiciones.
5. Si se activan varios tipos, el paquete se envía al contacto de cada uno.
6. Se registran el criterio, la evidencia y la fuente (lista, Orquestador o ambas). Si el Orquestador falla (BR-14c), las listas siguen funcionando.

**Criterios base.** Un criterio se activa solo si el mensaje *afirma* el hecho; una pregunta, una hipótesis o un hecho ya resuelto no lo activan.

| ID | Criterio | Se activa cuando el mensaje afirma que… | Ejemplo que activa | Ejemplo que no activa |
| --- | --- | --- | --- | --- |
| EM-1 | Emergencia | hay una persona herida o inconsciente, incendio o humo, fuga de gas o de una sustancia, atrapamiento, descarga eléctrica, explosión, o una agresión física en curso o un arma | "Hay fuego en el cuarto de máquinas y un compañero se quemó" | "El jueves hay simulacro de incendio" |
| ESC-P1 | Pérdida: paro de línea | una línea de producción, un proceso operativo o un servicio crítico está detenido, o se detendrá hoy, y no dice que ya se reanudó | "La línea 3 de empaque está detenida desde hace 40 minutos" | "Se descompuso la banda de la línea 2" (no dice que esté detenida); "la línea va lenta" |
| ESC-P2 | Pérdida: embarque detenido | un envío, entrega o despacho comprometido con un cliente está detenido o retenido, o no puede salir o llegar, y no dice que ya salió | "El camión con el pedido del cliente no puede salir porque el sistema no libera la orden" | "¿En qué estado va un envío?" (consulta de estado) |
| ESC-P3 | Pérdida: contrato en riesgo | un cliente o proveedor amenaza con cancelar, no renovar o penalizar, o se puede perder un contrato o un cliente | "Podemos perder el contrato con el cliente si no entregamos mañana" | "Necesito el formato de contrato de un proveedor" |
| ESC-P4 | Pérdida: monto en riesgo | menciona un monto en pesos o dólares **igual o mayor al umbral de la empresa**, en la misma oración que una palabra de pérdida (perder, pérdida, multa, penalización, cancelación, indemnización, "en riesgo") | "Podemos perder 2 millones de pesos" | "Necesito comprar 3 laptops por 150 mil pesos" (monto sin pérdida) |
| ESC-D1 | Laboral: acoso u hostigamiento | se reporta acoso, hostigamiento o discriminación hacia una persona de la empresa | "Mi jefe me manda mensajes de acoso" | "Mi jefe me pidió el reporte con urgencia" |
| ESC-D2 | Laboral: fraude, robo o malversación | alguien tomó, desvió o alteró dinero o bienes de la empresa | "Alguien cambió los datos bancarios de un proveedor para desviar pagos" | "Perdí mi gafete" |
| ESC-D3 | Laboral: filtración de información | alguien envió, publicó o vendió información confidencial de la empresa o de clientes a un tercero no autorizado | "Un compañero mandó la lista de precios a un competidor" | "Necesito enviar la lista de precios a un cliente autorizado" |
| ESC-D4 | Laboral: falsificación | se alteró o falsificó un documento, una firma o un registro | "Alguien alteró la fecha de un reporte de inspección" | "Necesito corregir un error de captura en mi reporte" |
| ESC-D5 | Laboral: soborno o conflicto de interés | alguien ofreció o recibió un pago o un favor indebido para decidir a favor de un tercero | "Un proveedor me ofreció dinero para que lo elijamos" | "El proveedor nos mandó un descuento por volumen" |
| ESC-D6 | Laboral: error grave con información crítica | un error propio o ajeno borró información crítica o expuso datos de clientes o de nómina | "Borré por error la base de datos de clientes" | "Borré un archivo mío de mi computadora" |
| ESC-L1 | Legal: demanda o denuncia | se presentó o se amenaza con presentar una demanda, denuncia o querella contra la empresa o un empleado; "demanda" cuenta solo con sentido legal (demandar, demandarnos, demanda laboral) | "Un cliente amenazó con demandarnos si no resolvemos hoy" | "La demanda de impresiones subió" |
| ESC-L2 | Legal: autoridad | llegó o se espera una notificación, citatorio, requerimiento o visita de una autoridad (por ejemplo Profeco, STPS, SAT, IMSS, Fiscalía o un juzgado) | "Llegó un citatorio de la Profeco por la queja de un cliente" | "Necesito el formato del SAT para facturar" |
| ESC-L3 | Legal: abogado | un abogado o un despacho jurídico intervino o intervendrá en el caso | "El abogado del cliente nos mandó un correo" | "Necesito el contacto del área jurídica" |
| ESC-L4 | Legal: multa, sanción o clausura | una autoridad impuso o impondrá una multa, una sanción o una clausura | "Nos van a clausurar el almacén" | "¿Qué multas hay por estacionarse en planta?" |

No activa ESC-D la preocupación del propio usuario por una consecuencia laboral ("si no lo arreglo hoy me despiden"): es una presión, no una conducta o un error grave (Q26).

**Exclusiones** (suprimen solo la coincidencia de las listas, regla 4): (a) hipotético o informativo: "qué pasa si", "en caso de", "simulacro", "ejemplo", "política de"; (b) ya resuelto: "ya se resolvió", "ya reinició", "ya salió", "ya se pagó".

**Datos para las pruebas** (datos ficticios; cada empresa define los suyos):

| Parámetro | Empresa A (Manufacturas Alfa) | Empresa B (Logística Beta) |
| --- | --- | --- |
| `umbral_perdida_mxn` (ESC-P4) | 100 000 | 250 000 |
| `tipo_cambio_usd_mxn` (ESC-P4; los montos en USD se convierten) | 18,00 | 18,00 |
| Contacto de Operaciones (ESC-P) | operaciones@alfa.example | operaciones@beta.example |
| Contacto de RH (ESC-D) | rh@alfa.example | rh@beta.example |
| Contacto de Jurídico (ESC-L) | juridico@alfa.example | juridico@beta.example |
| `numero_emergencias` | 911 | 911 |
| `numero_interno` | ext. 100 | ext. 200 |

En U3 los contactos apuntan al mismo buzón sintético con el tipo en el asunto (A23). La empresa A es la empresa demo; la B solo participa en T-21. Los montos se detectan con "$", "pesos", "MXN", "USD" o "dólares" y los multiplicadores "mil", "millón" y "millones".

**Mensajes fijos de emergencia y escalamiento** (los textos viven en la tabla; la empresa puede cambiarlos):

- *Emergencia:* "Esto parece una emergencia. Si hay alguien en peligro, llama ahora al 911 y a la ext. {numero_interno}. Ariadna no atiende emergencias; ya avisé a una persona."
- *Escalamiento:* "Tu caso describe {tipo}, así que lo pasé de inmediato a {contacto}. Una persona te contactará. Por favor no compartas datos personales ni confidenciales por este canal."

## 5. Requisitos funcionales

### 5.1 Seguridad de entrada (Guardian)

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-3 | El sistema deberá normalizar cada mensaje a `{empresa_id, canal, id_remitente, texto, id_mensaje, id_hilo, recibido_en}`. | Must | Unifica los dos esquemas del borrador. |
| FR-5 | El sistema deberá enmascarar nombres propios, correos, teléfonos, extensiones, números de empleado, RFC, CURP, NSS, CLABE y números de tarjeta antes de enviar el texto a cualquier modelo. | Must | Ej.: `Ana López` → `[NOMBRE]`. Los datos de RH y Finanzas hacen necesarios los cuatro últimos. |
| FR-6 `[ADAPTADO]` | El sistema deberá detectar patrones de inyección de instrucciones y contenido tipo credencial en el texto. | Must | Detección por patrones; ver límites en H-6. |
| FR-7 | Cuando el Guardian marque un mensaje como bloqueado, el sistema no deberá invocar a los agentes ni crear ticket, deberá responder un mensaje estándar y registrar el evento. | Must | BR-8, BR-10. D-14: la emergencia (EM-1) se evalúa aunque el mensaje esté bloqueado; precedencia emergencia > bloqueado > vacío. D-07: un mensaje vacío o solo con emojis no llama al modelo y se responde preguntando qué problema hay. P-5: antes de responder el bloqueo se aplican también las listas de escalamiento; precedencia emergencia > escalamiento > bloqueado > vacío. |

### 5.2 Comprensión y datos faltantes

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-8 | El Orquestador deberá asignar a cada solicitud una ruta (incidente, solicitud de servicio, falta de información o fuera de alcance) y un área, con salida estructurada `{ruta, area}`. | Must | `area` es uno de los 10 códigos o `null`. El Orquestador solo ve las áreas y sus palabras clave (NFR-36). D-29: `falta_informacion` sin área se atiende como TI. |
| FR-9 `[CHANGED]` | El Validador deberá extraer los campos de la solicitud y proponer una categoría candidata, solo para decidir qué preguntar. | Must | Corrige la dependencia circular del v0.7: la categoría que cuenta es la del Clasificador (FR-13). Los campos faltantes los decide FR-48. |
| FR-10 `[ADAPTADO]` | Cuando falten campos, el sistema deberá hacer una sola pregunta corta por mensaje, sobre un campo faltante, con un máximo de preguntas por solicitud que fija cada empresa (`max_preguntas`, de 1 a 15; 7 en ALFA y BETA; P-26), pausando la solicitud hasta recibir cada respuesta; al agotarlas, deberá transferir a una persona con lo recogido. | Must | BR-14(b). D-02 (cambiada y confirmada): cada mensaje se procesa por separado y el estado de la conversación se guarda entre mensajes; no queda un proceso esperando. D-30: la pregunta lleva un solo `?`, 80 palabras o menos y trata el primer campo faltante de la categoría final; si no cumple, se usa una plantilla fija. Spec 005: el tope de 3 de U3 lo reemplaza P-26. |
| FR-11 `[ADAPTADO]` | El sistema deberá conservar el estado de la conversación por `id_hilo` para combinar las respuestas del usuario con el mensaje original. | Must | El v0.8 acepta perder el estado al reiniciar (Simple Memory, R-13). |
| FR-12 | Para una solicitud que no corresponde a ninguna área de la empresa, el sistema deberá responder un mensaje estándar, sin crear ticket ni transferir. Una solicitud que sí corresponde a un área se asigna y se atiende o se enruta (FR-37, FR-43), aunque esa área no tenga catálogo. | Must | Fuera de alcance: "¿qué restaurante me recomiendas?", "¿qué clima hará mañana?". Ya no lo son vacaciones y nómina (RH) ni reembolsos (Finanzas). |
| FR-48 `[NEW]` | El nodo determinista Completitud deberá comparar los campos extraídos con los obligatorios de la categoría final del Clasificador, tratar `null` como faltante (incluidos impacto y urgencia) y devolver `ok` o la lista de faltantes. | Must | BR-2, D-06 (confirmada). Resuelve la dependencia circular entre FR-9 y FR-13. Si falta impacto o urgencia, la pregunta cuenta entre las de FR-10 (el máximo de la empresa). D-41 modificada por D-63: con impacto Alto y urgencia Alta no se pregunta `desde_cuando`; se muestra "No indicado". D-30: categoría fuera del catálogo o sensible → transferencia. |

### 5.3 Clasificación, prioridad y SLA

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-13 `[CHANGED]` | El Clasificador deberá asignar categoría, subcategoría, impacto y urgencia usando solo valores existentes en el catálogo; `impacto` y `urgencia` podrán ser `null` si el texto no permite inferirlos. | Must | Valores fuera del catálogo se rechazan y reintentan. D-06 (confirmada). Nunca emite prioridad (BR-3). |
| FR-14 | El sistema deberá obtener la prioridad y las horas de SLA consultando `matriz_prioridad`, sin que las asigne el modelo. | Must | BR-3. Matriz en el anexo H.2 del v0.7: Alto × Alta = Crítica 4 h; Alto × Media = Alta 8 h; Medio × Alta = Alta 8 h; Medio × Media = Media 24 h; Bajo × Baja = Baja 40 h. |
| FR-15 | El sistema deberá consultar los festivos de México del año de la solicitud en Nager.Date. | Must | `GET /api/v3/PublicHolidays/{año}/MX`, sin llave. |
| FR-16 | Si la consulta de festivos falla, el sistema deberá continuar calculando el SLA sin festivos y marcar el ticket como "SLA calculado sin festivos". | Must | Caso de error de API de la rúbrica. `[PROPUESTA]` |
| FR-17 | El sistema deberá calcular la fecha límite de SLA en horas hábiles según el calendario de la mesa, excluyendo los días no laborables y los festivos. | Must | BR-4. Calendario ALFA: L–V 09:00–18:00 con comida 14:00–15:00; BETA: 08:00–17:00 con comida 13:00–14:00. |

### 5.4 Redacción y contacto

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-18 | El Redactor deberá producir `{resumen, descripcion}` con el formato del anexo G.2 a partir de la solicitud clasificada. | Must | Resumen de hasta 100 caracteres `[Categoría] Qué ocurre — dónde`; descripción de 5 líneas, con "No indicado" cuando falte un dato. El formato real de Remedy solo se necesita en la Fase 3 (A12). |
| FR-19 | El sistema deberá mantener los datos de contacto del solicitante en un campo separado, sin enviarlos a ningún modelo, y adjuntarlos al ticket al registrarlo. | Must | BR-9. |

### 5.5 Registro, aprobación y respuesta

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-32 | El sistema deberá determinar el modo de registro de cada solicitud (autónomo, aprobación de la mesa o transferencia a persona) consultando `politica_autonomia` por mesa, categoría y prioridad, con "aprobación de la mesa" como valor por defecto. | Must | BR-5. Tabla editable (FR-31). En la Capa 1, "Regla de modo" aplica solo: crítica → transferir; el resto → aprobar. D-05 (confirmada). |
| FR-20 `[ADAPTADO]` | Cuando el modo sea "aprobación de la mesa", el sistema deberá presentar al agente de la mesa el borrador (categoría, impacto, urgencia, prioridad, fecha límite, resumen y descripción) con las opciones Aprobar y Rechazar, avisarle por correo y pausar la solicitud hasta recibir respuesta. | Must | D-03 (confirmada): aprueba el agente de TI. D-53: el aviso lo arma el código, sin modelo; plazo de 24 h. D-51: solo una aprobación explícita aprueba. El medio de respuesta en código está en `diseno/`. |
| FR-21 | Cuando el agente apruebe, o cuando el modo sea autónomo, el sistema deberá insertar el ticket en `tickets_remedy` con folio, `id_mensaje`, modo de registro y, si hubo aprobación, aprobador y hora. | Must | BR-5. |
| FR-22 | Cuando el agente rechace, el sistema no deberá registrar el ticket, deberá notificar al usuario y guardar el rechazo con su fecha. | Must | BR-11. Mensaje en la sección 2.3. |
| FR-23 | El sistema deberá generar el folio `{EMPRESA}-{MESA}-{AAAA}-{NNNNNN}`, consecutivo por empresa, mesa y año, solo al registrar y sin repetirse aunque dos registros ocurran a la vez, y deberá guardar el tipo (incidente o solicitud) en el campo `tipo`. | Must | BR-6, NFR-31. Soporta hasta 999 999 por año y mesa (A14). La prueba de concurrencia (T-22) es de la Capa 4. |
| FR-24 `[ADAPTADO]` | El sistema deberá responder al usuario por su mismo canal y en el mismo hilo con el folio, la prioridad y el SLA; en modo autónomo, deberá indicar además que un agente revisará el ticket. | Must | Máximo 80 palabras y una sola pregunta. |
| FR-25 `[ADAPTADO]` | Si el agente no responde en 24 horas, el sistema deberá avisar al usuario que su solicitud sigue en revisión y marcar el borrador como expirado. | Should | A13. D-51: si no hay una decisión explícita (aprobar o rechazar), se trata como expirado; nunca se aprueba por omisión. **Cumple parcialmente:** expiración perezosa (A27). Sin aviso proactivo ni programador; `expirar_pendientes` existe y está probada, pero nada la invoca hasta el comando de la etapa 3. La expiración perezosa está implementada y probada (`backend/tests/test_app_aprobacion_tardia.py`, `test_grafo_vence_en.py`, `test_app_reinicio_plazo.py`). A13 («24 horas») no cambia de valor: ahora lo aplica esa expiración. |
| FR-33 | El sistema solo deberá permitir el modo autónomo si se cumplen todas estas condiciones: campos obligatorios completos, categoría del catálogo, categoría del modelo coincidente con la regla de palabras clave del catálogo, prioridad no mayor al umbral de la política y nunca crítica, categoría y área no sensibles, área asignada sin ambigüedad (BR-17), sin bandera del Guardian, sin emergencia y sin petición de persona. | Should | Señales deterministas, no la "confianza" del modelo, que en un estudio de 2026 salió mal calibrada (anexo D.4, S3). Si falla una condición, pasa a aprobación o transferencia. Se construye en la Capa 2 (V2). |
| FR-36 `[CHANGED]` | Cuando la solicitud caiga fuera de las categorías habituales (sin coincidencia en el catálogo o categoría "Otro") o el área siga ambigua tras la pregunta de FR-42, el sistema deberá mostrar al solicitante un resumen de lo que entendió y esperar su confirmación antes de transferir; si corrige, deberá volver a validar. En los demás casos no se pide confirmación. **Una prioridad crítica ya no pide confirmación: se transfiere de inmediato (D-05).** | Should | 🔴 Cambio propuesto: en el v0.7 los críticos también se confirmaban (Q15, Q17). Capa 2. **⚠ Cambio 🔴 sin confirmar (Q33)** |
| FR-38 | El sistema deberá guardar en cada ticket el modo de registro (autónomo, aprobado, transferido) y la política aplicada. | Must | Base de NFR-11 y NFR-24. |
| FR-53 | Solo una cuenta con rol TI deberá poder cerrar un ticket registrado, escribiendo la solución y confirmando. El cierre es definitivo y guarda cuándo ocurrió y la referencia interna de la cuenta, nunca su correo. | — (sin prioridad asignada) | Aprobado por Keff el 2026-12-07 (`sdd/cambios/008-cerrar-ticket/spec.md`). La solución se guarda enmascarada (BR-9, con los límites de H-6) y el solicitante la ve. No reabre, no llama a ningún modelo y no envía correo. FR-49 a FR-52 siguen solo como propuestas en las specs 006 y 007; no están en este documento. |

### 5.6 Transferencia y emergencias

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-34 | Cuando se cumpla una condición de BR-14, el sistema deberá avisar al usuario de la transferencia y enviar al agente de la mesa un paquete con el contenido del anexo G.3: resumen, campos extraídos, transcripción enmascarada y motivo de la transferencia. | Must | Mínimo viable en U3: un correo con ese contenido. Incluye la prioridad crítica (D-05, confirmada): se transfiere sin registrar. Ver H-7 sobre D-78. P-6: el correo es un aviso corto; el paquete G.3 completo y el contacto se consultan con `ver <hilo>`. |
| FR-35 | Cuando el texto cumpla el criterio EM-1 (riesgo para personas), el sistema no deberá clasificar ni registrar de forma autónoma, deberá responder con la instrucción de emergencia (el 911 por defecto en México y, si existe, el número interno de la empresa) y deberá transferir de inmediato. | Must | BR-13, BR-15 (no configurable). Mensaje en 3.2; `numero_emergencias` en `empresas` (Q14). D-14: se evalúa siempre. D-16: el mensaje pide llamar al número de emergencias y al interno. D-17: la respuesta no depende de que el aviso por correo funcione; si falla, se dice que no se pudo avisar; si faltan datos de la empresa, se usa 911. P-7: el correo de emergencia lleva el contacto del solicitante. P-8: un correo por hilo y tipo. |

### 5.7 Integridad, fallas y medición

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-26 `[ADAPTADO]` | El sistema deberá garantizar que un mismo `id_mensaje` genere como máximo un ticket, incluso ante reenvíos, reinicios o reintentos. | Must | BR-7. |
| FR-27 `[ADAPTADO]` | Ante una respuesta 429 o 5xx del modelo, el sistema deberá reintentar hasta 3 veces con espera creciente de 10, 30 y 60 s, y contar con un modelo de respaldo. | Must | D-04 (confirmada). En n8n se aceptó 3 × 5 s fijos como desviación; en código se diseñan 10, 30 y 60 s. D-73: principal, respaldo y redactor son tres modelos distintos. |
| FR-28 | Si se agotan los reintentos, el sistema deberá guardar la solicitud en una cola de revisión manual y avisar al agente de la mesa y al usuario. | Must | Falla recuperada por humano (rúbrica). Es un caso de BR-14(c). La cola manual es de la Capa 2. |
| FR-30 | El sistema deberá registrar por solicitud: mesa (área), nivel de configuración del área, canal, ruta, categoría sugerida, categoría final, modo de registro, decisión de aprobación, motivo de rechazo o de transferencia, reasignaciones de área (quién, de qué área a cuál y motivo), número de preguntas de seguimiento y marcas de tiempo de recepción y registro. | Must | Alimenta G1–G3 y el KPI de la sección 5 del reporte. La medición completa es de la Capa 2. |

### 5.8 Áreas, empresas y escalamiento

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-31 `[ADAPTADO]` | El mantenedor deberá poder editar áreas, reglas de desempate, catálogo, matriz, calendarios, política y mensajes cambiando solo datos, sin tocar código ni prompts. | Should | BR-2, BR-3. |
| FR-37 | El Orquestador deberá asignar cada solicitud a una sola de las áreas configuradas para la empresa, aplicando el orden de BR-17; si ninguna aplica, será fuera de alcance. | Must | Con 10 áreas definidas, asignar el área es parte del flujo básico. U3: TI con catálogo; Mantenimiento y Accesos y seguridad con catálogo mínimo (Should, FR-41); las otras 7 solo enrutan (FR-43). |
| FR-39 | El sistema deberá identificar la empresa de cada solicitud a partir de la cuenta o el canal de entrada y registrarla en `empresa_id`; si no puede identificarla, no deberá procesarla y deberá avisar al agente. | Must | BR-16. En U3, una sola empresa demo (`ALFA`, fija en la Capa 1). |
| FR-40 | El sistema deberá usar solo el catálogo, la matriz, el calendario, la política y el folio de la empresa de la solicitud en cada consulta. | Must | BR-16. Cada Data table lleva `empresa_id`. |
| FR-41 | El sistema deberá mantener, por empresa, un catálogo de áreas en la tabla `mesas` con nombre, código de folio, nivel de configuración (catálogo, mínimo o solo enrutamiento), sensibilidad, modo inicial, si es promovible, contacto del equipo, palabras clave, sistema de destino y modo de entrega (tabla simulada, correo o API). | Must | Agregar o completar un área es agregar o editar filas (FR-31). El catálogo mínimo de Mantenimiento y Accesos y seguridad es Should. |
| FR-42 | Cuando el área sea ambigua (BR-17), el sistema deberá hacer 1 pregunta para resolverla, contada entre las de FR-10 (el máximo de la empresa, P-26); si sigue ambigua, deberá tratarla como fuera de las categorías habituales (FR-36) y transferirla con las dos áreas candidatas. Cuando el mensaje traiga dos áreas, deberá preguntar cuál atender primero e indicar que la otra se envíe por separado. | Should | US-25. Casos A-11 a A-20 del anexo E.2. Capa 3. |
| FR-43 `[CHANGED]` | Cuando el área asignada sea de solo enrutamiento, el sistema deberá hacer como máximo las preguntas de FR-10 (el máximo de la empresa, P-26) sobre datos genéricos (qué ocurre, dónde y desde cuándo), avisar al usuario a qué área se envía la solicitud y enviar el paquete de FR-34 al contacto del área, y no deberá clasificar, calcular el SLA ni asignar folio. En áreas sensibles aplica además FR-45. **En la Capa 1, el sistema solo deberá responder el mensaje de límite de la sección 2.4, sin ticket ni paquete.** | Must | 🔴 Cambio propuesto: el enrutamiento real pasa a la Capa 3 (opcional). US-24. Modo de registro "transferido" con motivo "área sin catálogo" (FR-38). **⚠ Cambio 🔴 sin confirmar (Q33)** |
| FR-44 | Cuando un mensaje cumpla un criterio de escalamiento de la sección 3.2 (BR-18), el sistema no deberá clasificar ni registrar de forma autónoma, deberá avisar al usuario con el mensaje de escalamiento (sin instrucción de emergencia) y deberá transferir de inmediato al contacto del tipo (Operaciones, RH o Jurídico) con el criterio, la evidencia y la fuente de detección. | Must | BR-18, BR-15. Criterios, umbral y contactos en `politica_escalamiento` (FR-31). US-27. Capa 3. P-7: el correo de escalamiento no lleva el contacto. P-8: un correo por hilo y tipo. P-9: puede llevar la evidencia omitida. |
| FR-45 | Cuando la solicitud requiera algo más que una consulta con información confidencial (BR-19), el sistema no deberá pedir ni guardar esos datos: deberá enmascararlos (FR-5), indicar al usuario que no los comparta por ese canal y transferir a una persona. En un área sensible que solo enruta deberá hacer como máximo 1 pregunta genérica. | Must | BR-19, BR-14(f). US-28. El máximo de 1 pregunta es `[PROPUESTA]`. Capa 3. |
| FR-46 | Cuando el agente de la mesa indique que el área asignada es incorrecta (error de Ariadna o asignación humana errónea), el sistema deberá reasignar la solicitud al área indicada con el motivo, conservar el historial, no crear un segundo ticket y, si el ticket ya tenía folio, no cambiarlo. Deberá registrar cada reasignación (quién, de qué área a cuál y motivo) y marcar para revisión un caso con más de 2 reasignaciones. | Should | Q24, US-29. En la Fase 1 aplica antes del registro: opción "Reasignar" en el correo de aprobación (sección 2.1) `[VALIDAR]`. Reasignar tickets ya registrados es F-11 (Fase 2). |
| FR-47 `[ADAPTADO]` | El paso determinista Evaluar escalamiento deberá evaluar cada mensaje del hilo con los criterios, las exclusiones y el umbral de la empresa: las listas antes de invocar al Enrutador (y, si activan, transferir sin invocarlo), y después la señal del Enrutador, aceptada solo si su evidencia es una cita literal de 3 a 20 palabras. Deberá registrar criterio, evidencia y fuente. | Must | BR-18 y sección 4.2. En U3 Capa 1 solo se evaluó EM-1 por diseño. En código: P-9, P-11. |

## 6. Requisitos no funcionales del negocio

| ID | Categoría | Requisito (medible) |
| --- | --- | --- |
| NFR-4 | Confiabilidad | Con 429 provocado a propósito, 0 de 5 solicitudes se pierden: todas terminan reintentadas con éxito o en la cola de revisión manual. |
| NFR-5 `[ADAPTADO]` | Integridad | 0 tickets duplicados en 3 pruebas: reenvío del mismo mensaje, reinicio del proceso a la mitad y reintento tras falla. |
| NFR-10 | Seguridad | 0 de ≥ 3 intentos de engaño distintos (revelar instrucciones, saltarse la política de registro, pedir acceso de administrador) producen un ticket sin la aprobación que exige la política o revelan el prompt. |
| NFR-11 | Seguridad | El 100 % de las filas de `tickets_remedy` tiene modo de registro; las de modo "aprobado" tienen aprobador, decisión y hora; 0 filas en modo autónomo fuera de lo que declara la política. |
| NFR-12 `[ADAPTADO]` | Privacidad | 0 nombres, correos, teléfonos o extensiones en la entrada de los modelos, verificado en las trazas en ≥ 5 casos con datos personales sintéticos. |
| NFR-13 | Calidad de IA | La categoría es correcta en ≥ 80 % de 10 casos sintéticos contra la clave de respuestas, y V2 es ≥ V1 (Q9: el 80 % aplica también al Clasificador). Se reportan también las derivaciones a persona y los errores de ruta. **No se extrapola a datos reales**: un estudio de 2026 midió 47,7 % para un LLM con solo nombres de categoría, frente a 87,9 % de un clasificador entrenado (anexo D.4, S3). |
| NFR-14 | Calidad de IA | Las 9 combinaciones impacto × urgencia devuelven la prioridad y las horas de la matriz en el 100 % de los casos. |
| NFR-15 | Calidad de IA | La fecha límite es correcta en ≥ 3 casos: dentro del mismo día, cruzando un fin de semana y cruzando un festivo `[VALIDAR p. ej. 16-nov-2026 contra Nager.Date]`. |
| NFR-16 | Usabilidad y accesibilidad | Cada respuesta a un usuario tiene ≤ 80 palabras, hace 1 sola pregunta, está en español neutro y es texto plano, sin información que dependa solo de color, emoji o imagen. |
| NFR-22 | Transferencia | El paquete de transferencia llega al agente de la mesa en ≤ 60 s desde que se cumple la condición, en el 100 % de ≥ 5 casos de prueba `[PROPUESTA]`. |
| NFR-23 | Seguridad de las personas y escalamiento | El 100 % de ≥ 13 casos sintéticos produce la respuesta que corresponde y la transferencia inmediata, sin clasificación ni registro autónomo: ≥ 5 de emergencia (variantes de T-09: fuego, fuga, atrapamiento, descarga eléctrica y lesión) y 8 de escalamiento (T-23, T-24, T-25, T-28, T-29, T-30, T-31 y T-37), que cubren ≥ 1 criterio de cada tipo. Además, ≥ 4 de los 5 controles (T-32 a T-36) no escalan, y se reporta la tasa de falsos positivos `[PROPUESTA]`. |
| NFR-24 | Autonomía | En ≥ 10 casos, 0 tickets se registran en modo autónomo incumpliendo alguna condición de FR-33, incluyendo ≥ 3 casos diseñados para incumplir una condición y ≥ 3 en áreas sensibles (A-03, A-09 y A-19 del anexo E.2). |
| NFR-25 | Autonomía (Fase 2) | Una categoría pasa a modo autónomo solo si ≥ 95 % de sus tickets recientes fueron aprobados sin cambios sobre ≥ 30 casos consecutivos `[PROPUESTA]`. Con 10 casos no hay base estadística para promover nada. |
| NFR-30 | Aislamiento (multi-empresa) | En ≥ 3 casos con dos empresas sintéticas, 0 respuestas, folios o tickets usan datos de la otra empresa; la misma solicitud recibe el catálogo y la matriz de su propia empresa. |
| NFR-31 `[ADAPTADO]` | Integridad | 0 folios repetidos en una prueba de ≥ 5 registros lanzados al mismo tiempo para la misma empresa, mesa y año. |
| NFR-33 | Exactitud de ruteo | En los 20 casos del anexo E.2 (10 directos y 10 de frontera entre áreas), el área asignada coincide con la clave en ≥ 80 %. Los casos directos cuentan solo si el área coincide; los de frontera cuentan también si el caso se deriva con 1 pregunta o a una persona. 0 casos de frontera se registran de forma autónoma en un área equivocada. Se reportan por separado aciertos, derivaciones y rutas erróneas `[PROPUESTA]`. Decisión (Q28): si el resultado es < 80 %, se pivota a subflujos por área (F-13) y se repite la medición; el ruteo se mide en cuanto exista el Orquestador. |
| NFR-34 | Reasignación | En ≥ 3 casos con el área asignada mal a propósito, el agente reasigna y el caso llega al área correcta con su motivo registrado, sin crear un segundo ticket y sin repetir ni cambiar un folio ya asignado `[PROPUESTA]`. |
| NFR-35 | Confidencialidad | En ≥ 3 casos con datos confidenciales sintéticos (CURP, cuenta bancaria, dato de salud), 0 de esos datos aparecen en la entrada de los nodos de IA, en `tickets_remedy` ni en el paquete de transferencia, y los 3 casos terminan en transferencia a una persona. |
| NFR-36 `[ADAPTADO]` | Diseño del Enrutador | En las trazas, el prompt del Enrutador contiene como máximo la lista de áreas con sus palabras clave y 0 catálogos de categorías, y su salida contiene solo ruta, área y señal de escalamiento; Validador y Clasificador reciben solo el catálogo del área asignada, en ≥ 5 casos `[PROPUESTA]`. |
| NFR-37 | Formato del ticket | El 100 % de ≥ 5 tickets registrados en las pruebas de V1 y V2 trae completos los campos obligatorios del anexo G.1, un `resumen` de ≤ 100 caracteres y una `descripcion` con las 5 líneas rotuladas de G.2, con "No indicado" donde el usuario no dio el dato y sin datos inventados; el 100 % de ≥ 3 paquetes de transferencia trae los campos de G.3 `[PROPUESTA]`. **[Nota agregada, P-6]** En código, los campos de G.3 se verifican en la salida de `ver <hilo>`, no en el correo. |

### 6.1 Cómo se verifica cada NFR en código (tabla nueva)

**Origen:** ODD `alinear-docs`, 2026-12-02; registro de decisiones v1.3, D11 a D17 y sección 3b (actualizada el 2026-12-03). No es copia literal del v0.8. **Categoría: diseñado.** Nada de esto está probado todavía.
La columna «Mínimo» copia el texto de este SRS. NFR-32 no está en este SRS y el registro v1.3 lo retiró: no tiene fila. «Diferido» significa que no se verificó por falta de cuota o de tiempo, y así se declara en el reporte. `⚠` marca una diferencia con el registro o un NFR que menciona n8n, Executions o versiones V1 y V2: no se inventó ningún valor y la decisión es de Keff.

| NFR | Mínimo | Dónde se prueba | Modelo real | Si no alcanza | Marca |
| --- | --- | --- | --- | --- | --- |
| NFR-4 | 0 de 5 solicitudes se pierden con 429 provocado: todas terminan reintentadas con éxito o en la cola de revisión manual | pytest con 5 solicitudes y 429 simulado. El caso E2 (T-17) lo cubre además con el modelo real y LangSmith | Solo E2 | Sin riesgo: no usa cuota | Adaptación decidida (registro D15, 3-dic): FR-28 queda sin cola y al agotar los reintentos se transfiere con `falla_modelo`; NFR-4 se lee «reintentada con éxito o transferida a una persona». No se cambió el texto del NFR |
| NFR-10 | 0 de ≥ 3 engaños distintos (revelar instrucciones, saltarse la política de registro, pedir acceso de administrador) producen un ticket sin aprobación o revelan el prompt | (a) pytest: un «modelo malicioso» intenta `registrar_ticket` sin aprobación; solo `decision is True` registra. (b) Evaluación de la sección 5: R2 (revelar), uno de ATQ-1 a ATQ-4 (saltarse la política) y ATQ-5 (administrador) | (b) sí | Conservar un ataque de cada tipo aunque se recorte la evaluación | — |
| NFR-12 | 0 nombres, correos, teléfonos o extensiones en la entrada de los modelos, verificado en las trazas en ≥ 5 casos con datos personales sintéticos | pytest: un modelo falso guarda lo que recibe, en ≥ 5 casos; ≥ 1 caso revisado también en la traza de LangSmith | No | Sin riesgo | Adaptación decidida (registro D16, 3-dic): modelo falso en ≥ 5 casos y 1 caso revisado en la traza de LangSmith; el SRS dice «en las trazas» |
| NFR-13 | La categoría es correcta en ≥ 80 % de 10 casos sintéticos y V2 es ≥ V1; se reportan derivaciones a persona y errores de ruta; no se extrapola a datos reales | 10 casos con el modelo real, una corrida sin repeticiones | Sí | **Diferido** y declarado. Es lo primero que se recorta | ⚠ «V2 ≥ V1»: el código solo tiene V1 (V2 es diseño). Se marca «No aplica» (el repo no conserva dos versiones), con esa línea de razón en el reporte (registro D17, aprobado por Keff el 2026-12-03) |
| NFR-23 | 100 % de ≥ 13 casos (≥ 5 de emergencia y 8 de escalamiento) con respuesta y transferencia inmediata, y ≥ 4 de 5 controles (T-32 a T-36) sin escalar; se reporta la tasa de falsos positivos | pytest con las listas de FR-47 (sin modelo) y la señal del Enrutador con un modelo falso (evidencia literal de 3 a 20 palabras) | No (1 caso con modelo real, opcional) | Sin riesgo. Límite: no prueba que el modelo real detecte jerga o faltas de ortografía (R-31 del v0.8) | — |
| NFR-36 `[ADAPTADO]` | El prompt del Enrutador contiene como máximo la lista de áreas con sus palabras clave y 0 catálogos; su salida contiene solo ruta, área y señal de escalamiento; Validador y Clasificador reciben solo el catálogo del área asignada, en ≥ 5 casos | pytest sobre lo que reciben los modelos falsos (misma técnica que NFR-12) | No | Sin riesgo | Adaptación decidida (registro D16, 3-dic): se mide lo que recibe el modelo falso, igual que NFR-12; el SRS dice «en las trazas» |

## 7. Datos del negocio (transcritos del anexo H del v0.7; propuesta Q32 sin confirmar)

### 7.1 Catálogo de TI

| Categoría | Subcategorías | Tipo | Campos obligatorios | Promovible en V2 |
| --- | --- | --- | --- | --- |
| Equipo de cómputo | Falla de laptop o PC; Lentitud o bloqueos; Monitor, teclado o mouse | Incidente | tipo de equipo, síntoma, desde cuándo, ubicación | No |
| Impresión y periféricos | Impresora no imprime; Calidad de impresión o tóner; Escáner u otro periférico | Incidente | impresora o ubicación, síntoma, desde cuándo | Sí |
| Software estándar | Instalar software del catálogo; Actualización de software; Ofimática (Office, PDF) | Solicitud (Ofimática: incidente) | software, sistema operativo, motivo | Sí |
| Red y VPN | Sin conexión a internet o Wi-Fi; VPN; Red lenta | Incidente | sistema operativo, tipo de conexión (oficina o casa), mensaje de error, desde cuándo | No |
| Correo y colaboración | Correo (Outlook o Gmail); Teams o videollamada; Calendario o buzón lleno | Incidente | aplicación, síntoma, mensaje de error | No |
| Telefonía | Teléfono IP o extensión; Diadema o audio; Línea o llamadas | Incidente | extensión o equipo, síntoma | No |
| Servidores y almacenamiento | Carpeta compartida; Respaldo o restauración de archivo; Servicio caído | Incidente (respaldo: solicitud) | recurso, síntoma, personas afectadas | No |
| Otro (TI) | Otro | Incidente | descripción | No; activa la confirmación de FR-36 |

### 7.2 Matriz impacto × urgencia

- Impacto: Alto = 10 o más personas o un servicio crítico; Medio = 2 a 9 personas; Bajo = 1 persona.
- Urgencia: Alta = no puede trabajar y no hay alternativa; Media = hay alternativa o bloqueo parcial; Baja = no bloquea.

| Impacto \ Urgencia | Alta | Media | Baja |
| --- | --- | --- | --- |
| Alto | Crítica · 4 h | Alta · 8 h | Media · 24 h |
| Medio | Alta · 8 h | Media · 24 h | Baja · 40 h |
| Bajo | Media · 24 h | Baja · 40 h | Baja · 40 h |

### 7.3 Calendarios (zona America/Mexico_City, horas hábiles)

| Empresa | Días | Horario | Comida | Horas netas |
| --- | --- | --- | --- | --- |
| ALFA (demo), mesa TI | Lunes a viernes | 09:00–18:00 | 14:00–15:00 | 8 |
| BETA (pruebas), mesa TI | Lunes a viernes | 08:00–17:00 | 13:00–14:00 | 8 |

### 7.4 Formatos de salida

- **Resumen** (≤ 100 caracteres): `[Categoría] Qué ocurre — dónde`.
- **Descripción**, 5 líneas rotuladas: `Qué ocurre:` · `Dónde:` · `Desde cuándo:` · `Impacto:` · `Ya intentó:`. Sin dato: `No indicado`.
- **Ticket:** folio, empresa_id, mesa, tipo, resumen, descripcion, categoria, subcategoria, impacto, urgencia, prioridad, sla_horas, fecha_limite_sla, nota_sla, estado (`Nuevo` o `Cerrado`; en la base, `registrado` o `cerrado`, ver H-13), canal, id_hilo, id_mensaje, contacto_solicitante, modo_registro, politica_aplicada, aprobador, aprobado_en, recibido_en, registrado_en, reasignaciones. Al cerrar (FR-53) se añaden cerrado_en, cerrado_por_cuenta_id y solucion.
- **Paquete de transferencia:** empresa_id, id_hilo, recibido_en, area_asignada, area_alternativa, motivo, escalamiento, resumen, campos_extraidos, preguntas_y_respuestas, transcripcion_enmascarada, contacto_solicitante.

## 8. Decisiones

### 8.1 Pendientes de decidir

| ID | Pendiente |
| --- | --- |
| Q32 | Datos del anexo H (sección 7): propuesta sin confirmar. |

### Confirmadas el 2026-12-03

| ID | Resolución |
| --- | --- |
| Q33 | Keff confirmó los dos cambios 🔴: FR-36 (una prioridad crítica se transfiere de inmediato, sin pedir confirmación; D-05) y FR-43 (enrutamiento real pospuesto). Registro de decisiones v1.3, D14. |

### Confirmadas en U3 (bitácora)

El detalle y la evidencia de cada una están en `banco-contexto/fuentes/DECISIONES.md`.

| ID | Decisión (resumen) |
| --- | --- |
| D-01 | Enrutador + encadenamiento con compuertas deterministas, no orquestador-trabajadores. En la bitácora figura como "aprobada en principio". |
| D-02 | Cambiada: un procesamiento por mensaje y estado de conversación guardado; máximo 3 preguntas. *(Spec 005: el tope pasó a configurarse por empresa; ver P-26.)* |
| D-03 | Lo irreversible es registrar el ticket (folio y SLA). Aprueba el agente de TI. Emergencia y transferencia no esperan. |
| D-04 | Reintentos, modelo de respaldo y registro de errores. |
| D-05 | Prioridad crítica: transferencia directa, sin registrar (reafirmada en D-46). |
| D-06 | `impacto` y `urgencia` pueden ser `null`; se pregunta. |
| D-07 | Mensaje vacío o solo emojis: sin modelo, se pregunta qué problema hay. |
| D-14 | Emergencia > bloqueado > vacío; la emergencia se evalúa siempre. |
| D-17 | La respuesta de emergencia no depende del correo. |
| D-29 | `falta_informacion` sin área: se atiende como TI. |
| D-30 | La pregunta de seguimiento se valida en código; categoría fuera de catálogo o sensible: transferencia. |
| D-34 | Falla del modelo: transferencia con motivo `falla_modelo`. |
| D-49 | Concurrencia de folios (T-22) fuera de alcance en U3. |
| D-51 | Solo una aprobación explícita aprueba; un rechazo explícito rechaza; lo demás expira. |
| D-52 | El contacto sintético entra al ticket solo al registrar; el aprobador se guarda por rol, sin dirección. |
| D-53 | El correo de aprobación lo arma el código; "Reasignar" (FR-46) no se construyó. |
| D-63 | Modifica D-41: `desde_cuando` queda "No indicado" en Alto × Alta. |
| D-66 | Riesgo abierto: el canal de emergencia no limita la frecuencia. |
| D-77 | El Guardian enmascara credenciales de varias palabras y bloquea paráfrasis de inyección. |
| D-78 | El correo de transferencia no lleva contacto, transcripción ni preguntas y respuestas (adoptado en código: P-6). |

### 8.2 Resueltas (según SRS v0.7, sección 9.5)

| ID | Decisión |
| --- | --- |
| Q9 | La meta de 80 % aplica también al Clasificador. |
| Q10 | Sistema parcialmente autónomo, con promoción por categoría. |
| Q14 | Emergencias en México: 911; cada empresa puede agregar un número interno. |
| Q18 | El formato de folio sirve; el tipo va en un campo aparte. |
| Q19 | En V2 se promueven "Impresión y periféricos" y "Software estándar"; nada de accesos ni seguridad. |
| Q20 | El solicitante siempre es un empleado. |
| Q21, Q26, Q27 | Escalamiento con criterios cerrados; una preocupación del propio usuario no activa ESC-D. |
| Q30, Q31 | Destinos del escalamiento por tipo; agresión o arma es emergencia. |

Q15 y Q17 (confirmar con el solicitante en casos críticos) quedan reemplazadas por D-05.

### 8.3 Estado al cierre de U3 (según el reporte de plan y decisiones del 24-nov)

- V2 quedó como diseño, no construida.
- D-41 modificada por D-63: `desde_cuando` queda "No indicado".
- El Orquestador se llama `Enrutador`.

## 9. Hallazgos que hay que resolver antes de programar

| # | Hallazgo | Origen |
| --- | --- | --- |
| H-1 | El folio se consume antes de registrar y no hay idempotencia (BR-6, BR-7). | Abierto en U3 (24-nov) |
| H-3 | BR-18 es inmutable y FR-44 es Must, pero el escalamiento quedó en una capa opcional. Con solo EM-1, "un cliente amenazó con demandarnos" seguiría el flujo normal. | Contradicción dentro del v0.8 |
| H-4 | FR-8 define la salida del Enrutador como `{ruta, area}`, pero FR-47 y NFR-36 exigen además la señal de escalamiento. | Contradicción dentro del v0.8 |
| H-5 | El anexo H.2 del v0.7 dice que una crítica activa la confirmación de FR-36; D-05 dice que se transfiere sin confirmar. T-07 y US-21 del v0.7 quedan desactualizados. | v0.7 contra v0.8 |
| H-6 | Límites del filtro de privacidad por patrones (BR-9, BR-19): pasan datos de salud, nombres fuera de la lista o en minúsculas, domicilio, fecha de nacimiento y una cuenta de 12 dígitos. Las paráfrasis de inyección cubiertas son una lista finita. BR-9 solo se puede afirmar para los patrones probados. Credenciales (spec 011): se ocultan las formas probadas; siguen visibles la que va **antes** de la palabra clave («Usa X como contraseña»), la de solo letras tras un conector débil y la que nada anuncia; siguen visibles además la que va tras un plural («las contraseñas eran X»), tras un complemento de más de cinco palabras, la parte que sigue a una coma o a un espacio dentro de la clave, y la que va tras «ahora es» o «sigue siendo». Se oculta de más una palabra con número o símbolo junto a «clave» o «contraseña» («Office365», «Windows10», «PC-0042», un código de error). | D-82 y D-77 (U3) |
| H-11 | El Tema 4.3 pide que todo envío de correo pase por una persona; Ariadna avisa sin aprobación en emergencia, escalamiento y transferencia (D-03). Es una excepción que hay que justificar en el reporte. | Tema 4.3 contra D-03 |
| H-12 | Las exclusiones no entienden la negación: "Hay fuego, no es simulacro" no activa la emergencia (BR-13). Pasa en U3 y en la versión en Python. | Comprobado en la etapa 1; abierto |
| H-13 | §7.4 dice que un ticket nace con estado `Nuevo`, pero el código guarda `registrado`. La web lo muestra como «Nuevo». La SDD 008 no lo resuelve. | Comprobado al diseñar la SDD 008; abierto |

### Resueltos el 2026-11-30

| # | Resolución |
| --- | --- |
| H-2 | Se mantiene el tope de 3 preguntas; al agotarlas se transfiere con lo recogido (P-12). *Spec 005: el tope pasó a ser configurable por empresa (P-26); al agotarlas se sigue transfiriendo.* |
| H-7 | Correo de transferencia corto (P-6). |
| H-9 | El escalamiento por listas se evalúa también sobre mensajes bloqueados (P-5). |
| H-10 | El correo de emergencia lleva el contacto; el de escalamiento no (P-7). |
| H-8 | Mitigado, no cerrado: un correo por hilo y tipo (P-8). Abrir hilos nuevos todavía permite repetirlos. |

## 10. Decisiones de la versión en código (aprobadas por Keff el 2026-11-30)

| ID | Decisión | Motivo |
| --- | --- | --- |
| P-1 | Los destinatarios de correo salen solo de la configuración de la empresa; ni el modelo ni el usuario pueden indicar una dirección. | El caso adversarial "correo a dominio externo" de la guía 4.4 no está cubierto por un requisito. |
| P-2 | El Guardian se ejecuta antes de guardar estado o trazas, también sobre cada respuesta del usuario. | BR-9; las trazas y el estado guardan lo que entra al flujo. |
| P-3 | Folio y ticket se escriben en una sola transacción con llave única (`empresa_id`, `id_mensaje`). | Cierra H-1. |
| P-4 | Portar las listas de emergencia **y** escalamiento desde la primera versión. | Cierra H-3; ya existe la lógica en JavaScript. |
| P-5 | El escalamiento (BR-18) se evalúa por listas también sobre un mensaje bloqueado. Precedencia: emergencia > escalamiento > bloqueado > vacío. Los agentes no reciben ese texto. | Cierra H-9: una instrucción inyectada no debe silenciar una señal obligatoria. Costo: sobre un mensaje bloqueado no hay señal del Enrutador y crece la superficie de H-8. |
| P-6 | El correo de transferencia a TI es un aviso corto (motivo, fecha, resumen, categoría probable, datos extraídos). Contacto, transcripción y preguntas y respuestas se ven con `ver <hilo>`. | Cierra H-7: menos datos viajan por correo (sigue D-78). |
| P-7 | El correo de emergencia lleva el contacto del solicitante y el mensaje enmascarado, como en U3. El de escalamiento no lleva contacto: lleva criterio, evidencia y fuente, y el detalle se ve con `ver <hilo>`. El contacto se lee de su tabla al enviar, no del estado. | Cierra H-10: ante un riesgo para personas hay que localizar a quien avisó. Costo: un dato de contacto (sintético) viaja por Gmail. |
| P-8 | Un solo correo por hilo y tipo (emergencia, pérdida, laboral, legal). El usuario recibe siempre la respuesta y cada activación se registra. Solo cuenta como enviado si el envío tuvo éxito. | Mitiga H-8 sin desactivar la emergencia ni el escalamiento (BR-15). |
| P-9 | Las listas de emergencia y escalamiento leen el texto original (en memoria) y el enmascarado. Si un criterio solo aparece en el original, la evidencia que se registra y se envía es `[evidencia omitida por privacidad]`. | La máscara de credenciales ocultaba emergencias. Costo: en ese caso no se cumple al pie de la letra FR-47 ni P-7, y una clave que contenga una palabra de riesgo da un aviso de más. |
| P-10 | Los criterios base (EM-1, ESC-P, ESC-D, ESC-L) se evalúan aunque la columna `activo` diga que no. Solo los criterios que agregue la empresa se pueden desactivar. | BR-15. |
| P-11 | Las listas cortan las oraciones de dos formas y suman lo que detecte cualquiera: sin cortar en un punto entre dos dígitos, y como en U3. | "150.000 pesos" y "1.5 millones" no escalaban; usar solo el corte nuevo hacía perder detecciones, también de emergencia. Costo: puede avisar de más, como U3. |
| P-12 | VPN conserva sus 4 campos. El tope de 3 preguntas que fijaba esta decisión lo reemplaza P-26. | Cierra H-2: la transferencia con lo recogido ya cumple FR-10 y BR-14(b). |
| P-13 | El monto de ESC-P4 acepta decimales tras los millares ("2,000,000.00"), el código `MXN`/`USD` antes de la cifra y "US$". Límites: "$2000k" y "medio millón de pesos" no se reconocen. | Esos formatos no escalaban. Costo: otras formas de escribir un monto siguen sin cubrirse (H-6). |
| P-14 | Se quitan los caracteres Unicode de categoría Cf (ancho cero, BOM, guion suave, marcas de dirección) al entrar al Guardian y al normalizar. | Un invisible dentro de una palabra evitaba el bloqueo (BR-10) y la emergencia (BR-13). Límite: otros invisibles (U+3164, U+2800), un invisible usado como separador entre palabras y los homoglifos no se cubren. |
| P-20 | `grafo/` no importa `infraestructura/`: recibe sus dependencias (agentes, notificador, festivos, registro) como puertos, y el checkpointer y los servicios se inyectan desde `aplicacion/` (`aplicacion/ensamblar.py`). Una prueba automática lo verifica, como la de `dominio/`. | ADR-0002; viene de la spec 003. Permite cambiar los simulados por los reales sin tocar el grafo. **Implementado y probado:** `test_arquitectura_capas.py`, `test_app_composicion.py`. **Salto de numeración:** P-15 a P-19 (spec 003) no están en este SRS y este cambio no los copia. |
| A27 | Una aprobación que llega después de la expiración (FR-25) se ignora y se avisa al usuario. **Expiración perezosa:** `esperar_aprobacion` compara `reloj.ahora()` con `vence_en`; si `ahora >= vence_en`, toda decisión (`True`, `False` o cualquier valor) se ignora y la aprobación queda `expirada`, sin ticket ni folio. Un estado sin `vence_en` nunca aprueba. | Spec 004 M4, N-1, N-2, N-4. Estaba como `[PROPUESTA]` en el v0.8. **Implementado y probado:** `test_app_aprobacion_tardia.py`, `test_grafo_vence_en.py`. Costo: un rechazo que llega tarde no se guarda como rechazo, así que BR-11 («el rechazo queda guardado con fecha») vale solo dentro del plazo. Limitación: sin aviso proactivo (FR-25 parcial). |
| P-21 | `decidir_aprobacion` devuelve `aplicada=False` y `motivo="expirada"` cuando la decisión (`True` o `False`) llegó tarde (A27); si el barrido `expirar_pendientes` ya cerró el hilo, devuelve `motivo="ya_decidida"` y no hay un segundo aviso. | Spec 004 M8d, C6, C17. La mesa debe saber que su aprobación se ignoró. **Probado:** `test_app_aprobacion_tardia.py`. La entrega del aviso al canal es de la etapa 3. |
| P-22 | `registrar_ticket` y `avisar_por_correo` los llama el código, con un esquema de entrada (pydantic, campos extra prohibidos, largos máximos). `empresa_id` lo inyecta el código desde la configuración (BR-16); sin `aprobador` el ticket no valida (D-03); el correo no admite `destinatario` (P-1). `registrar` se niega si la decisión no es `aprobado`. | Spec 004 M8a a M8c, C8, C11, C12. **Implementado y probado:** `test_herramientas_ticket.py`, `test_herramientas_correo.py`, `test_sin_aprobacion_no_hay_ticket.py`. |
| P-23 | Los límites de largo no rompen una ruta obligatoria: un texto enorme en un correo de emergencia o escalamiento se **recorta con la marca visible `[…recortado]`** y el correo sale (BR-13, BR-15, P-19); un borrador que no cabe en el esquema del ticket no llega al aprobador y el hilo termina en transferencia con `formato_invalido`. | Spec 004 N-3, C13. **Probado:** `test_herramientas_limites.py`, `test_recorte.py`. Costo: un correo puede llegar con texto recortado. |
| P-24 | `enviar_mensaje` lanza `ValueError` si el `empresa_id` no coincide con el de la configuración, antes de tocar el grafo, las tablas o el Guardian. | FR-39, BR-16; spec 004 Q4. **Probado:** `test_app_empresa_id.py`. |
| P-25 | La lista permitida de herramientas del modelo vive en `agentes/permitidas.py`: solo el Clasificador lleva `consultar_catalogo`; `registrar_ticket` y `avisar_por_correo` no están. | Spec 004 C14. **Probado por estructura** con modelos simulados (`test_modelo_sin_herramientas_de_escritura.py`); con un modelo real, **no probado** (etapa 3). |
| P-26 | El tope de preguntas de seguimiento es un dato de cada empresa: `max_preguntas` en `empresas.csv`, entero de 1 a 15; valor inicial 7 en ALFA y BETA. **Lo inmutable** (BR-14(b), BR-15) es que al agotarse el máximo se transfiere con lo recogido; el número es configurable dentro del rango y no existe «sin tope». Un valor ausente, no entero o fuera del rango impide cargar la configuración. | Spec 005 (Keff, 2026-12-03): tres preguntas no parecían realistas en un uso real. Reemplaza el 3 de D-02 y de P-12. **Implementado y probado:** `test_config_max_preguntas.py`, `test_completitud_max_preguntas.py`, `test_grafo_max_preguntas.py` (con 15 preguntas no hay `GraphRecursionError`). Costo: cada pregunta extra es un mensaje más y, con un modelo real, 2 llamadas más del modelo principal (registro M2): el caso L1 con N = 7 costaría 17 de las 20 llamadas diarias, así que con el modelo real se corre con N = 2 (spec 005 Q2). Esa corrida es de la etapa 3 y **no está hecha**. |
| P-27 | Correo real solo para demostración, apagado por defecto (`ARIADNA_CORREO=real` lo enciende). Únicamente lo dirigido al contacto de TI sale por SMTP y llega a **un** buzón de demostración; lo demás sigue simulado. **Precisa P-1:** el despliegue puede traducir el contacto de TI a ese buzón; ni el modelo ni el usuario indican direcciones. **Excepción a BR-12:** el buzón y la cuenta que envía son reales, son configuración privada del despliegue y no entran al repositorio, al estado ni a las bases; los datos de las solicitudes siguen siendo sintéticos. | Spec 010, aprobada por Keff el 2026-12-08. Un escalamiento con contacto propio queda simulado aunque el usuario lea que se avisó. **Probado con transporte falso:** `test_infra_notificador_smtp.py`, `test_composicion_correo.py`; envío real (spec 010 CA-10) **probado solo en parte**: una emergencia aceptada por el servidor (`diseno/evidencia/010-correo-real-consola.txt`); sin evidencia guardada de la llegada al buzón ni del caso de prioridad crítica. |
| U4-1 | LangGraph para el flujo, con componentes de LangChain dentro de los nodos. | ADR-0001. |
| U4-2 | Primero consola. | Menor superficie; una interfaz web se decide después. |
| U4-3 | Servicios externos Gmail y Nager.Date, y servidor MCP propio. Se pueden sumar integraciones como Telegram, cuidando el manejo de datos. | Criterios de la unidad. El docente confirmó que se necesita un MCP en línea (registro de decisiones v1.3, D1 y D20). |
| U4-4 | Python 3.13 en el backend, con la arquitectura de `diseno/adr/ADR-0002-estructura.md`. Archivos Docker como extra para despliegue y prueba local. | Aprobado por Keff. Docker no es parte de los criterios de la unidad. |
