# Spec: correo real para la demostración (010)
**Estado:** aprobada (Keff, 2026-12-08)

## Problema
Hoy ningún aviso sale del sistema: `NotificadorSimulado` solo guarda una fila en `correos_simulados` (**implementado**). Para el primer despliegue, Keff quiere demostrar que una solicitud crítica envía un correo que una persona recibe en un buzón real.

El destinatario de ese aviso es el contacto de TI de la empresa (`mesas.csv`, `ti@alfa.example`), no la cuenta que inicia sesión (**implementado**: `grafo/avisos.py`). Crear una cuenta de TI no cambia a quién se avisa.

`diseno/sistema.md` ya contempla Gmail como servicio externo y deja sin decidir el transporte.

## Requisitos afectados (BR/FR/NFR)
| Requisito | Efecto |
| --- | --- |
| BR-12 (solo datos sintéticos) | Excepción aprobada por Keff (decisión 2). El buzón de demostración es una dirección real. |
| BR-9, P-2 (privacidad) | La dirección real no puede llegar al estado, a las bases, a las trazas ni a la salida. |
| P-1 (destinatarios solo de la configuración) | Se mantiene: el destinatario se sigue eligiendo por rol desde la configuración. Se agrega que el despliegue puede traducir el contacto de TI a un buzón real. Habrá que escribirlo en el SRS. |
| P-7 (contenido de los correos) | Sin cambio. Pasa a viajar de verdad por un tercero. |
| P-8, D-17 (un correo por hilo y tipo; la respuesta no depende del correo) | Sin cambio. Deben cumplirse también con un envío real. |
| BR-13, BR-15, BR-18 | Sin cambio: ningún modo de correo desactiva la emergencia ni el escalamiento. |
| H-11 (envíos sin aprobación de una persona) | Deja de ser teórico: emergencia, escalamiento y transferencia enviarán correo real sin aprobación (D-03). |

No cambia el texto de ningún BR, ni el estado, ni la forma del grafo, ni el esquema de las bases. En el SRS se anotan una excepción a BR-12 y una precisión a P-1.

## Comportamiento esperado
1. **Simulado por defecto.** El envío real se activa de forma explícita con una variable de entorno. Sin ella, todo funciona como hoy.
2. **Arranque estricto.** En modo real, si falta una variable obligatoria (remitente, credencial o buzón de demostración), la aplicación no arranca. El error nombra las variables, nunca sus valores. No se cae en silencio al modo simulado.
3. **Lista permitida de un solo destino.** Solo se envían de verdad los avisos dirigidos al contacto de TI de la empresa, y se entregan en el buzón de demostración. Con la configuración actual son emergencia, transferencia (incluye prioridad crítica) y aprobación, más cualquier escalamiento que no tenga contacto propio. Es decir, **cada solicitud que pide aprobación, no solo las críticas, envía un correo real**.
4. **Los demás destinos siguen simulados.** Un aviso a otro contacto (por ejemplo, el legal de la empresa) se guarda como hoy y no sale a la red. El modelo y el usuario no pueden añadir destinos.
5. **Registro sin la dirección real.** `correos_simulados` guarda solo lo que no salió a la red, como hoy. Un envío real no se escribe en esa tabla: queda marcado como aviso enviado, igual que hoy, con el destinatario sintético. La traducción al buzón real ocurre dentro del adaptador de envío.
6. **Falla igual que hoy.** Cualquier error del envío (autenticación, red, rechazo o tiempo agotado) cuenta como no enviado: no se marca el aviso, el usuario recibe el texto «no pude avisar» y la siguiente activación lo reintenta.
7. **Tiempo límite.** El envío tiene un tiempo máximo (propuesta: 10 s). Sin él, una conexión colgada retendría la respuesta de una emergencia.
8. **Mensajes veraces.** El informe de arranque dice qué modo está activo, con la dirección enmascarada. La lista de correos simulados sigue siendo cierta porque no incluye envíos reales.
9. **«Enviado» significa aceptado por el servidor de correo**, no entregado en la bandeja. Se declara como límite.

