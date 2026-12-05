# Pantallas de la v1 que faltan en el prototipo (brief para Claude Design)
**Estado:** propuesta · **Fecha:** 2026-12-05 · Relacionado: `odd/tasks/frontend-prototipo.md` (S6, S7, S13)

Qué se pide: diseñar dos cosas que el prototipo no tiene, con el sistema de diseño TicketGuía AI v1.5.2 (`banco-contexto/diseno-ui/ticketguia/`): **A)** la pantalla donde el agente de la mesa aprueba o rechaza un borrador y **B)** los estados del chat del usuario después de enviar. Todo con «Datos de ejemplo»; nada se envía a un sistema real.

Reglas del sistema que aplican: una sola acción primaria por vista; estado siempre con icono y texto, nunca solo color; deshabilitar con `aria-disabled` y una razón visible; un solo card invertido por vista como máximo; es-MX; foco visible y sin desplazamiento horizontal a 1920, 1440 y 1366 px.

## A) Aprobación de la mesa
**Quién:** agente de la mesa de TI. **Qué decide:** aprobar o rechazar. No edita el borrador, no asigna ni reasigna (la reasignación no se construyó, SRS D-53).

### A1 Lista «Solicitudes por aprobar»
- Una fila por borrador: **referencia provisional**, resumen, categoría, prioridad (pastilla de estado con icono), «Vence en» (plazo de 24 h, con icono de reloj) y estado.
- Orden: el que vence antes, primero (supuesto).
- Vacío: icono grande y una línea, «No hay solicitudes por aprobar.»
- Tocar una fila abre el detalle (A2).

### A2 Detalle del borrador
Muestra exactamente lo que fija el SRS FR-20, en este orden: Categoría, Subcategoría, Impacto, Urgencia, Prioridad, Fecha límite, Resumen y Descripción. Más la referencia provisional y «Vence en».
- **No muestra** el contacto del solicitante ni el texto original: el borrador solo lleva texto enmascarado (SRS §2.4 final, BR-9). Los datos enmascarados se ven como marcas, no como valores.
- Prioridad y fecha límite son de solo lectura: las calculan reglas, no el modelo (BR-3).

Acciones:
- **Aprobar** (primaria). Al aprobar nace el folio, con el formato `{EMPRESA}-{MESA}-{AAAA}-{NNNNNN}`, y el usuario recibe el aviso de aprobado.
- **Rechazar** (secundaria). Pide una confirmación que nombra la consecuencia: «El ticket no se registrará y avisaremos al usuario». Un motivo opcional queda como pregunta abierta (el SRS FR-30 habla de «motivo de rechazo», pero hoy la decisión no lo recibe).
- Cerrar la pantalla **no** decide: solo una aprobación o un rechazo explícitos cuentan; lo demás expira (SRS D-51).

### A3 Resultado de la decisión
| Situación | Qué ve la persona de la mesa |
| --- | --- |
| Aprobada | «Registrada con el folio {folio}» (texto propuesto) |
| Rechazada | «Rechazada. El usuario ya recibió el aviso» (texto propuesto) |
| Llegó tarde | La decisión se ignoró porque el plazo venció (SRS P-21: la mesa debe saberlo) |
| Ya decidida | Nadie puede decidir dos veces: muestra el resultado anterior |
Otros estados de la pantalla: cargando, error al cargar con una acción para reintentar, y borrador que ya no espera aprobación.

## B) Estados del chat tras enviar
El usuario pulsa «Enviar solicitud» y la solicitud pasa **a aprobación**. Mientras la mesa decide, la vista muestra una «Referencia provisional» y dice que la solicitud está en revisión; **no** la llama folio. Si se rechaza o vence, la referencia se libera. El folio aparece solo cuando se aprueba. Los textos viven en el backend y pueden cambiar; esta es la versión del SRS, que se usa literal:

| Situación | Texto |
| --- | --- |
| Pregunta de seguimiento (ejemplo) | «¿Desde cuándo no puedes conectarte a la VPN?» |
| En revisión | «Tu solicitud está completa. Un agente de TI la revisará y te aviso el resultado.» |
| Aprobada | «Listo, registré tu solicitud. Folio: {folio}. Prioridad: {prioridad}. Fecha límite de atención: {fecha_limite}. Un agente de TI la atenderá.» |
| Rechazada | «Un agente de TI revisó tu solicitud y no la registró. Si falta algo, envía una nueva solicitud con más detalle y la reviso de nuevo.» |
| Sin respuesta en 24 h | «Tu solicitud sigue en revisión y todavía no tiene folio. Si es urgente, comunícate directamente con la mesa de TI.» |
| **Emergencia** | «Esto parece una emergencia. Si hay alguien en peligro, llama ahora al 911 y a la ext. {numero_interno}. Ariadna no atiende emergencias; ya avisé a una persona.» |
| **Escalamiento** | «Tu caso describe {tipo}, así que lo pasé de inmediato a {contacto}. Una persona te contactará. Por favor no compartas datos personales ni confidenciales por este canal.» |
| Prioridad crítica | «Tu solicitud es crítica, así que la pasé de inmediato a una persona de TI. Te contactarán.» |
| Preguntas agotadas | «No pude reunir todo lo necesario. Pasé tu solicitud a una persona del área con lo que ya me contaste; te contactarán.» |
| Pidió hablar con una persona | «Claro. Pasé tu solicitud a una persona del área; te contactarán.» |
| Información confidencial | «Por favor no compartas datos confidenciales por este canal. Pasé tu solicitud a una persona del área para que te atienda.» |
| Falla del modelo | «Tuve un problema técnico al procesar tu solicitud. Ya avisé a una persona del área para que la revise.» |
| Área distinta de TI | «En esta versión solo atiendo solicitudes de TI. Para este tema comunícate directamente con el área correspondiente.» |
| Fuera de alcance | «No puedo ayudarte con eso. Atiendo incidentes y solicitudes de las áreas de la empresa; si necesitas algo de ese tipo, cuéntame qué ocurre.» |
| Mensaje bloqueado | «No pude procesar ese mensaje. Por favor describe tu problema o solicitud sin incluir contraseñas ni instrucciones para mí.» |
| Hilo cerrado | «Esa solicitud ya está cerrada. Si necesitas algo más, inicia una solicitud nueva.» |

Reglas de esta sección:
- Emergencia y escalamiento **no se pueden ocultar, acortar ni quitar** (SRS BR-15): el 911 y la extensión se ven sin desplazarse y sin abrir nada. El aviso de emergencia no pide aprobación ni confirmación.
- Cada mensaje: máximo 80 palabras y una sola pregunta (SRS FR-24).
- Una pastilla de opción se envía igual que un mensaje escrito: no se salta la evaluación de riesgo (S5).
- No hay estado «Reasignada a otra área»: esa función no se construyó (SRS D-53).

## Fuentes
- SRS: §1.1, §2.3, §2.4, §3.2 (mensajes de emergencia y escalamiento), FR-20 a FR-25, BR-6, BR-9, BR-11, D-51, D-53, P-21.
- Backend: `dominio/mensajes.py` (`espera_aprobacion`, `hilo_cerrado`, `correo_aprobacion`), `aplicacion/decidir_aprobacion.py`, `aplicacion/ver_estado.py`.
- Sistema de diseño: `banco-contexto/diseno-ui/ticketguia/README.md` (decisiones fijas y componentes).
