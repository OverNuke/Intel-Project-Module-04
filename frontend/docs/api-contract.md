# Contrato del frontend con el backend (`Api`)

**Estado:** diseñado y **probado solo contra el cliente simulado** (`src/api/mock-api.ts`). No hay backend HTTP todavía (Q-04 de `preguntas-abiertas.md`). Este documento dice **qué espera el frontend**, no qué debe decidir el backend: las reglas de aprobación, vencimiento y folio (BR-6, BR-7, BR-11, FR-25, D-03) son del backend y de `requisitos/SRS-logica-negocio.md`. Si este contrato empieza a definirlas, el cambio pasa a SDD.

La fuente de verdad de los tipos es `src/domain/` (TypeScript); la interfaz es `src/api/api.ts`. Cuando exista el backend solo cambia la implementación de `Api`; ninguna pantalla se toca.

## Operaciones

| Operación | Entrada | Salida | Errores |
| --- | --- | --- | --- |
| `listarPorAprobar()` | — | `Solicitud[]`, el que vence antes primero | `ErrorDeApi` → la lista muestra «No pudimos cargar las solicitudes por aprobar.» y «Reintentar» |
| `leerBorrador(id)` | id del borrador | `Borrador` o `null` si no existe | `null` → se vuelve a la lista |
| `aprobar(id)` / `rechazar(id)` | id | `Resultado` | `ErrorDeApi` → la ventana sigue abierta, no se decide nada y se avisa |
| `leerResultado(id)` | id | `Resultado` o `null` si aún no hay decisión | `null` → se vuelve a la lista |
| `leerHilo(hilo)` | id del hilo | `Hilo` | — |
| `enviarMensaje(hilo, texto, { adjuntos?, signal? })` | texto del usuario | `Hilo` completo, ya con la respuesta | `AbortError` si se detuvo; `ErrorDeApi` → se conserva el texto y se avisa |
| `detener(hilo)` | id del hilo | `Hilo` en su estado anterior | — |
| `adjuntar(hilo, archivo)` | `{ name, type, size }` | `{ nombre }` | — |

## Lo que el frontend espera de los datos

- **El frontend no decide nada de negocio.** Muestra lo que recibe: la prioridad, la fecha límite, el folio y el estado del hilo vienen calculados (BR-3, BR-5). Que el modelo proponga y las reglas decidan es del backend.
- **Una sola decisión por borrador.** Si el backend recibe una segunda, responde `Resultado` de tipo `ya_decidida` (con la decisión, el folio si lo hubo y un texto de «cuándo»). El frontend la muestra tal cual; la pantalla además evita enviar dos veces con un doble clic.
- **Resultados:** `aprobada { folio }`, `rechazada`, `llego_tarde`, `ya_decidida { decision, folio?, cuando }`. El folio llega **solo** con `aprobada` o con `ya_decidida` aprobada. Antes de aprobar, el hilo trae una referencia provisional (`datos.referencia`), nunca un folio (BR-11).
- **Fechas** en ISO 8601 con zona. El frontend las muestra en America/Mexico_City.
- **Tiempo restante:** `Solicitud.venceEn` es el instante de vencimiento; el frontend calcula «Vence en …» con su reloj. Si el reloj del equipo difiere del servidor, el texto será impreciso: pendiente de decidir si el backend manda también la hora del servidor.
- **Hilo:** `estado` es uno de los 17 de `ESTADOS_DE_HILO`; `mensajes` trae el contenido ya **enmascarado**; `opciones` son las pastillas de respuesta; `avisoFijo` («emergencia» o «escalamiento») no se quita una vez puesto (BR-15); un hilo `hilo_cerrado` no se reabre.
- **Datos personales (BR-9, P-2):** el frontend **no** envía ni espera datos personales sin enmascarar. Las marcas llegan como `[NOMBRE]`, `[TEL]`, `[EXT]`, `[CORREO]`, `[EMPLEADO]`, `[RFC]`, `[CURP]`, `[NSS]`, `[CLABE]`, `[TARJETA]`, `[CLAVE]`; el cliente las convierte en chips y nunca intenta recuperar el valor. No se guarda texto del usuario en `localStorage` ni `sessionStorage` (hay una prueba).
- **El texto del usuario es un dato (BR-10):** siempre se escapa al pintarlo; nunca se interpreta como HTML ni como instrucción.
- **Adjuntos:** PNG o JPG, hasta 5 MB. La validación del cliente es solo de comodidad; el backend debe validar de nuevo. Una imagen puede traer datos personales: es el riesgo abierto Q-13.

## Lo que este contrato no define

- Rutas HTTP, autenticación, paginación, esquemas JSON ni códigos de error: dependen del backend (Q-04).
- Cómo se calcula la prioridad, cuándo vence un borrador ni cuándo nace el folio.
- Cuándo se manda el aviso al usuario.

## Cliente simulado (solo pruebas y diseño)

`crearApiSimulada({ escenario })` sirve los datos del canvas. Escenarios por URL: `?escenario=normal | vacia | error | lento | tarde | ya-decidida`. **Es un doble de prueba**, no la lógica de Ariadna: no implementa BR-11 ni FR-25; solo lleva un folio consecutivo desde `ALFA-TI-2026-000123` para que las pantallas tengan qué mostrar. Los datos son sintéticos (BR-12).
