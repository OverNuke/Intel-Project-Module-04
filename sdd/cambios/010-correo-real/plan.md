# Plan: correo real para la demostración (010)
**Estado:** aprobado (Keff, 2026-12-08)

## Diseño (estado, nodos, aristas, herramientas)
No cambian el estado, los nodos, las aristas, las herramientas ni el esquema de las bases. Cambia solo qué objeto cumple el puerto `Notificador` (`grafo/puertos.py`).

### Variables de entorno
| Variable | Valor | Obligatoria |
| --- | --- | --- |
| `ARIADNA_CORREO` | `simulado` (por defecto) o `real`. Otro valor: no arranca | No |
| `ARIADNA_SMTP_USUARIO` | Dirección de la cuenta que envía | Con `real` |
| `ARIADNA_SMTP_CLAVE` | Contraseña de aplicación de esa cuenta | Con `real` |
| `ARIADNA_CORREO_DEMO` | Buzón que recibe los avisos de TI | Con `real` |

Con `simulado`, las otras tres se ignoran. Servidor (`smtp.gmail.com`), puerto (465) y tiempo límite (10 s) son constantes del código.

### Adaptador nuevo: `infraestructura/notificador_smtp.py`
`NotificadorSmtp` recibe el notificador simulado, el contacto de TI de la configuración, las credenciales, el buzón de demostración, la función que abre la conexión (para inyectar un transporte falso) y una función `anotar` para los fallos (en `src/` no se permite `logging`).

`enviar(correo)`:
1. Si `correo.destinatario` no es `config.contacto_ti`, delega en el notificador simulado y termina.
2. Arma un `email.message.EmailMessage`: `From` es la cuenta que envía, `To` es el buzón de demostración; asunto y cuerpo no cambian.
3. Envía con `smtplib.SMTP_SSL`, con `context=ssl.create_default_context()` (verifica el certificado) y `timeout=10`.
4. Cualquier excepción se convierte en `ErrorDeEnvio(nombre_de_la_clase)` con `from None`. `enviar_aviso_unico` solo captura `ErrorDeEnvio`: otra excepción haría perder la respuesta de una emergencia (D-17).
5. Anota `correo: envío fallido (<clase>)`. Sin esto, un fallo de credencial no dejaría ninguna pista.

La contraseña se usa sin espacios (Google la muestra en grupos de cuatro).

### Composición y mensajes
- `composicion.py`: valida las variables **antes** de abrir bases o conexiones; con `real` envuelve al notificador simulado. La línea «correo: SIMULADO…» pasa a depender del modo y muestra el buzón enmascarado.
- `consola.py`: la línea «Límite declarado: el correo es SIMULADO…» pasa a depender del modo. una lista nueva, `DATOS_DE_CORREO`, con `ARIADNA_SMTP_CLAVE`, `ARIADNA_SMTP_USUARIO` y `ARIADNA_CORREO_DEMO`, que `Salida` oculta igual que `SECRETOS` (ajuste tras la aprobación: `test_consola.py` fija el contenido exacto de `SECRETOS` y no se modifica). `Salida` es el único enmascarado de la consola y del error estándar de la API.

### Archivos
| Archivo | Cambio |
| --- | --- |
| `backend/src/ariadna/infraestructura/notificador_smtp.py` | Nuevo |
| `backend/src/ariadna/composicion.py`, `consola.py`, `api/fabrica.py` | Selección del modo, mensajes, enmascarado y destino del aviso de fallo |
| `backend/tests/` | Pruebas nuevas |
| `backend/.env.example` | Ya lo editó Keff en el árbol principal, sin commit; esta rama no lo toca |
| `README.md`, sección «Configuración» | Cómo activar el modo real |
| `requisitos/SRS-logica-negocio.md` | Excepción a BR-12 y precisión a P-1 |
| `diseno/sistema.md` | Cierra «API de Gmail o SMTP» |

No se tocan `api/app.py`, `esquema.py` ni `mesa_db.py`, así que el código no choca con la spec 008. Dependencias nuevas: ninguna.

## Alternativa descartada y por qué
- **Reemplazar `contacto_ti` por la dirección real al arrancar.** Es menos código, pero la dirección quedaría en `Correo.destinatario` y de ahí podría llegar a las bases y a las trazas (CA-5).
- **API de Gmail con OAuth.** Dependencias nuevas y tokens que vencen en modo de prueba.
- **Enviar en un hilo aparte con plazo total.** El hilo abandonado podría entregar el correo después de decir «no pude avisar».

## Riesgos y cómo volver atrás
- **Precisión sobre el tiempo límite (spec, punto 7):** los 10 s de `smtplib` valen por cada operación de red, no para el envío completo. En el peor caso la respuesta tarda más de 10 s. Aprobar este plan acepta ese límite.
- El envío es síncrono: suma latencia a la respuesta que dispara el aviso.
- `.env.example` está en una ruta que los permisos del asistente no dejan leer. Keff verifica que no tenga valores reales antes de cualquier commit: el repositorio es público.
- `README.md` tiene cambios sin commit en `main` y la spec 008 puede tocar el README o el SRS (no comprobado): posible conflicto de texto al fusionar.
- Con `ARIADNA_CORREO=real` en `.env`, cualquier ejecución manual con ese archivo envía correo real.
- **Volver atrás:** `ARIADNA_CORREO=simulado` (o quitar la variable) y reiniciar. No hay migración. Si la contraseña se expone, se revoca en la cuenta de Google.

## Pruebas
Prueba que falla primero. pytest usa un transporte falso y no abre la red; las pruebas actuales no se modifican.

| Criterio | Prueba |
| --- | --- |
| CA-1 | Sin variables se compone `NotificadorSimulado` |
| CA-2 | Falta cada variable, y un modo inválido: `ConfiguracionDeEntorno` que nombra sin valores |
| CA-3 | Prioridad crítica: un mensaje al buzón falso, ninguna fila simulada, respuesta de avisado |
| CA-4 | Destinatario distinto: cero conexiones y una fila simulada |
| CA-5 | Excepción falsa cuyo texto contiene la dirección y la clave: no aparecen en errores, salida ni bases |
| CA-6, CA-7 | Rechazo y `TimeoutError`: «no pude avisar», sin marca, el siguiente intento reenvía |
| CA-8 | Segunda activación: un solo envío |
| CA-9 | Mensaje que pide copia externa: el único destinatario es el buzón |
| CA-10 | Manual, desde el worktree y con `--env-file` apuntando al `.env` del árbol principal (el archivo no se copia). Evidencia en `diseno/evidencia/`, con la dirección enmascarada |

Además: una prueba de que la conexión se abre con tiempo límite y verificación de certificado.
