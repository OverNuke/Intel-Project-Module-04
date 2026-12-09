# Spec: el filtro deja pasar contraseñas (011)
**Estado:** aprobada por Keff el 2026-12-08, con las propuestas de Q-1, Q-2 y Q-3. Clasificación: **diseñado**. El problema está **probado** con `diseno/evidencia/claves-antes.txt`.

## Problema
BR-8 pide que una contraseña escrita por el usuario se enmascare. El Guardian solo la reconoce si va como «palabra clave + conector exacto + valor». En una sonda con valores sintéticos (commit `8e09a72`), **19 de 28 frases dejan la contraseña a la vista**. Como el filtro corre antes de guardar estado y de llamar al modelo, ese valor llega a los dos.

Script: `diseno/evidencia/claves-sondas.py`. Salida: `diseno/evidencia/claves-antes.txt`.

| Grupo | Ejemplo que hoy pasa |
| --- | --- |
| A. Palabra entre la clave y el conector | «Contraseña nueva: X», «Mi contraseña actual es X» |
| B. Otro conector, o ninguno | «Mi contraseña es: X», «La contraseña era X», «Se cambió la contraseña a X», «contraseña X» |
| C. Complemento largo | «La contraseña del correo corporativo de ventas es X» |
| D. Otra forma de la palabra | «contrasenia: X», «passw: X», «las credenciales son admin / X» |
| E. Valor entre comas | «Mi contraseña, X, ya no funciona» |
| F. Valor antes de la palabra | «Usa X como contraseña» |

El error contrario también existe: 4 de 10 frases sin secreto se enmascaran («La contraseña es incorrecta»). El criterio heredado de la Unidad 3 lo acepta: enmascarar de más es preferible.

### Dos hallazgos que van más allá de los patrones
1. **El SRS se contradice.** §1.1 dice que el Guardian **detiene** los mensajes con credenciales (FR-7). BR-8 dice que se **enmascaran** y se advierte al usuario. El código, igual que la Unidad 3, enmascara y no bloquea.
2. **La advertencia de BR-8 no está implementada.** `guardar` devuelve el aviso `"credencial"`, pero ningún módulo lo lee: el usuario no se entera.

## Requisitos afectados (BR/FR/NFR)
- **BR-8, FR-6:** se cumplen para más formas. **BR-8** (advertencia): se implementa, según Q-2.
- **P-2, D-77, H-6:** el filtro sigue siendo una lista finita de patrones; solo se puede afirmar para las frases probadas.
- **P-9, BR-13, BR-18:** no cambian, y hay que probar que una máscara más amplia no oculta una emergencia.
- **BR-15(d):** el Guardian sigue sin poder desactivarse.
- **SRS §1.1 y tabla de mensajes de §2:** se actualizan según Q-1 y Q-2.

## Comportamiento esperado
- **Conector claro** (`es`, `son`, `is`, `es:`, `:`, `=`): se enmascara el valor, como hoy, aunque sean solo letras. Se admite antes una palabra como `nueva`, `temporal`, `actual` o `anterior`, y un complemento más largo.
- **Conector débil** (`a`, `era`, `quedó como`, `->`, comas o ninguno): se enmascara solo si lo que sigue **parece una clave**: 4 caracteres o más, sin espacios, con al menos un número o un símbolo (sin contar la puntuación final).
- **Palabras:** se añaden `contrasenia`, `passw` y `credenciales`.
- El resto del filtro, la bandera de bloqueo y el orden de precedencia no cambian.
- Aplica a todo lo que pase por `guardar`: los mensajes del chat y, al integrar la 008, la solución con la que TI cierra un ticket.

## Criterios de aceptación (Dado / cuando / entonces)
1. **Fugas cerradas.** Dado el corpus de la sonda, cuando pasa por el filtro, entonces el valor no queda visible en **27 de 28** frases (todas menos la del grupo F).
2. **No empeora lo que hoy está bien.** Estas frases quedan idénticas: «No recuerdo mi contraseña», «Necesito cambiar la contraseña de la VPN», «La contraseña nueva no me deja entrar», «Olvidé la contraseña temporal que me dieron ayer», «La llave de la oficina está rota», «Mi contraseña expiró: necesito ayuda».
3. **Texto disfrazado.** Con texto en NFD o con caracteres invisibles dentro de la palabra, el valor se enmascara igual.
4. **El riesgo sigue visible.** Dado un mensaje con una credencial y una emergencia o un escalamiento, entonces se activa la misma respuesta que sin la credencial.
5. **De punta a punta.** Dado un mensaje con una contraseña sintética de los grupos A a E, cuando se procesa, entonces el valor no aparece en lo que recibe el modelo falso, en las bases ni en la respuesta.
6. **Advertencia (si se aprueba Q-2).** Dado un mensaje en el que se enmascaró una credencial, la respuesta incluye el texto aprobado una sola vez; sin credencial, no lo incluye.
7. **Sin regresiones.** Las pruebas actuales pasan sin cambiarse. Si alguna contradice esta spec, se detiene el trabajo y se informa cuál.

## Fuera de alcance
- **Grupo F** (el valor antes de la palabra): no hay un patrón fiable sin enmascarar frases normales.
- **Una contraseña solo de letras con conector débil** («la contraseña era solecito») seguirá pasando.
- Contraseñas sin ninguna palabra que las anuncie; el resto de límites de H-6 (salud, domicilio, nombres).
- Bloquear el mensaje, cifrar, borrar datos ya guardados y el análisis por modelo.

## Preguntas abiertas
**Resueltas:** Keff aprobó las tres propuestas el 2026-12-08.

- **Q-1. ¿Enmascarar o bloquear?** Propuesta: **enmascarar**, como dicen BR-8, la Unidad 3 y el código; se corrige la frase de §1.1. Bloquear obligaría al usuario a reescribir y perdería la solicitud.
- **Q-2. ¿Se implementa la advertencia de BR-8 en este cambio?** Propuesta: **sí**, con este texto: «Oculté una contraseña o clave que venía en tu mensaje. No la compartas por este canal; si es real, cámbiala.» Se añade al final de la respuesta, salvo en la de emergencia, para no distraer de las instrucciones. Costo: una frase enmascarada de más también mostrará la advertencia.
- **Q-3. ¿Sirve la definición de «parece una clave»?** Propuesta: la de arriba. Es el punto de equilibrio entre dejar pasar y enmascarar de más.

## Cambio posterior (aprobado por Keff, 2026-12-08, con el plan)
Sustituye lo que Q-2 y el criterio 6 dicen sobre el lugar de la advertencia: **va como mensaje aparte, antes de la respuesta**, no al final.
La pregunta de seguimiento la escribe el modelo y puede tener 80 palabras (D-30): con la advertencia dentro se rompería FR-24. El texto y la excepción de emergencia no cambian.
