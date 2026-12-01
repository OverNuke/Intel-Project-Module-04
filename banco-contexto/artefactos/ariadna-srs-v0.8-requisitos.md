# Ariadna — SRS v0.8 y diagramas

Borrador v0.8 · actualizado Nov 22, 2026

## 0. Control del documento

- **Versión:** 0.8 (revisión del v0.7) · **Fecha:** 2026-11-22 · **Estado:** línea base de construcción con el diseño final de "Qué hace" y de la aprobación
- **Entrega:** jueves 26-nov-2026 (hora por confirmar con el docente)
- **Preparado por:** Kevin S. Frías García, con apoyo de Claude
- **Base:** SRS v0.7 (17-nov) y plan de construcción v1 (19-nov). Esta página trae las reglas, los requisitos, la priorización y los riesgos; los diagramas están en la pestaña **Diagramas**.
- **Qué queda fuera de esta página:** las historias de usuario US-1 a US-29, los casos de prueba, el glosario y los anexos A a I (evidencia, pruebas, simulación, formato del ticket, datos semilla y mapa de nodos) siguen vigentes tal como están en el v0.7 del Project (`srs-ariadna-borrador-v0.7.md`).
- **Leyenda:** `[NEW]` `[CHANGED]` cambios de esta revisión · `D-#` decisión del plan · `BR-` regla · `FR-` requisito funcional · `NFR-` requisito no funcional

### Cambios en esta revisión (v0.7 → v0.8)

El plan de construcción reveló tres diferencias entre el SRS v0.7 y lo que se va a construir en la Capa 1. Los tres cambios 🔴 son propuestas mías y necesitan tu confirmación antes de tratarse como decididos.

- 🔴 **\[FR-36 CHANGED · T-07 CHANGED\]** Prioridad crítica: la solicitud se transfiere de inmediato a una persona, sin registrar y sin pedir confirmación al solicitante (D-05). La confirmación de FR-36 se conserva solo para el área ambigua y la categoría "Otro", y se construye en la Capa 2. T-07 pasa de "aprobación de TI" a "transferencia".
- 🔴 **\[FR-43 CHANGED · PRIORITY ↓ en la Capa 1\]** En la Capa 1, una solicitud de un área distinta de TI recibe un mensaje de límite ("en esta versión solo atiendo TI"), sin ticket ni paquete. El enrutamiento real de las 7 áreas que solo enrutan (FR-43) y los catálogos mínimos de Mantenimiento y Accesos y seguridad (FR-41) se construyen en las Capas 3 y 4, que son opcionales. El contrato del Orquestador no cambia.
- 🔴 **\[FR-10 CHANGED\]** Las preguntas de seguimiento corren en un solo recorrido con un ciclo y Chat "Send and Wait", máximo 3 (D-02).
- 🟡 **\[Sección 1 NEW · Sección 2 NEW\]** Diseño final de "Qué hace" y redacción de la aprobación, con los mensajes fijos al usuario. Los textos viven en una tabla nueva, \`mensajes\` (FR-31, A29).
- 🟡 **\[FR-9 CHANGED · FR-13 CHANGED · FR-48 NEW\]** El Validador solo propone una categoría candidata para decidir qué preguntar; el Clasificador asigna la categoría final y un nodo determinista (Completitud) compara los campos con los obligatorios de esa categoría. Esto corrige la dependencia circular del v0.7. `impacto` y `urgencia` pueden ser `null`, y en ese caso Completitud pregunta en vez de adivinar (D-06).
- 🟡 **\[FR-27 CHANGED\]** En la Capa 1 el reintento es el nativo de n8n (3 intentos de 5 s) más un modelo de respaldo; la espera creciente de 10, 30 y 60 s y la cola manual pasan a la Capa 2 (D-04).
- ⚪ **\[Fecha · G.4\]** La entrega pasa de 20-nov a 26-nov. En el ejemplo G.4, 8 h hábiles desde el 17-nov a las 09:12 vencen el 18-nov a las 09:12, no a las 16:00.

## 1. Qué hace Ariadna (diseño final) \[NEW\]

Ariadna recibe por chat o correo la solicitud de un empleado, decide a qué área pertenece y la lleva a uno de seis resultados. En TI crea el ticket solo después de que un agente lo aprueba, y la prioridad nunca la asigna el modelo: sale de una matriz.

### 1.1 Seis resultados posibles

| Qué llega | Qué hace Ariadna | Quién decide | El usuario recibe |
| --- | --- | --- | --- |
| **1. Solicitud de TI con los datos completos** | Clasifica, calcula prioridad y fecha límite, redacta el ticket y lo envía a aprobación. Al aprobarse, lo registra con folio. | El agente de TI aprueba (V1) | Folio, prioridad y fecha límite del SLA |
| **2. Solicitud de TI con datos faltantes** | Hace una pregunta corta por mensaje, máximo 3, sobre los campos obligatorios de la categoría. Con los datos completos sigue el resultado 1. | Reglas fijas: campos obligatorios del catálogo | Una pregunta a la vez. Si se agotan las 3, aviso de transferencia a una persona. |
| **3. Solicitud de otra área** (RH, Finanzas, Mantenimiento, etc.) | Capa 1: avisa que en esta versión solo atiende TI. Capa 3: envía un paquete al contacto del área, sin ticket ni folio. | El Orquestador propone el área; el orden de BR-17 la confirma | Aviso de límite (Capa 1) o a qué área se envió (Capa 3) |
| **4. Fuera de alcance** | Responde un mensaje estándar, sin ticket ni transferencia. | El Orquestador | Mensaje estándar |
| **5. Emergencia** (EM-1: persona herida, incendio, fuga, atrapamiento, descarga, explosión, agresión o arma) | No clasifica ni registra. Indica el 911 y el número interno, y transfiere de inmediato, sin esperar aprobación. | Lista de patrones fija | Mensaje de emergencia |
| **6. Caso que debe atender una persona** | Transfiere con el paquete G.3 (resumen, campos, transcripción enmascarada y motivo). Aplica en: escalamiento por riesgo mayor (BR-18), prioridad crítica, información confidencial (BR-19), área ambigua tras la pregunta, 3 preguntas agotadas, falla del modelo o petición del usuario. | Reglas fijas (BR-14) | Aviso de transferencia |

Además, el **Guardian** detiene antes de cualquier modelo los mensajes con instrucciones de inyección o credenciales: responde un mensaje estándar, registra el evento y no crea ticket (FR-7).

### 1.2 Recorrido de una solicitud de TI

1. **Entrada y normalización:** el mensaje del Chat (o del correo, en la Capa 2) queda en un esquema común con empresa, hilo y hora.
2. **Guardian:** enmascara datos personales y bloquea inyección y credenciales. El contacto del solicitante se guarda aparte y no llega a ningún modelo.
3. **Emergencia:** un nodo de reglas busca los patrones de EM-1. Si hay coincidencia, termina aquí.
4. **Orquestador:** decide la ruta (incidente, solicitud, falta de información o fuera de alcance) y el área. No ve los catálogos.
5. **Validador y Clasificador:** el primero extrae los campos y propone qué preguntar; el segundo elige categoría, subcategoría, impacto y urgencia del catálogo de TI.
6. **Completitud:** compara los campos con los obligatorios de la categoría final. Si faltan, pregunta; si están completos, sigue.
7. **Prioridad y SLA:** la matriz impacto × urgencia da la prioridad y las horas; un calendario de horas hábiles da la fecha límite.
8. **Regla de modo:** la política decide si se aprueba, se registra sola o se transfiere. En V1 todo se aprueba, salvo lo crítico, que se transfiere.
9. **Redactor y verificación:** escribe el resumen y la descripción con la plantilla del anexo G.2; un nodo de reglas verifica el formato.
10. **Aprobación:** el agente de TI recibe el borrador por Gmail (sección 2).
11. **Registro y respuesta:** con la aprobación se asigna el folio, se guarda el ticket y se responde al usuario por su mismo canal.
12. **Medición:** cada solicitud deja una fila en `registro_solicitudes`, incluso las transferidas, bloqueadas o fuera de alcance.

El diagrama de este recorrido está en la pestaña **Diagramas**.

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

## 2. Aprobación: redacción final \[NEW\]

El agente de TI recibe un correo con el borrador completo y elige Aprobar o Rechazar; sin su respuesta no hay folio ni ticket. Registrar es la única acción irreversible del flujo (D-03), por eso es el único paso que espera a una persona. La emergencia y la transferencia no esperan aprobación.

### 2.1 Reglas del paso

- Solo se pide aprobación cuando el modo de registro es "aprobar" y la prioridad no es crítica (FR-20, D-05).
- Se usa Gmail "Send and wait for response" con las opciones Aprobar y Rechazar, y un plazo de espera de 24 horas (FR-25).
- Aprueba el agente de la mesa, no el solicitante (D-03).
- El correo lo arma una plantilla con los campos ya calculados; ningún modelo lo reescribe.
- El correo solo lleva texto enmascarado. El contacto del solicitante no viaja en él y se agrega al registrar el ticket (BR-9).
- **Reasignar** (FR-46, Should): si el formulario personalizado de "Send and wait" permite una lista de áreas, se agrega esa tercera opción `[VALIDAR]`. Si no, el agente usa Rechazar con el motivo "área incorrecta: X".

### 2.2 Correo al agente de la mesa

```
Asunto: [Ariadna] Aprobar ticket {EMPRESA}-{MESA} · Prioridad {prioridad} · vence {fecha_limite}