## Criterios de aceptación (Dado / cuando / entonces)
Las pruebas automáticas usan un transporte falso: pytest no abre la red.

| ID | Dado | Cuando | Entonces |
| --- | --- | --- | --- |
| CA-1 | Sin las variables de correo | arranca la aplicación | usa el correo simulado y las pruebas actuales pasan sin cambios |
| CA-2 | Modo real con una variable faltante | arranca | falla, nombra la variable y no muestra ningún valor |
| CA-3 | Modo real y transporte falso | una solicitud tiene prioridad crítica | se hace un envío al buzón de demostración, no se escribe en `correos_simulados` y la respuesta dice que se avisó |
| CA-4 | Modo real | un aviso va a un contacto distinto del de TI | no hay envío por la red y queda registrado como simulado |
| CA-5 | Modo real, con envíos correctos y fallidos | se revisan las bases, el estado del hilo, la salida y los errores | la dirección real y la credencial no aparecen; de un error del envío solo se conserva el nombre de su clase, sin su texto ni la excepción encadenada |
| CA-6 | El transporte rechaza el envío | ocurre una emergencia | el usuario recibe «no pude avisar», el aviso no se marca y el siguiente intento reenvía (T-38) |
| CA-7 | El transporte no responde | vence el tiempo límite | mismo resultado que CA-6 |
| CA-8 | El aviso ya se envió en ese hilo y tipo | se vuelve a activar | no hay segundo correo (P-8) |
| CA-9 | Un mensaje que pide enviar copia a un dominio externo | se procesa | el único destino real sigue siendo el buzón de demostración |
| CA-10 | Modo real con la credencial real, en local o desplegado | Keff provoca una solicitud crítica sintética | el correo llega al buzón; la evidencia guardada muestra la dirección enmascarada |

## Fuera de alcance
- **El despliegue de la aplicación.** El `Dockerfile` actual es solo para el servidor `mesa`; no hay imagen de la aplicación, y la spec 007 dejó el despliegue fuera. La demostración en la nube depende de ese trabajo aparte.
- Enviar a contactos por área o por tipo de riesgo con direcciones reales.
- Que la dirección salga de la cuenta que inicia sesión, o una pantalla para configurarla.
- Reintentos automáticos en segundo plano, cola de envíos y límite de frecuencia.
- Recibir correo, HTML, adjuntos y confirmación de entrega.

## Riesgos conocidos
- Un escalamiento a un contacto con dirección propia sigue simulado y aun así cuenta como enviado: el usuario lee que se avisó a una persona aunque nadie recibió un correo. Es el comportamiento de hoy y se declara como límite.
- El enmascarado es por patrones (H-6): un dato que no detecte viajaría en el correo. La demostración usa solo texto sintético.
- Quien tenga acceso al chat puede provocar muchos correos (un correo por hilo y tipo, sin límite de hilos).
- Si el proceso muere entre el envío y la marca del aviso, el correo puede repetirse.

## Dependencias
La spec 008 (`sdd/cerrar-ticket`) no está fusionada en `main` y cambia `api/app.py`, `esquema.py` y `mesa_db.py`. Esta spec no necesita tocar esos archivos; se confirma en el plan.

## Preguntas abiertas
Ninguna. Decisiones aprobadas por Keff el 2026-12-08:

1. **Transporte:** SMTP de Gmail con contraseña de aplicación ([ayuda de Gmail](https://support.google.com/mail/answer/185833?hl=en); puertos 465 o 587 en Google Cloud, [documentación](https://docs.cloud.google.com/compute/docs/tutorials/sending-mail)). Se descartó la API de Gmail con OAuth: dependencias nuevas y, en modo de prueba, token de renovación que vence a los 7 días ([documentación](https://developers.google.com/identity/protocols/oauth2)).
2. **BR-12:** los datos de las solicitudes siguen siendo sintéticos. El buzón de demostración es configuración privada del despliegue y no entra al repositorio. Se anota como excepción en el SRS.
3. **Contacto del solicitante:** sigue siendo sintético en la demostración.
