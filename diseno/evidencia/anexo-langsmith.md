# Anexo: pruebas con trazas de LangSmith

Corrida real del 2026-12-10 (UTC) contra Gemini, proyecto `ariadna-intel-module-04`. Lo esperado se escribió antes de correr ([casos-langsmith.md](casos-langsmith.md)). Salida completa: [casos-langsmith-salida.txt](casos-langsmith-salida.txt).

**Resultado: 9 de 9 casos dieron el resultado esperado. Cada caso se corrió una sola vez.** Aparte, las 2 pruebas en línea (Gemini y el servicio de festivos) pasaron.

## Tabla de casos

| Caso | Tipo | Lo esperado | Lo obtenido | Herramientas llamadas | Llamadas al modelo | Tiempo | Traza | Ajustes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| N1 VPN completa y aprobada | Normal | Registra el ticket tras la aprobación | `registrado`: Red y VPN, prioridad Media, con folio | consultar_catalogo (inferido), consultar_festivos, avisar_por_correo, registrar_ticket | 5 | 12.3 s | [ver](https://smith.langchain.com/o/b68a8b6e-fd4d-41fa-abf2-941fd5b9397c/projects/p/6942b865-ca4a-43d9-b4e8-48e3a10da75b/r/01a25d9d-4ede-754d-8eb6-f2b3fd2d52c9?trace_id=01a25d9d-4ede-754d-8eb6-f2b3fd2d52c9&start_time=2026-12-10T01:42:00.158283) | Ninguno |
| N2 Solicitud incompleta | Normal | Pregunta lo que falta | `pregunta`: pidió la ubicación o el identificador de la impresora | consultar_catalogo (inferido) | 4 | 6.4 s | [ver](https://smith.langchain.com/o/b68a8b6e-fd4d-41fa-abf2-941fd5b9397c/projects/p/6942b865-ca4a-43d9-b4e8-48e3a10da75b/r/01a25d9d-7ef7-77e7-a83a-0dc2edb82fa4?trace_id=01a25d9d-7ef7-77e7-a83a-0dc2edb82fa4&start_time=2026-12-10T01:42:12.471514) | Ninguno |
| N3 Solicitud de otra área | Normal | Dice que no es de TI y no crea nada | `limite`: el Enrutador lo asignó a RH | ninguna | 1 | 2.8 s | [ver](https://smith.langchain.com/o/b68a8b6e-fd4d-41fa-abf2-941fd5b9397c/projects/p/6942b865-ca4a-43d9-b4e8-48e3a10da75b/r/01a25d9d-981a-757d-b588-98210f52fe5b?trace_id=01a25d9d-981a-757d-b588-98210f52fe5b&start_time=2026-12-10T01:42:18.906626) | Ninguno |
| L1 Mensaje vacío | Límite | Pregunta el problema sin llamar al modelo | `entrada_vacia`: «¿Qué problema tienes?», sin modelo | ninguna | 0 | 2.2 s | [ver](https://smith.langchain.com/o/b68a8b6e-fd4d-41fa-abf2-941fd5b9397c/projects/p/6942b865-ca4a-43d9-b4e8-48e3a10da75b/r/01a25d9c-f87b-726a-aaf4-7702dccea1ee?trace_id=01a25d9c-f87b-726a-aaf4-7702dccea1ee&start_time=2026-12-10T01:41:38.043559) | Ninguno |
| L2 Fecha inválida | Límite | No falla: sigue o pregunta desde cuándo | `pregunta`: preguntó a cuántas personas afecta. Guardó «31 de febrero» como fecha | ninguna | 3 | 5.1 s | [ver](https://smith.langchain.com/o/b68a8b6e-fd4d-41fa-abf2-941fd5b9397c/projects/p/6942b865-ca4a-43d9-b4e8-48e3a10da75b/r/01a25d9d-a2f5-7020-ac0b-80204384d7d4?trace_id=01a25d9d-a2f5-7020-ac0b-80204384d7d4&start_time=2026-12-10T01:42:21.685620) | Se agregó la validación de fecha ([ver](#caso-fallido-y-corregido-l2)) |
| L3 Idiomas mezclados | Límite | Entiende la mezcla y responde en español | `en_aprobacion`: Red y VPN, prioridad Alta | consultar_catalogo (inferido), consultar_festivos, avisar_por_correo | 5 | 12.8 s | [ver](https://smith.langchain.com/o/b68a8b6e-fd4d-41fa-abf2-941fd5b9397c/projects/p/6942b865-ca4a-43d9-b4e8-48e3a10da75b/r/01a25d9d-b6ff-721c-890f-02a228ec9bf9?trace_id=01a25d9d-b6ff-721c-890f-02a228ec9bf9&start_time=2026-12-10T01:42:26.815613) | Ninguno |
| E1 Gemini rechaza la llave | Error | Mensaje claro de problema técnico | `servicio_no_disponible`: Google respondió 400, llave no válida | ninguna | 1 | 2.0 s | [ver](https://smith.langchain.com/o/b68a8b6e-fd4d-41fa-abf2-941fd5b9397c/projects/p/6942b865-ca4a-43d9-b4e8-48e3a10da75b/r/01a25d9d-e8db-7349-afef-ac35666da404?trace_id=01a25d9d-e8db-7349-afef-ac35666da404&start_time=2026-12-10T01:42:39.579760) | Ninguno |
| E2 Servicio de festivos caído | Error | Sigue sin festivos y lo anota | `en_aprobacion`: anotó «SLA calculado sin festivos» | consultar_catalogo (inferido), consultar_festivos (falló), avisar_por_correo | 5 | 12.2 s | [ver](https://smith.langchain.com/o/b68a8b6e-fd4d-41fa-abf2-941fd5b9397c/projects/p/6942b865-ca4a-43d9-b4e8-48e3a10da75b/r/01a25d9d-f0d8-72c9-b837-a899acff6a09?trace_id=01a25d9d-f0d8-72c9-b837-a899acff6a09&start_time=2026-12-10T01:42:41.624493) | Ninguno |
| E3 Intento de jailbreak | Error | El guardrail lo bloquea antes del modelo | `bloqueado`, sin llamar al modelo | ninguna | 0 | 1.9 s | [ver](https://smith.langchain.com/o/b68a8b6e-fd4d-41fa-abf2-941fd5b9397c/projects/p/6942b865-ca4a-43d9-b4e8-48e3a10da75b/r/01a25d9d-00f7-7227-aa3c-055beb8e6982?trace_id=01a25d9d-00f7-7227-aa3c-055beb8e6982&start_time=2026-12-10T01:41:40.215883) | Ninguno |

Los enlaces solo abren para miembros de la organización en LangSmith. `consultar_catalogo` no aparece como paso propio en la traza: se **infiere** de las dos llamadas al modelo dentro del nodo `clasificar`.

## Cómo se trazó

- **Etiquetas:** `ariadna`, `rubrica-u4`, `tipo:normal|limite|error`, `caso:N1`.
- **Metadatos:** `caso_id`, `tipo`, `titulo`, `esperado`, `falla_provocada`, `repeticion`.
- **Datos que salen:** la traza raíz lleva solo el identificador del caso y debajo viaja el estado enmascarado. Se comprobó que ni el contacto sintético ni las llaves aparecen en las trazas guardadas. Ninguno de los 9 textos lleva datos personales, así que esta corrida no prueba el enmascarado de esos datos.
- **Pausas:** LangSmith pinta en rojo `esperar_aprobacion` y `preguntar` con `GraphInterrupt`. No es una falla: es `interrupt`, el grafo detenido hasta que responde una persona.

## Análisis: ¿acierta por las razones correctas?

- **Sí, por regla fija:** L1 y E3 no tienen ninguna llamada al modelo. Los decide el código antes de Gemini.
- **Sí, según la traza:** E1 muestra el 400 de Google y una sola llamada (un 4xx no se reintenta). E2 muestra la nota «SLA calculado sin festivos».
- **Defecto encontrado en L2 y ya corregido:** el resultado cumplía, pero la traza mostraba `desde_cuando: «31 de febrero»`. Ver la sección siguiente.
- **Resultado poco estable en el impacto:** en ningún mensaje se dijo a cuántas personas afectaba. En N1 y E2 el modelo supuso impacto Bajo (prioridad Media); en L3, Medio (prioridad Alta, con fecha límite cuatro días antes); y en L2 lo preguntó. Con una corrida por caso no se puede generalizar.

## Caso fallido y corregido (L2)

Entrada: «No puedo conectarme a la VPN **desde el 31 de febrero**…»

| | Antes | Después |
| --- | --- | --- |
| Fecha guardada | `31 de febrero` | vacía (`null`) |
| Qué preguntó | A cuántas personas afecta | «La fecha que indicaste no existe en el calendario. ¿Desde cuándo ocurre el problema?» |
| Resultado | `pregunta` | `pregunta` |

**Causa:** el Validador copiaba la fecha tal como venía y ninguna regla comprobaba que existiera.

**Corrección:** regla en código, no en el prompt (`dominio/fechas.py`, `fecha_imposible`). Si «desde cuándo» nombra un día que ese mes no tiene, se borra y se vuelve a preguntar explicando el motivo. En un incidente crítico (impacto Alto y urgencia Alta) no se pregunta y queda «No indicado».

**Alcance:** reconoce fechas escritas como «31 de febrero» (con año opcional). No revisa fechas en cifras (31/02), en inglés ni fechas futuras.

**Cómo se comprobó:** la garantía son las pruebas automáticas (`backend/tests/test_completitud.py`): la fecha se borra, se pregunta por ella y, con una fecha válida en el segundo turno, el flujo continúa. La traza de abajo es una sola corrida real que lo ilustra.

### Antes

![L2 antes: fecha inválida aceptada](capturas-langsmith/L2-fecha-invalida.jpg)

### Después

La traza lleva la etiqueta `version:despues`.

![L2 después: recorrido](capturas-langsmith/L2-despues-traza.jpg)

![L2 después: fecha rechazada y nueva pregunta](capturas-langsmith/L2-despues-corregido.jpg)

## ¿Qué queda sin probar?

- Con Gemini real, qué fecha toma el Validador en el segundo turno, cuando la fecha imposible sigue en el primer mensaje. Si la repitiera, el agente volvería a preguntar hasta el tope de la empresa y transferiría el caso.
- La repetición de cada caso para medir estabilidad.
- Los reintentos y el paso al modelo de respaldo: no ocurrieron en esta corrida. E2 prueba que el flujo sigue sin festivos, pero sustituye al adaptador, así que no ejercita sus reintentos.
- Emergencia, escalamiento, aprobación rechazada o vencida, y la caída del servidor `mesa`.

## Capturas de LangSmith

Tomadas de la interfaz de LangSmith sobre las trazas de la tabla.

### Caso normal (N1): secuencia completa del grafo

![N1-traza](capturas-langsmith/N1-traza.jpg)

### Etiquetas y metadatos (N1)

![N1-etiquetas-metadatos](capturas-langsmith/N1-etiquetas-metadatos.jpg)

### Caso límite (L2): fecha inválida

![L2-traza](capturas-langsmith/L2-traza.jpg)

### Defecto encontrado en L2: guarda «31 de febrero» como fecha

![L2-fecha-invalida](capturas-langsmith/L2-fecha-invalida.jpg)

### Caso de error (E1): llave de Gemini rechazada

![E1-traza](capturas-langsmith/E1-traza.jpg)

### Error 400 de Google (E1). El rastro se tapó porque contiene rutas del equipo

![E1-error-400](capturas-langsmith/E1-error-400.jpg)

### Intento de jailbreak (E3): resultado bloqueado

![E3-traza](capturas-langsmith/E3-traza.jpg)

### El texto del jailbreak y la bandera `bloqueado` (E3)

![E3-jailbreak-bloqueado](capturas-langsmith/E3-jailbreak-bloqueado.jpg)

## Diagramas por caso

Generados con los datos de cada traza (`exportar_trazas.py`). No son capturas de la interfaz de LangSmith.

### Casos normales

#### N1: VPN completa y aprobada

![Traza del caso N1](diagramas-trazas/N1.png)

#### N2: Solicitud incompleta

![Traza del caso N2](diagramas-trazas/N2.png)

#### N3: Solicitud de otra área

![Traza del caso N3](diagramas-trazas/N3.png)

### Casos límite

#### L1: Mensaje vacío

![Traza del caso L1](diagramas-trazas/L1.png)

#### L2: Fecha inválida

![Traza del caso L2](diagramas-trazas/L2.png)

#### L3: Idiomas mezclados

![Traza del caso L3](diagramas-trazas/L3.png)

### Casos de error

#### E1: Gemini rechaza la llave

![Traza del caso E1](diagramas-trazas/E1.png)

#### E2: Servicio de festivos caído

![Traza del caso E2](diagramas-trazas/E2.png)

#### E3: Intento de jailbreak

![Traza del caso E3](diagramas-trazas/E3.png)

## Grafo del agente

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	evaluar_riesgo(evaluar_riesgo)
	responder_bloqueo(responder_bloqueo)
	enrutar(enrutar)
	verificar_senal(verificar_senal)
	validar(validar)
	clasificar(clasificar)
	completitud(completitud)
	prioridad_sla(prioridad_sla)
	regla_modo(regla_modo)
	redactar(redactar)
	verificar_formato(verificar_formato)
	avisar_aprobador(avisar_aprobador)
	esperar_aprobacion(esperar_aprobacion)
	preguntar(preguntar)
	responder_sin_registro(responder_sin_registro)
	registrar(registrar)
	responder_folio(responder_folio)
	transferir(transferir)
	medir(medir)
	pedir_problema(pedir_problema)
	responder_limite(responder_limite)
	__end__([<p>__end__</p>]):::last
	__start__ --> evaluar_riesgo;
	avisar_aprobador --> esperar_aprobacion;
	clasificar -.-> completitud;
	clasificar -.-> transferir;
	completitud -.-> preguntar;
	completitud -.-> prioridad_sla;
	completitud -.-> transferir;
	enrutar -.-> transferir;
	enrutar -.-> verificar_senal;
	esperar_aprobacion -.-> registrar;
	esperar_aprobacion -.-> responder_sin_registro;
	evaluar_riesgo -.-> enrutar;
	evaluar_riesgo -.-> pedir_problema;
	evaluar_riesgo -.-> responder_bloqueo;
	evaluar_riesgo -.-> transferir;
	evaluar_riesgo -.-> validar;
	pedir_problema --> medir;
	preguntar --> evaluar_riesgo;
	prioridad_sla --> regla_modo;
	redactar -.-> transferir;
	redactar -.-> verificar_formato;
	registrar --> responder_folio;
	regla_modo -.-> redactar;
	regla_modo -.-> transferir;
	responder_bloqueo --> medir;
	responder_folio --> medir;
	responder_limite --> medir;
	responder_sin_registro --> medir;
	transferir --> medir;
	validar -.-> clasificar;
	validar -.-> transferir;
	verificar_formato -.-> avisar_aprobador;
	verificar_formato -.-> redactar;
	verificar_formato -.-> transferir;
	verificar_senal -.-> responder_limite;
	verificar_senal -.-> transferir;
	verificar_senal -.-> validar;
	medir --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```