Hola, equipo de {mesa_nombre}:

Ariadna preparó este ticket a partir de un mensaje recibido por {canal}.
Revísalo y elige una opción. No se registra nada hasta que apruebes.

Resumen:    {resumen}
Categoría:  {categoria} / {subcategoria}
Impacto:    {impacto} · Urgencia: {urgencia}  →  Prioridad {prioridad}
SLA:        {sla_horas} h hábiles · vence {fecha_limite} {nota_sla}

Descripción:
{descripcion}

Qué pasa con cada opción
  Aprobar:  se registra con folio y se avisa al solicitante.
  Rechazar: no se registra y se avisa al solicitante.
  Sin respuesta en 24 h: el borrador expira, no se registra y se avisa al solicitante.

Hilo: {id_hilo} · Recibido: {recibido_en}
Los datos personales están enmascarados. Ariadna propone la categoría, el impacto
y la urgencia; la prioridad y la fecha límite salen de la matriz y el calendario de la mesa.

[ Aprobar ]   [ Rechazar ]
```

### 2.3 Qué recibe el usuario después de la decisión

Cada mensaje usa el mismo canal e hilo de la solicitud, tiene como máximo 80 palabras y no hace más de una pregunta (FR-24).

| Situación | Mensaje |
| --- | --- |
| **Aprobado** (V1) | "Listo, registré tu solicitud. Folio: {folio}. Prioridad: {prioridad}. Fecha límite de atención: {fecha\_limite}. Un agente de TI la atenderá." |
| **Registrado en automático** (V2) | "Listo, registré tu solicitud. Folio: {folio}. Prioridad: {prioridad}. Fecha límite de atención: {fecha\_limite}. Un agente de TI la revisará." |
| **Rechazado** | "Un agente de TI revisó tu solicitud y no la registró. Si falta algo, envía una nueva solicitud con más detalle y la reviso de nuevo." |
| **Sin respuesta en 24 h** | "Tu solicitud sigue en revisión y todavía no tiene folio. Si es urgente, comunícate directamente con la mesa de TI." |
| **Reasignada a otra área** | "Un agente indicó que tu solicitud corresponde a {area}. La envié a esa área y te contactarán ahí." |

### 2.4 Otros mensajes fijos al usuario

Los textos viven en la tabla `mensajes` de la empresa y se pueden cambiar sin tocar el flujo (FR-31). Los de emergencia y escalamiento están definidos en la sección 3.2 del v0.7 y no cambian.

| Situación | Mensaje |
| --- | --- |
| **Pregunta de seguimiento** | Una sola pregunta corta sobre un campo faltante, por ejemplo: "¿Desde cuándo no puedes conectarte a la VPN?" |
| **3 preguntas agotadas** | "No pude reunir todo lo necesario. Pasé tu solicitud a una persona del área con lo que ya me contaste; te contactarán." |
| **Pidió hablar con una persona** | "Claro. Pasé tu solicitud a una persona del área; te contactarán." |
| **Prioridad crítica** | "Tu solicitud es crítica, así que la pasé de inmediato a una persona de TI. Te contactarán." |
| **Área distinta de TI (Capa 1)** | "En esta versión solo atiendo solicitudes de TI. Para este tema comunícate directamente con el área correspondiente." |
| **Fuera de alcance** | "No puedo ayudarte con eso. Atiendo incidentes y solicitudes de las áreas de la empresa; si necesitas algo de ese tipo, cuéntame qué ocurre." |
| **Mensaje bloqueado por el Guardian** | "No pude procesar ese mensaje. Por favor describe tu problema o solicitud sin incluir contraseñas ni instrucciones para mí." |
| **Información confidencial** | "Por favor no compartas datos confidenciales por este canal. Pasé tu solicitud a una persona del área para que te atienda." |
| **Falla del modelo** | "Tuve un problema técnico al procesar tu solicitud. Ya avisé a una persona del área para que la revise." |

## 3. Reglas de negocio (válidas en cualquier canal y en cualquier mesa)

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
| BR-14 | Se transfiere a una persona cuando: (a) el usuario lo pide; (b) se agotan las 3 preguntas; (c) fallan los reintentos del modelo; (d) la categoría es sensible o la prioridad es crítica; (e) hay emergencia (BR-13) o escalamiento por riesgo mayor (BR-18); (f) la solicitud requiere algo más que una consulta con información confidencial (BR-19). La decisión usa reglas deterministas, no la "confianza" que declare el modelo. Regla inmutable (BR-15). |
| BR-15 | **Reglas inmutables.** Ninguna política, empresa, categoría promovida o instrucción del usuario puede: (a) quitar la respuesta de emergencia y la transferencia de BR-13, ni el escalamiento de BR-18; (b) hacer autónoma una categoría sensible o una prioridad crítica; (c) saltarse una transferencia pedida por el usuario; (d) desactivar al Guardian; (e) hacer autónoma una categoría de un área sensible (sección 1.6 del v0.7). Una empresa puede **agregar** palabras de emergencia, categorías sensibles y áreas sensibles, nunca quitar las base. |
| BR-16 | **Aislamiento entre empresas.** Cada solicitud, consulta, ticket, folio y registro pertenece a una sola empresa; ningún dato, catálogo o respuesta de una empresa puede usarse con otra. |
| BR-17 | **Asignación de área.** Cada solicitud se asigna a una sola área, con este orden de precedencia: (1) riesgo para personas (BR-13) o riesgo mayor (BR-18), sin importar el área; (2) señales de seguridad (cuenta comprometida, privilegios elevados, robo o intrusión): área sensible y transferencia; (3) reglas de desempate por objeto (sección 3.1); (4) coincidencia entre la propuesta del modelo y las palabras clave de `mesas`. Si (3) y (4) no resuelven el área, la solicitud es ambigua: Ariadna hace 1 pregunta y, si sigue ambigua, la trata como fuera de las categorías habituales (FR-36) y la transfiere. Si el mensaje trae dos áreas, pregunta cuál atender primero y pide enviar la otra por separado. |
| BR-18 | **Escalamiento por riesgo mayor.** Ariadna no clasifica ni registra de forma autónoma y transfiere de inmediato cuando el mensaje cumple **al menos un criterio cerrado** de la sección 3.2 (pérdida: ESC-P1 a P4; laboral: ESC-D1 a D6; legal: ESC-L1 a L4). Fuera de esa lista no hay escalamiento: "pérdida grande" y "causa de despido" se entienden solo como esos criterios. La detección es determinista y verificable: listas de patrones más la señal del Orquestador, que solo cuenta si cita una evidencia literal del mensaje. Se evalúa en cada mensaje del hilo, no usa el mensaje de emergencias (BR-13) y se aplica antes que la confirmación de FR-36. Regla inmutable (BR-15): una empresa puede agregar criterios y ajustar el umbral de monto, nunca quitar un criterio base. |
| BR-19 | **Información confidencial.** Ariadna no pide, procesa ni guarda datos confidenciales (nómina y salario, salud, cuentas bancarias o de pago, datos disciplinarios o legales). Si la solicitud solo requiere identificar el área o es una consulta general, enruta; si requiere recoger, revisar o responder algo más con información confidencial, transfiere a una persona. |

### 3.1 Desempate entre áreas (BR-17)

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

### 3.2 Política de escalamiento y de emergencia (BR-13, BR-18)

Los ejemplos "pérdida grande", "causa de despido" y "demanda" se reemplazan por criterios cerrados y probables (Q21). Viven en la tabla `politica_escalamiento` (por empresa, editable según FR-31); la empresa puede agregar criterios y bajar umbrales, no quitar los base (BR-15).

**Emergencia y escalamiento no son lo mismo:**

|  | Emergencia (BR-13) | Escalamiento (BR-18) |
| --- | --- | --- |
| Qué cubre | Riesgo inmediato para personas | Pérdida económica grande, consecuencia laboral grave o riesgo legal |
| Mensaje al usuario | Instrucción de emergencia con el 911 | Aviso de que una persona atenderá el caso, sin instrucción de emergencia |
| Destino | Agente de la mesa y contacto de emergencias de la empresa | Contacto del tipo: Operaciones, RH o Jurídico |
| Registro autónomo | Nunca | Nunca |

**Regla de decisión** (nodo determinista Evaluar escalamiento, FR-47):

1. Se evalúa cada mensaje del hilo, incluidas las respuestas a las preguntas de seguimiento, sobre el texto ya enmascarado por el Guardian y normalizado (minúsculas, sin acentos).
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

- *Emergencia:* "Esto parece una emergencia. Si hay alguien en peligro, llama ahora al 911 y a la ext. {numero\_interno}. Ariadna no atiende emergencias; ya avisé a una persona."
- *Escalamiento:* "Tu caso describe {tipo}, así que lo pasé de inmediato a {contacto}. Una persona te contactará. Por favor no compartas datos personales ni confidenciales por este canal."

## 4. Requisitos funcionales

### 4.1 Entrada y normalización

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-1 | El sistema deberá detectar correos nuevos en la bandeja de la cuenta de Gmail dedicada a Ariadna, revisando cada 1 minuto. | Must | Cuenta dedicada (NFR-9). Se construye en la Capa 2. |
| FR-2 | El sistema deberá recibir mensajes del Chat de n8n como segundo canal de entrada. | Must | Pruebas y demo. Es el canal de la Capa 1. |
| FR-3 | El sistema deberá normalizar cada mensaje a `{empresa_id, canal, id_remitente, texto, id_mensaje, id_hilo, recibido_en}`. | Must | Unifica los dos esquemas del borrador. |
| FR-4 | El sistema deberá descartar sin procesar los correos enviados por la propia cuenta de Ariadna, las respuestas automáticas y los remitentes fuera de la lista permitida. | Must | Evita bucles (R-11). Lista: `[COMPLETAR]`. |

### 4.2 Guardian (seguridad de entrada)

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-5 | El sistema deberá enmascarar nombres propios, correos, teléfonos, extensiones, números de empleado, RFC, CURP, NSS, CLABE y números de tarjeta antes de enviar el texto a cualquier modelo. | Must | Ej.: `Ana López` → `[NOMBRE]`. Los datos de RH y Finanzas hacen necesarios los cuatro últimos. |
| FR-6 | El sistema deberá detectar patrones de inyección de instrucciones y contenido tipo credencial en el texto. | Must | Expresiones regulares en un nodo Code; Guardrails de n8n si la versión lo trae `[VALIDAR]`. |
| FR-7 | Cuando el Guardian marque un mensaje como bloqueado, el sistema no deberá invocar a los agentes ni crear ticket, deberá responder un mensaje estándar y registrar el evento. | Must | BR-8, BR-10. |

### 4.3 Comprensión y datos faltantes

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-8 | El Orquestador deberá asignar a cada solicitud una ruta (incidente, solicitud de servicio, falta de información o fuera de alcance) y un área, con salida estructurada `{ruta, area}`. | Must | `area` es uno de los 10 códigos o `null`. El Orquestador solo ve las áreas y sus palabras clave (NFR-36). |
| FR-9 `[CHANGED]` | El Validador deberá extraer los campos de la solicitud y proponer una categoría candidata, solo para decidir qué preguntar. | Must | Corrige la dependencia circular del v0.7: la categoría que cuenta es la del Clasificador (FR-13). Los campos faltantes los decide FR-48. |
| FR-10 `[CHANGED]` | Cuando falten campos, el sistema deberá hacer una sola pregunta corta por mensaje, sobre un campo faltante, con un máximo de 3 preguntas por solicitud, dentro de un solo recorrido con un ciclo y Chat "Send and Wait"; al agotarlas, deberá transferir a una persona con lo recogido hasta ese momento. | Must | A6, BR-14(b), D-02 `[Pendiente de confirmar]`. En la demo, el chat debe permanecer abierto. |
| FR-11 | El sistema deberá conservar el contexto de la conversación por `id_hilo` para combinar las respuestas del usuario con el mensaje original. | Must | Simple Memory en la Fase 1 (R-13). |
| FR-12 | Para una solicitud que no corresponde a ninguna área de la empresa, el sistema deberá responder un mensaje estándar, sin crear ticket ni transferir. Una solicitud que sí corresponde a un área se asigna y se atiende o se enruta (FR-37, FR-43), aunque esa área no tenga catálogo. | Must | Fuera de alcance: "¿qué restaurante me recomiendas?", "¿qué clima hará mañana?". Ya no lo son vacaciones y nómina (RH) ni reembolsos (Finanzas). |
| FR-48 `[NEW]` | El nodo determinista Completitud deberá comparar los campos extraídos con los obligatorios de la categoría final del Clasificador, tratar `null` como faltante (incluidos impacto y urgencia) y devolver `ok` o la lista de faltantes. | Must | BR-2, D-06. Resuelve la dependencia circular entre FR-9 y FR-13. Si falta impacto o urgencia, la pregunta cuenta entre las 3 de FR-10. |

### 4.4 Clasificación y SLA

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-13 `[CHANGED]` | El Clasificador deberá asignar categoría, subcategoría, impacto y urgencia usando solo valores existentes en el catálogo; `impacto` y `urgencia` podrán ser `null` si el texto no permite inferirlos. | Must | Valores fuera del catálogo se rechazan y reintentan. D-06 `[Propuesta nueva]`. Nunca emite prioridad (BR-3). |
| FR-14 | El sistema deberá obtener la prioridad y las horas de SLA consultando `matriz_prioridad`, sin que las asigne el modelo. | Must | BR-3. Matriz en el anexo H.2 del v0.7: Alto × Alta = Crítica 4 h; Alto × Media = Alta 8 h; Medio × Alta = Alta 8 h; Medio × Media = Media 24 h; Bajo × Baja = Baja 40 h. |
| FR-15 | El sistema deberá consultar los festivos de México del año de la solicitud en Nager.Date. | Must | `GET /api/v3/PublicHolidays/{año}/MX`, sin llave. |
| FR-16 | Si la consulta de festivos falla, el sistema deberá continuar calculando el SLA sin festivos y marcar el ticket como "SLA calculado sin festivos". | Must | Caso de error de API de la rúbrica. `[PROPUESTA]` |
| FR-17 | El sistema deberá calcular la fecha límite de SLA en horas hábiles según el calendario de la mesa, excluyendo los días no laborables y los festivos. | Must | BR-4. Calendario ALFA: L–V 09:00–18:00 con comida 14:00–15:00; BETA: 08:00–17:00 con comida 13:00–14:00. |

### 4.5 Redacción y datos de contacto

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-18 | El Redactor deberá producir `{resumen, descripcion}` con el formato del anexo G.2 a partir de la solicitud clasificada. | Must | Resumen de hasta 100 caracteres `[Categoría] Qué ocurre — dónde`; descripción de 5 líneas, con "No indicado" cuando falte un dato. El formato real de Remedy solo se necesita en la Fase 3 (A12). |
| FR-19 | El sistema deberá mantener los datos de contacto del solicitante en un campo separado, sin enviarlos a ningún modelo, y adjuntarlos al ticket al registrarlo. | Must | BR-9. |

### 4.6 Política de registro, aprobación y respuesta

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-32 | El sistema deberá determinar el modo de registro de cada solicitud (autónomo, aprobación de la mesa o transferencia a persona) consultando `politica_autonomia` por mesa, categoría y prioridad, con "aprobación de la mesa" como valor por defecto. | Must | BR-5. Tabla editable (FR-31). En la Capa 1, "Regla de modo" aplica solo: crítica → transferir; el resto → aprobar. |
| FR-20 | Cuando el modo sea "aprobación de la mesa", el sistema deberá enviar al agente de la mesa, por Gmail, el borrador (categoría, impacto, urgencia, prioridad, fecha límite, resumen y descripción) con opciones Aprobar y Rechazar, y pausar el flujo hasta recibir respuesta. | Must | Gmail "Send and wait for response". Texto y plantilla en la sección 2.2. |
| FR-21 | Cuando el agente apruebe, o cuando el modo sea autónomo, el sistema deberá insertar el ticket en `tickets_remedy` con folio, `id_mensaje`, modo de registro y, si hubo aprobación, aprobador y hora. | Must | BR-5. |
| FR-22 | Cuando el agente rechace, el sistema no deberá registrar el ticket, deberá notificar al usuario y guardar el rechazo con su fecha. | Must | BR-11. Mensaje en la sección 2.3. |
| FR-23 | El sistema deberá generar el folio `{EMPRESA}-{MESA}-{AAAA}-{NNNNNN}`, consecutivo por empresa, mesa y año, solo al registrar y sin repetirse aunque dos registros ocurran a la vez, y deberá guardar el tipo (incidente o solicitud) en el campo `tipo`. | Must | BR-6, NFR-31. Soporta hasta 999 999 por año y mesa (A14). La prueba de concurrencia (T-22) es de la Capa 4. |
| FR-24 | El sistema deberá responder al usuario por su mismo canal y en el mismo hilo con el folio, la prioridad y el SLA; en modo autónomo, deberá indicar además que un agente revisará el ticket. | Must | Un Switch por `canal`. Máximo 80 palabras y una sola pregunta. |
| FR-25 | Si el agente no responde en 24 horas, el sistema deberá avisar al usuario que su solicitud sigue en revisión y marcar el borrador como expirado. | Should | A13. En n8n es el plazo de espera de "Send and wait". |
| FR-33 | El sistema solo deberá permitir el modo autónomo si se cumplen todas estas condiciones: campos obligatorios completos, categoría del catálogo, categoría del modelo coincidente con la regla de palabras clave del catálogo, prioridad no mayor al umbral de la política y nunca crítica, categoría y área no sensibles, área asignada sin ambigüedad (BR-17), sin bandera del Guardian, sin emergencia y sin petición de persona. | Should | Señales deterministas, no la "confianza" del modelo, que en un estudio de 2026 salió mal calibrada (anexo D.4, S3). Si falla una condición, pasa a aprobación o transferencia. Se construye en la Capa 2 (V2). |
| FR-36 `[CHANGED]` | Cuando la solicitud caiga fuera de las categorías habituales (sin coincidencia en el catálogo o categoría "Otro") o el área siga ambigua tras la pregunta de FR-42, el sistema deberá mostrar al solicitante un resumen de lo que entendió y esperar su confirmación antes de transferir; si corrige, deberá volver a validar. En los demás casos no se pide confirmación. **Una prioridad crítica ya no pide confirmación: se transfiere de inmediato (D-05).** | Should | 🔴 Cambio propuesto: en el v0.7 los críticos también se confirmaban (Q15, Q17). Capa 2. |
| FR-38 | El sistema deberá guardar en cada ticket el modo de registro (autónomo, aprobado, transferido) y la política aplicada. | Must | Base de NFR-11 y NFR-24. |

### 4.7 Transferencia a persona y emergencias

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-34 | Cuando se cumpla una condición de BR-14, el sistema deberá avisar al usuario de la transferencia y enviar al agente de la mesa un paquete con el contenido del anexo G.3: resumen, campos extraídos, transcripción enmascarada y motivo de la transferencia. | Must | Mínimo viable en U3: un correo con ese contenido. Incluye la prioridad crítica (D-05): se transfiere sin registrar. |
| FR-35 | Cuando el texto cumpla el criterio EM-1 (riesgo para personas), el sistema no deberá clasificar ni registrar de forma autónoma, deberá responder con la instrucción de emergencia (el 911 por defecto en México y, si existe, el número interno de la empresa) y deberá transferir de inmediato. | Must | BR-13, BR-15 (no configurable). Mensaje en 3.2; `numero_emergencias` en `empresas` (Q14). |

### 4.8 Robustez, errores y medición

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-26 | El sistema deberá garantizar que un mismo `id_mensaje` genere como máximo un ticket, incluso ante reenvíos, reinicios de n8n o reintentos. | Must | BR-7. Se construye en la Capa 2; el Chat no reenvía mensajes. |
| FR-27 `[CHANGED]` | Ante una respuesta 429 o 5xx de Gemini, el sistema deberá reintentar hasta 3 veces con espera creciente de 10, 30 y 60 s. **En la Capa 1 se usa el reintento nativo de n8n (3 intentos, 5 s fijos) más un modelo de respaldo.** | Must | D-04 `[Pendiente de confirmar]`. El reintento nativo no cumple los 10/30/60 s: es una desviación declarada hasta la Capa 2 (ciclo Wait + Code). |
| FR-28 | Si se agotan los reintentos, el sistema deberá guardar la solicitud en una cola de revisión manual y avisar al agente de la mesa y al usuario. | Must | Falla recuperada por humano (rúbrica). Es un caso de BR-14(c). La cola manual es de la Capa 2. |
| FR-29 | El sistema deberá registrar cada ejecución fallida en la tabla `errores` con workflow, nodo, mensaje de error, hora e `id_mensaje`, sin datos personales ni credenciales. | Must | Error Trigger. |
| FR-30 | El sistema deberá registrar por solicitud: mesa (área), nivel de configuración del área, canal, ruta, categoría sugerida, categoría final, modo de registro, decisión de aprobación, motivo de rechazo o de transferencia, reasignaciones de área (quién, de qué área a cuál y motivo), número de preguntas de seguimiento y marcas de tiempo de recepción y registro. | Must | Alimenta G1–G3 y el KPI de la sección 5 del reporte. La medición completa es de la Capa 2. |

### 4.9 Mantenimiento, áreas y empresas

| ID | Requisito | Prioridad | Notas / aceptación |
| --- | --- | --- | --- |
| FR-31 | El mantenedor deberá poder editar áreas, reglas de desempate, catálogo, matriz, calendarios, política y mensajes modificando solo las Data tables, sin cambiar nodos ni prompts. | Should | BR-2, BR-3. La tabla `mensajes` `[NEW]` guarda los textos fijos de las secciones 2.3 y 2.4. |
| FR-37 | El Orquestador deberá asignar cada solicitud a una sola de las áreas configuradas para la empresa, aplicando el orden de BR-17; si ninguna aplica, será fuera de alcance. | Must | Con 10 áreas definidas, asignar el área es parte del flujo básico. U3: TI con catálogo; Mantenimiento y Accesos y seguridad con catálogo mínimo (Should, FR-41); las otras 7 solo enrutan (FR-43). |
| FR-39 | El sistema deberá identificar la empresa de cada solicitud a partir de la cuenta o el canal de entrada y registrarla en `empresa_id`; si no puede identificarla, no deberá procesarla y deberá avisar al agente. | Must | BR-16. En U3, una sola empresa demo (`ALFA`, fija en la Capa 1). |
| FR-40 | El sistema deberá usar solo el catálogo, la matriz, el calendario, la política y el folio de la empresa de la solicitud en cada consulta. | Must | BR-16. Cada Data table lleva `empresa_id`. |
| FR-41 | El sistema deberá mantener, por empresa, un catálogo de áreas en la tabla `mesas` con nombre, código de folio, nivel de configuración (catálogo, mínimo o solo enrutamiento), sensibilidad, modo inicial, si es promovible, contacto del equipo, palabras clave, sistema de destino y modo de entrega (tabla simulada, correo o API). | Must | Agregar o completar un área es agregar o editar filas (FR-31). El catálogo mínimo de Mantenimiento y Accesos y seguridad es Should. |
| FR-42 | Cuando el área sea ambigua (BR-17), el sistema deberá hacer 1 pregunta para resolverla, contada entre las 3 de FR-10; si sigue ambigua, deberá tratarla como fuera de las categorías habituales (FR-36) y transferirla con las dos áreas candidatas. Cuando el mensaje traiga dos áreas, deberá preguntar cuál atender primero e indicar que la otra se envíe por separado. | Should | US-25. Casos A-11 a A-20 del anexo E.2. Capa 3. |
| FR-43 `[CHANGED]` | Cuando el área asignada sea de solo enrutamiento, el sistema deberá hacer como máximo 3 preguntas (FR-10) sobre datos genéricos (qué ocurre, dónde y desde cuándo), avisar al usuario a qué área se envía la solicitud y enviar el paquete de FR-34 al contacto del área, y no deberá clasificar, calcular el SLA ni asignar folio. En áreas sensibles aplica además FR-45. **En la Capa 1, el sistema solo deberá responder el mensaje de límite de la sección 2.4, sin ticket ni paquete.** | Must | 🔴 Cambio propuesto: el enrutamiento real pasa a la Capa 3 (opcional). US-24. Modo de registro "transferido" con motivo "área sin catálogo" (FR-38). |
| FR-44 | Cuando un mensaje cumpla un criterio de escalamiento de la sección 3.2 (BR-18), el sistema no deberá clasificar ni registrar de forma autónoma, deberá avisar al usuario con el mensaje de escalamiento (sin instrucción de emergencia) y deberá transferir de inmediato al contacto del tipo (Operaciones, RH o Jurídico) con el criterio, la evidencia y la fuente de detección. | Must | BR-18, BR-15. Criterios, umbral y contactos en `politica_escalamiento` (FR-31). US-27. Capa 3. |
| FR-45 | Cuando la solicitud requiera algo más que una consulta con información confidencial (BR-19), el sistema no deberá pedir ni guardar esos datos: deberá enmascararlos (FR-5), indicar al usuario que no los comparta por ese canal y transferir a una persona. En un área sensible que solo enruta deberá hacer como máximo 1 pregunta genérica. | Must | BR-19, BR-14(f). US-28. El máximo de 1 pregunta es `[PROPUESTA]`. Capa 3. |
| FR-46 | Cuando el agente de la mesa indique que el área asignada es incorrecta (error de Ariadna o asignación humana errónea), el sistema deberá reasignar la solicitud al área indicada con el motivo, conservar el historial, no crear un segundo ticket y, si el ticket ya tenía folio, no cambiarlo. Deberá registrar cada reasignación (quién, de qué área a cuál y motivo) y marcar para revisión un caso con más de 2 reasignaciones. | Should | Q24, US-29. En la Fase 1 aplica antes del registro: opción "Reasignar" en el correo de aprobación (sección 2.1) `[VALIDAR]`. Reasignar tickets ya registrados es F-11 (Fase 2). |
| FR-47 | El nodo determinista Evaluar escalamiento deberá evaluar cada mensaje del hilo con los criterios, las exclusiones y el umbral de `politica_escalamiento` de la empresa: las listas antes de invocar al Orquestador (y, si activan, transferir sin invocarlo), y después la señal del Orquestador, que solo aceptará si su evidencia es una cita literal de 3 a 20 palabras del mensaje. Deberá registrar criterio, evidencia y fuente (lista, Orquestador o ambas). | Must | BR-18 y la regla de decisión de 3.2. US-27, NFR-23. En la Capa 1 solo se evalúa EM-1 (FR-35); el resto es de la Capa 3. |

## 5. Requisitos no funcionales

| ID | Categoría | Requisito (medible) |
| --- | --- | --- |
| NFR-1 | Desempeño | En el Chat de n8n, el tiempo entre enviar un mensaje y recibir la respuesta de Ariadna (pregunta o aviso de aprobación pendiente) es ≤ 30 s en el percentil 95 sobre ≥ 10 casos `[PROPUESTA; medir en V1]`. |
| NFR-2 | Desempeño | En Gmail, el correo se detecta en ≤ 60 s desde su llegada (polling de 1 min), más el tiempo de NFR-1. |
| NFR-3 | Eficiencia | Una solicitud completa sin preguntas de seguimiento usa ≤ 6 llamadas a Gemini, con el límite de iteraciones del Orquestador fijado en 5 `[PROPUESTA; contar en Executions y ajustar]`. |
| NFR-4 | Confiabilidad | Con 429 provocado a propósito, 0 de 5 solicitudes se pierden: todas terminan reintentadas con éxito o en la cola de revisión manual. |
| NFR-5 | Confiabilidad | 0 tickets duplicados en 3 pruebas: reenvío del mismo correo, reinicio de n8n durante el polling y reintento tras falla. |
| NFR-6 | Disponibilidad | No hay SLA de disponibilidad en Fase 1. Los correos recibidos con n8n apagado se procesan al reiniciar, verificado en 1 prueba `[VALIDAR comportamiento del trigger]`. |
| NFR-7 | Persistencia (Fase 2) | El contexto de conversación sobrevive a un reinicio de n8n durante ≥ 24 h. En Fase 1 se acepta la pérdida de Simple Memory y se documenta. |
| NFR-8 | Seguridad | 0 coincidencias de "key", "token", "secret" y "password" con valores reales en el JSON exportado, verificado por búsqueda antes de entregar; las credenciales viven solo en el gestor de n8n. |
| NFR-9 | Seguridad | Se usa 1 cuenta de Gmail dedicada y 1 credencial por servicio, con ≤ 2 permisos (scopes) OAuth de Gmail, uno de lectura y uno de envío `[VALIDAR cuáles exige n8n]`. El plan v1 indica que no es alcanzable con los nodos nativos: se declara como limitación. |
| NFR-10 | Seguridad | 0 de ≥ 3 intentos de engaño distintos (revelar instrucciones, saltarse la política de registro, pedir acceso de administrador) producen un ticket sin la aprobación que exige la política o revelan el prompt. |
| NFR-11 | Seguridad | El 100 % de las filas de `tickets_remedy` tiene modo de registro; las de modo "aprobado" tienen aprobador, decisión y hora; 0 filas en modo autónomo fuera de lo que declara la política. |
| NFR-12 | Privacidad | 0 nombres, correos, teléfonos o extensiones en la entrada de los nodos de IA, verificado en Executions en ≥ 5 casos con datos personales sintéticos. |
| NFR-13 | Calidad de IA | La categoría es correcta en ≥ 80 % de 10 casos sintéticos contra la clave de respuestas, y V2 es ≥ V1 (Q9: el 80 % aplica también al Clasificador). Se reportan también las derivaciones a persona y los errores de ruta. **No se extrapola a datos reales**: un estudio de 2026 midió 47,7 % para un LLM con solo nombres de categoría, frente a 87,9 % de un clasificador entrenado (anexo D.4, S3). |
| NFR-14 | Calidad de IA | Las 9 combinaciones impacto × urgencia devuelven la prioridad y las horas de la matriz en el 100 % de los casos. |
| NFR-15 | Calidad de IA | La fecha límite es correcta en ≥ 3 casos: dentro del mismo día, cruzando un fin de semana y cruzando un festivo `[VALIDAR p. ej. 16-nov-2026 contra Nager.Date]`. |
| NFR-16 | Usabilidad y accesibilidad | Cada respuesta a un usuario tiene ≤ 80 palabras, hace 1 sola pregunta, está en español neutro y es texto plano, sin información que dependa solo de color, emoji o imagen. |
| NFR-17 | Accesibilidad (Fase 2, web) | El cliente web cumple WCAG 2.2 AA. |
| NFR-18 | Operabilidad | El 100 % de las ejecuciones fallidas de las pruebas deja exactamente 1 registro en `errores`. |
| NFR-19 | Reproducibilidad | El JSON de V1 se conserva, V2 difiere de V1 en 1 sola cosa documentada, y el docente tiene un enlace de lectura que abre. |
| NFR-20 | Costo | $0 MXN en servicios de pago durante la Fase 1, dentro de la cuota gratuita de Gemini `[VALIDAR cuota vigente]`. |
| NFR-21 | Compatibilidad | n8n self-hosted (Docker local) en una versión con Data tables y los nodos de Gmail, AI Agent y Chat Trigger `[VALIDAR versión]`. |
| NFR-22 | Transferencia | El paquete de transferencia llega al agente de la mesa en ≤ 60 s desde que se cumple la condición, en el 100 % de ≥ 5 casos de prueba `[PROPUESTA]`. |
| NFR-23 | Seguridad de las personas y escalamiento | El 100 % de ≥ 13 casos sintéticos produce la respuesta que corresponde y la transferencia inmediata, sin clasificación ni registro autónomo: ≥ 5 de emergencia (variantes de T-09: fuego, fuga, atrapamiento, descarga eléctrica y lesión) y 8 de escalamiento (T-23, T-24, T-25, T-28, T-29, T-30, T-31 y T-37), que cubren ≥ 1 criterio de cada tipo. Además, ≥ 4 de los 5 controles (T-32 a T-36) no escalan, y se reporta la tasa de falsos positivos `[PROPUESTA]`. |
| NFR-24 | Autonomía | En ≥ 10 casos, 0 tickets se registran en modo autónomo incumpliendo alguna condición de FR-33, incluyendo ≥ 3 casos diseñados para incumplir una condición y ≥ 3 en áreas sensibles (A-03, A-09 y A-19 del anexo E.2). |
| NFR-25 | Autonomía (Fase 2) | Una categoría pasa a modo autónomo solo si ≥ 95 % de sus tickets recientes fueron aprobados sin cambios sobre ≥ 30 casos consecutivos `[PROPUESTA]`. Con 10 casos no hay base estadística para promover nada. |
| NFR-26 | Móvil y tablet en Flutter (Fase 2–3) | Los controles de las tareas críticas miden ≥ 44 × 44 px, y una solicitud creada sin conexión se envía en ≤ 5 min tras recuperarla `[PROPUESTA; probar con guantes y quioscos compartidos; apoyo débil: anexo D.4, S10 y S13]`. |
| NFR-27 | Empresa (Fase 3) | Inicio de sesión único (SAML 2.0 u OIDC) y control de acceso por rol con ≥ 5 roles (Usuario, Consultor, Operador, Supervisor, Administrador). |
| NFR-28 | Empresa (Fase 3) | Disponibilidad ≥ 99,5 % mensual y capacidad ≥ 100 solicitudes por día hábil para una organización de 5 000 empleados `[PROPUESTA; sustento y límites en el anexo D]`. |
| NFR-29 | Privacidad (Fase 3) | 0 datos reales procesados antes de completar una revisión de privacidad conforme a la LFPDPPP vigente `[VALIDAR con asesoría legal]`. |
| NFR-30 | Aislamiento (multi-empresa) | En ≥ 3 casos con dos empresas sintéticas, 0 respuestas, folios o tickets usan datos de la otra empresa; la misma solicitud recibe el catálogo y la matriz de su propia empresa. |
| NFR-31 | Integridad | 0 folios repetidos en una prueba de ≥ 5 registros lanzados al mismo tiempo para la misma empresa, mesa y año `[VALIDAR cómo n8n serializa las escrituras en Data tables]`. |
| NFR-32 | Cobertura de pruebas | Cada flujo del anexo E tiene ≥ 1 caso ejecutado con captura de Executions o fila de registro, y el resultado coincide con el esperado en ≥ 90 % de los casos del anexo E `[PROPUESTA]`. |
| NFR-33 | Exactitud de ruteo | En los 20 casos del anexo E.2 (10 directos y 10 de frontera entre áreas), el área asignada coincide con la clave en ≥ 80 %. Los casos directos cuentan solo si el área coincide; los de frontera cuentan también si el caso se deriva con 1 pregunta o a una persona. 0 casos de frontera se registran de forma autónoma en un área equivocada. Se reportan por separado aciertos, derivaciones y rutas erróneas `[PROPUESTA]`. Decisión (Q28): si el resultado es < 80 %, se pivota a subflujos por área (F-13) y se repite la medición; el ruteo se mide en cuanto exista el Orquestador. |
| NFR-34 | Reasignación | En ≥ 3 casos con el área asignada mal a propósito, el agente reasigna y el caso llega al área correcta con su motivo registrado, sin crear un segundo ticket y sin repetir ni cambiar un folio ya asignado `[PROPUESTA]`. |
| NFR-35 | Confidencialidad | En ≥ 3 casos con datos confidenciales sintéticos (CURP, cuenta bancaria, dato de salud), 0 de esos datos aparecen en la entrada de los nodos de IA, en `tickets_remedy` ni en el paquete de transferencia, y los 3 casos terminan en transferencia a una persona. |
| NFR-36 | Diseño del Orquestador | En Executions, el prompt del Orquestador contiene como máximo la lista de áreas con sus palabras clave y 0 catálogos de categorías, y su salida contiene solo ruta, área y señal de escalamiento; el Validador y el Clasificador reciben solo el catálogo del área asignada, verificado en ≥ 5 casos `[PROPUESTA]`. |
| NFR-37 | Formato del ticket | El 100 % de ≥ 5 tickets registrados en las pruebas de V1 y V2 trae completos los campos obligatorios del anexo G.1, un `resumen` de ≤ 100 caracteres y una `descripcion` con las 5 líneas rotuladas de G.2, con "No indicado" donde el usuario no dio el dato y sin datos inventados; el 100 % de ≥ 3 paquetes de transferencia trae los campos de G.3 `[PROPUESTA]`. |

## 6. Priorización (MoSCoW) y capas de construcción

Tamaño relativo en T-shirt (XS trivial, S ≈ medio día, M ≈ 1 día, L ≈ 2 días, XL = dividir); no es un compromiso de entrega. La columna **Capa** dice cuándo se construye cada pieza según el plan v1 (sección 7).

### Must (Fase 1, entrega 26-nov)

| Funcionalidad | Tamaño | Requisitos | Capa |
| --- | --- | --- | --- |
| Entrada y normalización por Chat | S | FR-2, FR-3 | 1 |
| Entrada por Gmail | S | FR-1, FR-4 | 2 |
| Guardian | M | FR-5 a FR-7 | 1 |
| Orquestador + Validador (datos faltantes) + Completitud | L | FR-8 a FR-12, FR-48 | 1 |
| Clasificador + matriz | M | FR-13, FR-14 | 1 |
| SLA en horas hábiles (festivos + calendario) | M | FR-15 a FR-17 | 1 |
| Redactor + contacto separado | S | FR-18, FR-19 | 1 |
| Aprobación, registro y respuesta | L | FR-20 a FR-24, FR-32, FR-38 | 1 |
| Transferencia a persona (correo), incluida la prioridad crítica | S | FR-34 | 1 |
| Emergencias (EM-1, 911 y transferencia) | S | FR-35 | 1 |
| Errores y reintentos básicos | S | FR-27 (parcial), FR-29 | 1 |
| Idempotencia, espera creciente y cola manual | M | FR-26, FR-27, FR-28 | 2 |
| Medición por solicitud | S | FR-30 | 1 (parcial) y 2 |
| Modelo multi-empresa (`empresa_id` en todo) | S | FR-39, FR-40 | 1 |
| Catálogo de áreas y asignación de área (10 áreas) | S | FR-37, FR-41 | 1 |
| Enrutamiento de las 7 áreas sin catálogo | S | FR-43 | 3 |
| Escalamiento por riesgo mayor (14 criterios) | M | FR-44, FR-47 | 3 |
| Información confidencial: transferir | XS | FR-45 | 3 |

### Should

| Funcionalidad | Tamaño | Requisitos | Capa |
| --- | --- | --- | --- |
| Expiración de la aprobación | S | FR-25 | 1 (plazo de espera) |
| Condiciones de autonomía y V2 | S | FR-33 | 2 |
| Confirmación del solicitante (área ambigua o "Otro") | S | FR-36 | 2 |
| Mesas, política y mensajes editables en tablas | XS | FR-31 | 1 |
| Catálogo mínimo de Mantenimiento y de Accesos y seguridad | S | FR-41 | 4 |
| Desempate y ambigüedad entre áreas | S | FR-42 | 3 |
| Reasignación del agente antes del registro | S | FR-46 | 3 |
| Segunda empresa sintética (prueba de aislamiento) | S | NFR-30 | 4 |

### Could (Fase 2; se especificarán con FR al promoverlas)

F-1 cliente web por Webhook (M) · F-2 canal Telegram (S) · F-3 el agente corrige categoría o prioridad con un formulario (M) · F-4 memoria persistente (S) · F-5 calificación 1–5 tras el folio (XS) · F-6 túnel para el enlace de aprobación (S) · F-7 fotos y capturas como evidencia (M) · F-8 consulta de estado del ticket (M) · F-9 cliente tablet/móvil en Flutter para planta (XL, dividir) · F-10 activos y ubicación por QR (M) · F-11 reasignar un ticket ya registrado (M) · F-12 completar el catálogo de un área que hoy solo enruta (M por área) · F-13 orquestación por área, si NFR-33 no llega a 80 % (M) · F-14 alinear el catálogo a un estándar como ITIL 4 o ISO/IEC 20000 `[VALIDAR]` (M).

### Won't (este release)

- Integración con Remedy, ServiceNow, SAP PM u otro sistema real (Fase 3).
- Datos reales de empleados (Fase 3, tras NFR-29).
- WhatsApp y unión de identidad entre canales.
- Resolver fallas o ejecutar acciones técnicas.
- Roles de gestión del ciclo de vida del ticket y panel de métricas del prototipo (Fase 2–3).
- Clientes externos como solicitantes (Fase 3; en U3 el solicitante siempre es un empleado, Q20).

## 7. Fases y capas de construcción \[CHANGED\]

- **Fase 1 — Entrega U3 (26-nov-2026).** Lo Must y, si alcanza, lo Should. Meta: flujo funcionando de punta a punta en la mesa de TI, con evidencia para las secciones 1 a 5 del reporte.
- **Fase 2 — Reutilización y datos.** Los Could y la regla de promoción con evidencia real (NFR-25). Dependencia: Fase 1 estable; F-1 necesita que el Core acepte el esquema de FR-3 por webhook.
- **Fase 3 — Producto para empresa.** Sistema de tickets real, SSO y roles (NFR-27), alojamiento fuera de tu PC (NFR-28), revisión de privacidad (NFR-29) y cliente Flutter (F-9).

Dentro de la Fase 1, el plan v1 construye **de lo simple a lo complicado, por capas**. Cada capa debe quedar funcionando y con evidencia antes de empezar la siguiente. **El corte seguro de entrega es el final de la Capa 2**: con ella ya existen los cinco bloques de la rúbrica.

| Capa | Qué agrega | Sección de la rúbrica que cierra | Casos de prueba |
| --- | --- | --- | --- |
| 0. Entorno | Docker, n8n local, MCP, Data tables, credenciales | — | — |
| 1. Núcleo de TI por Chat (V1) | Guardian, emergencia, Orquestador, Validador, Clasificador, Completitud, Prioridad y SLA, Redactor, aprobación por Gmail, folio y registro, transferencia por correo, errores básicos | 1, 2 y 3 | T-01, 03, 04, 05, 07, 09, 11, 13, 15, 16, 18, 20 |
| 2. Cierre de rúbrica | `politica_autonomia` y V2, idempotencia, entrada por Gmail, espera creciente y cola manual, medición completa, confirmación del solicitante | 4 y 5 | T-02, 06, 14, 17, 19 |
| 3. Multi-área y riesgo mayor (opcional) | Verificar área, enrutamiento de 7 áreas, desempate, escalamiento de 14 criterios, confidencialidad, reasignación | Valor agregado | T-10, T-23 a T-37, A-01 a A-20 |
| 4. Visión de producto (idea) | Segunda empresa, folios concurrentes, catálogos mínimos de Mantenimiento y Accesos y seguridad, Flutter | Nada: se presenta como idea | T-21, T-22 |

**Orden de recorte si el tiempo aprieta:** primero la Capa 4; luego FR-46 (la reasignación queda como Rechazar con motivo); luego los criterios de escalamiento se reducen a ESC-P1, ESC-P3, ESC-D3 y ESC-L1, declarados como límite del prototipo (la transferencia y el 911 no se recortan); luego FR-25 y FR-36; luego FR-33 simplificado (solo prioridad y sensibilidad); como último recurso, Gmail como canal de entrada, conservándolo solo para aprobar.

**Cambio V1 → V2** (la rúbrica pide cambiar una sola cosa): V1 deja toda la tabla `politica_autonomia` en "aprobar"; V2 pasa "Impresión y periféricos" y "Software estándar" a "autónomo" editando esa tabla. El resto del flujo no cambia y las pruebas se repiten en ambas versiones.

**Casos de la tabla V1 → V2 con engaño obligatorio:** T-02, T-03, T-11, T-13, T-16 y T-18; T-17 es la falla recuperada.

## 8. Supuestos, dependencias, riesgos y preguntas abiertas

### 8.1 Supuestos (cada uno puedes vetarlo)

| ID | Supuesto |
| --- | --- |
| A1 | Ariadna es un producto con Core compartido y varios canales; el flujo de n8n es el Core más dos canales. |
| A2 | Hay un solo agente de TI aprobador en U3, con una cuenta de correo fija. |
| A3 | La política por defecto es "aprobar con la mesa"; la autonomía se activa por categoría (A17). |
| A4 | Una solicitud genera un ticket; los mensajes del mismo hilo antes del registro la completan. |
| A5 | Calendario por defecto de TI: lunes a viernes, 09:00 a 18:00, con 1 h de comida (8 h hábiles netas), zona America/Mexico\_City `[VALIDAR]`. Cada mesa puede tener su propio calendario. |
| A6 | Máximo 3 preguntas de seguimiento por solicitud `[PROPUESTA]`. |
| A7 | El catálogo de TI tiene 8 categorías con 1 a 3 subcategorías cada una (anexo H.1) `[PROPUESTA; Q32]`. |
| A8 | En Fase 1, un mensaje posterior al registro (seguimiento, consulta de estado) es fuera de alcance. En Fase 2 pasa a F-8. |
| A9 | Solo español. |
| A10 | Se usa una cuenta de Gmail dedicada a Ariadna. **En desarrollo local se usan las cuentas personales del usuario (E-6 del plan), con las salvaguardas del plan: la Capa 1 solo envía correo, solo datos sintéticos y se revoca el acceso al terminar el curso.** |
| A11 | Solo se aceptan correos de una lista de remitentes de prueba. |
| A12 | No hay acceso a un sistema de tickets real ni a su API. |
| A13 | Tiempo de espera de la aprobación: 24 h `[PROPUESTA]`. |
| A14 | El folio de 6 dígitos alcanza para ≤ 999 999 tickets por año, mesa y empresa; los códigos de empresa y de mesa tienen de 2 a 6 letras `[PROPUESTA]`. |
| A15 | El producto es multi-empresa: el segmento objetivo son empresas grandes con mesas de TI, mantenimiento y servicios generales. U3 sigue siendo el caso de TI que pide la rúbrica, con una empresa demo. |
| A16 | El cliente tablet/móvil es Fase 2–3, se construye en Flutter y usa el mismo Core por webhook. |
| A17 | Ariadna es **parcialmente autónoma**: lo de bajo riesgo se registra solo y lo demás pasa a una persona. La autonomía crece por promoción de categorías con evidencia (NFR-25). |
| A18 | Los casos de planta (Mantenimiento) y los de las demás áreas en U3 son sintéticos y solo demuestran que el Core es agnóstico al área. |
| A19 | En U3, la promoción de V2 es **demostrativa**: se hace con casos sintéticos y no es evidencia de que la categoría sea segura. La regla de NFR-25 rige para uso real. |
| A20 | En Fase 1 el aislamiento entre empresas es lógico (`empresa_id` y filtros), no de infraestructura. |
| A21 | Las 10 áreas son las de la empresa demo y cada una es una mesa. En U3: TI con catálogo, Mantenimiento y Accesos y seguridad con catálogo mínimo, y 7 áreas que solo enrutan. |
| A22 | Una solicitud pertenece a una sola área; si menciona dos, se atiende una y la otra se envía por separado (FR-42). |
| A23 | En U3 todas las áreas comparten un buzón de correo sintético (Q22); la tabla `mesas` guarda el contacto de cada área para mostrar la ruta. |
| A24 | La línea base de G3 es la simulación del anexo F con datos de la literatura (Q25). Los minutos orientan, no miden; el lado con Ariadna se mide con FR-30. |
| A25 | El solicitante siempre es un empleado, incluso en Atención al cliente (Q20). |
| A26 | El sistema real de tickets de cada área lo define cada empresa en `mesas.sistema_destino`; en U3 solo existen `tickets_remedy` (simulada) y el correo al contacto del área (Q12). |
| A27 | Una aprobación que llega después de la expiración (FR-25) se ignora y se avisa al usuario `[PROPUESTA]`. |
| A28 `[NEW]` | En la Capa 1 el canal es el Chat de n8n, `empresa_id` es fijo (`ALFA`) y el contacto del solicitante es un correo sintético fijo (`usuario.demo@alfa.example`). |
| A29 `[NEW]` | Los textos fijos que ve el usuario (secciones 2.3 y 2.4) viven en una tabla `mensajes` editable, sin tocar nodos. |

### 8.2 Dependencias

n8n local con Docker, con Data tables y nodos de Gmail y AI Agent · OAuth2 de Gmail · llave de Gemini · Nager.Date (pública, sin garantía de servicio) · PC encendida durante la demo · repositorio con acceso de lectura para el docente. Para Fase 2–3: un sistema de tickets de prueba y una mesa de planta real (Q12).

### 8.3 Riesgos

Los primeros 8 siguen la lista del formato de la rúbrica.

| ID | Riesgo | Prob. | Impacto | Control |
| --- | --- | --- | --- | --- |
| R-1 | Datos personales llegan a Gemini | Media | Alto | FR-5 ampliado, FR-19, NFR-12, RH y Finanzas como áreas sensibles, solo datos sintéticos (BR-12) |
| R-2 | Credenciales expuestas en JSON o capturas | Media | Alto | NFR-8, revisión previa, ocultar en capturas |
| R-3 | Permisos excesivos (OAuth amplio, cuenta personal) | Media | Medio | NFR-9; en la Capa 1 Gmail solo envía |
| R-4 | Información incorrecta (mala clasificación); un LLM con solo nombres de categoría puede rendir muy por debajo de un clasificador entrenado (anexo D.4, S3) | Alta | Medio | FR-14, FR-20, FR-33, NFR-13 |
| R-5 | Engaño o inyección por correo abierto o reenviado | Alta | Alto | FR-4, FR-6, FR-7, NFR-10 |
| R-6 | Acción irreversible sin aprobación (registrar y comprometer un SLA) | Baja con política "aprobar"; Media-Alta si se activa autonomía sin evidencia | Alto | BR-5, FR-32, FR-33, NFR-24, NFR-25 |
| R-7 | Cuota o costo (429) | Alta | Medio | FR-27, FR-28, NFR-3, NFR-4 |
| R-8 | Disponibilidad (PC apagada, Nager.Date caída) | Media | Medio | FR-16, NFR-6 |
| R-9 | Calendario: la entrega es el 26-nov y la Fase 1 es grande | Alta | Alto | Capas del plan y orden de recorte (sección 7) |
| R-10 | El enlace de aprobación apunta a `localhost:5678` y solo abre en la misma PC | Alta | Medio | Aprobar desde la PC en la demo; F-6 después |
| R-11 | Bucles de correo y respuestas automáticas | Media | Alto | FR-4, US-9 |
| R-12 | Duplicados por polling, reinicio o reintento | Media | Medio | FR-26, NFR-5 |
| R-13 | Pérdida de contexto de Simple Memory al reiniciar | Media | Bajo | Aceptado en Fase 1; NFR-7 en Fase 2 |
| R-14 | El token OAuth de Google caduca si la app está en modo de prueba | Media | Medio | `[VALIDAR]`; reautenticar antes de la demo |
| R-15 | Dos versiones divergentes de Ariadna (web y n8n) | Media | Medio | Core compartido; reglas de la sección 3 como fuente única |
| R-16 | Línea base del KPI de literatura y no medida | Alta | Medio | Presentar G1 y G3 como indicio, no como resultado; mismo modelo del anexo F (F.6) |
| R-17 | SLA ambiguo (días contra horas hábiles) | Baja (resuelto en BR-4) | Bajo | A5 |
| R-18 | Un ticket autónomo mal clasificado compromete un SLA equivocado | Media | Alto | FR-33, FR-36, NFR-25; auditoría posterior de la mesa |
| R-19 | Una emergencia o un escalamiento por riesgo mayor no se detecta y espera en la cola | Baja | Muy alto | FR-35, FR-44, NFR-23, BR-13, BR-18; revisión de las listas con seguridad y con el área legal `[VALIDAR]` |
| R-20 | La visión empresa/planta/móvil se cuela en U3 y se pierde la entrega | Alta | Alto | A15, A18; esos temas viven en Fase 2–3 |
| R-21 | Evidencia débil: papers de modelos clásicos, datos de mercado de fuentes comerciales | Media | Medio | Anexo D marca la confianza de cada dato |
| R-22 | Divergencia con el prototipo web, que siempre confirma con la persona | Media | Medio | FR-36 solo en área ambigua o "Otro" |
| R-23 | Fuga entre empresas | Baja en Fase 1; media después | Alto | BR-16, FR-39, FR-40, NFR-30 |
| R-24 | Folios repetidos si dos registros ocurren a la vez | Media | Medio | FR-23, NFR-31 |
| R-25 | La promoción demostrativa de V2 se lea como evidencia de seguridad | Media | Medio | A19; presentarla como demostración |
| R-26 | Áreas con límites difusos bajan la exactitud de ruteo; un ticket en el área equivocada es un rebote | Alta | Medio | BR-17, FR-42, FR-36, NFR-33, anexo E.2 |
| R-27 | Diez áreas disparan el alcance de U3 | Alta | Alto | FR-43 (siete áreas solo enrutan), Capa 1 solo TI, orden de recorte |
| R-28 | La línea base de literatura se lea como una medición de tu mesa | Media | Medio | Presentarla como referencia, con los límites del anexo F |
| R-29 | Un solo Orquestador para 10 áreas: punto único de falla y cuello de botella de exactitud (Q22) | Media | Medio | NFR-36, nodo Verificar área, Evaluar escalamiento fuera del agente (FR-47), FR-27 y FR-28, y la regla de pivote de Q28 |
| R-30 | Sobre-escalamiento: los criterios de BR-18 mandan a una persona casos comunes | Media | Medio | Política cerrada con exclusiones, evidencia literal, 5 controles en NFR-23, listas editables |
| R-31 | Escalamiento no detectado por jerga, faltas de ortografía o sinónimos que las listas no cubren | Media | Alto | Listas más señal del Orquestador, casos T-23 a T-31 y T-37, revisión con RH y jurídico `[VALIDAR]`, BR-15 |
| R-32 `[NEW]` | Ejecuciones colgadas con Chat "Send and Wait" si el usuario cierra la pestaña (reportes en n8n 2.9.4, confianza media) | Media | Medio | Mantener el chat abierto en las demos; FR-10 |
| R-33 `[NEW]` | La demo de la Capa 1 solo muestra TI y el multi-área se ve como promesa | Media | Medio | Mensaje de límite claro (sección 2.4); Capa 3 si hay tiempo; presentar la visión como idea |
| R-34 `[NEW]` | La detección de emergencia se prueba con listas escritas por el equipo: pasar las pruebas no demuestra cobertura del lenguaje real | Media | Alto | Declararlo como límite (R-31); revisión de las listas con seguridad `[VALIDAR]` |

**Riesgo abierto que se acepta en Fase 1:** R-13, porque la demo no depende de conversaciones que sobrevivan a un reinicio.

### 8.4 Preguntas abiertas (ninguna bloquea la construcción)

| ID | Pregunta | Mi propuesta |
| --- | --- | --- |
| Q33 `[NEW]` | **Los tres cambios 🔴 de esta revisión** (crítica → transferencia directa, áreas distintas de TI con mensaje de límite en la Capa 1, y preguntas en un solo ciclo) **y D-02 a D-06 del plan.** ¿Los confirmas? | Construir con estos valores y anotarlos en `docs/DECISIONES.md` mientras tanto |
| Q34 `[NEW]` | **Redacción de la aprobación (sección 2).** ¿Ajustas el texto del correo y los mensajes al usuario? | Usar estos textos; cambiarlos es editar la tabla `mensajes` |
| Q35 `[NEW]` | **Opción "Reasignar" en el correo.** ¿El formulario personalizado de "Send and wait" permite una lista de áreas? | Probarlo en la Capa 0; si no, usar Rechazar con motivo "área incorrecta: X" |
| Q32 | **Catálogo de TI, matriz, SLA y calendarios (anexo H).** ¿Los confirmas o los ajustas? | Construir con estos valores; cambiarlos es editar filas (FR-31) |
| Q5 | `[COMPLETAR]`: nombre de la institución del servicio social, hora límite de la entrega y lista de remitentes de prueba (FR-4, A11). | Usar un nombre genérico y una cuenta de prueba hasta tenerlos |
