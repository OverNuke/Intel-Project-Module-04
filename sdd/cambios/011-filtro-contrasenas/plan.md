# Plan: el filtro deja pasar contraseñas (011)
**Estado:** aprobado por Keff el 2026-12-08 e implementado, con los ajustes del final. Spec aprobada por Keff el 2026-12-08, con Q-1, Q-2 y Q-3 como se propusieron.

## Cambio a la spec (aprobado por Keff el 2026-12-08)
Q-2 aprobó añadir la advertencia **al final** de la respuesta. Al revisar el código: la pregunta de seguimiento la escribe el modelo y puede tener hasta 80 palabras (D-30, `completitud.py:77`). Con 20 más rompería FR-24 y la pregunta dejaría de ir al final. Propuesta: la advertencia va **como mensaje aparte, antes de la respuesta**. El texto y la excepción de emergencia no cambian.

## Diseño (estado, nodos, aristas, herramientas)
No cambian el estado, los nodos, las aristas, las herramientas, las tablas, las rutas de la API ni la web. Se tocan cuatro módulos.

### 1. `dominio/guardian.py`: dos pasadas para las credenciales
| Pasada | Cuándo aplica | Qué oculta |
| --- | --- | --- |
| Conector claro (amplía la actual) | `es`, `son`, `is`, `es:`, `:`, `=` | El valor, como hoy (hasta 5 palabras) |
| Conector débil (nueva) | `a`, `era`, `eran`, `quedó como`, `->`, comas o solo un espacio | La siguiente palabra, solo si `_parece_clave` |

- Antes del conector, las dos admiten hasta dos modificadores (`nueva`, `temporal`, `actual`, `anterior`, `vieja`, `new`, `old`, `current`) y un complemento de hasta 5 palabras tras `de`, `del` o `para`.
- Palabras nuevas: `contrasenia`, `passw`, `credenciales`.
- `_parece_clave(valor)`: función corta y con nombre, en vez de otra expresión regular. Sin la puntuación final, 4 caracteres o más y al menos un número o uno de `!@#$%^&*_+=`.
- Las pasadas de token (`_TOKEN_PREFIJO`, `_TOKEN_LARGO`) no cambian. El aviso `"credencial"` se añade igual que hoy.

### 2. `dominio/mensajes.py`: el texto de la advertencia
`advertencia_de_credencial()` devuelve el texto aprobado en Q-2: «Oculté una contraseña o clave que venía en tu mensaje. No la compartas por este canal; si es real, cámbiala.»

### 3. `aplicacion/enviar_mensaje.py`: anteponerla
Antes de `registro.guardar_mensaje`: si `"credencial"` está en los avisos y la precedencia de **este** mensaje no es emergencia, la respuesta pasa a ser advertencia, línea en blanco y respuesta.

- Se usa la precedencia (`Salida.EMERGENCIA`) porque el resultado de una emergencia es `transferido`, igual que otras transferencias.
- Como se guarda con la respuesta, un mensaje repetido (BR-7) la devuelve igual, con una sola advertencia, y la consola la muestra como un párrafo previo sin cambiar `consola.py`.
- La advertencia no entra al estado del grafo ni llega a ningún modelo.

### 4. `aplicacion/vista_hilo.py`: dos mensajes en la web
Si la respuesta guardada empieza por la advertencia, la conversación entrega dos mensajes de Ariadna: la advertencia (id terminado en `:aviso`) y la respuesta. Así cada mensaje cumple FR-24, la pregunta queda al final y la etiqueta «Problema técnico» sigue en la respuesta. La web no cambia.

### Documentos (al implementar)
SRS: §1.1 (la credencial se enmascara, no se bloquea), fila nueva en la tabla de mensajes de §2, H-6 (límites que quedan). `diseno/sistema.md` y `diseno/gobernanza.md` donde describan el Guardian.

## Alternativa descartada y por qué
- **Ocultar siempre la palabra siguiente a «contraseña».** Rompe «La contraseña nueva no me deja entrar» y borra texto que sirve para clasificar.
- **La advertencia al final del mismo texto** (lo que decía Q-2): puede pasar de 80 palabras con una pregunta del modelo.
- **La advertencia después, como mensaje aparte:** le quitaría la etiqueta «Problema técnico» a la respuesta y la pregunta no iría al final.
- **Guardarla en una columna nueva:** exige migrar la tabla para un texto que se puede reconocer.
- **Bloquear el mensaje (Q-1)** y **detectar con un modelo**: la segunda enviaría la contraseña a un modelo.

## Riesgos y cómo volver atrás
| Riesgo | Cómo se controla |
| --- | --- |
| Más texto oculto de más: «la clave del error 0x80070005» perdería el código | Aceptado por el criterio heredado; se declara en H-6 con una prueba de límite |
| Una máscara más amplia oculta una emergencia o un escalamiento | Las listas leen también el original (P-9); prueba con credencial y riesgo en el mismo mensaje |
| Un patrón con muchas partes opcionales tarda demasiado con un texto de 4000 caracteres | Prueba de tiempo con entradas repetitivas |
| La advertencia rompe FR-24 (80 palabras, una pregunta) | Va en su propio mensaje (20 palabras, sin pregunta). Prueba con una pregunta del modelo de 80 palabras. En la consola se ve junto a la respuesta, como párrafo previo |
| Cambia también la solución de cierre de la 008 al integrarse | Es lo que pide la spec; se corren sus pruebas al fusionar |
| Choque con la 010 (otra sesión) | Hoy toca `fabrica.py`, `composicion.py`, `consola.py` y `notificador_smtp.py`: ninguno de los tres módulos de este plan |

**Volver atrás:** revertir los commits; no hay migración. Los valores que ya hayan quedado guardados **no se limpian** (fuera de alcance).

## Pruebas
Primero en rojo, guardando la salida en `diseno/evidencia/claves-pruebas-en-rojo.txt`.

| Criterio | Prueba |
| --- | --- |
| 1 | Las 27 frases del corpus, una por caso: el valor no queda visible y hay aviso |
| 2 | Las 6 frases de control quedan idénticas y sin aviso |
| 3 | NFD y caracteres invisibles (escritos como `\u200b`) |
| 4 | Credencial más emergencia o escalamiento: misma activación que sin credencial |
| 5 | De punta a punta con modelo falso: el valor no está en lo que recibe, en las bases ni en la respuesta |
| 6 | Advertencia: una vez; no sin credencial; no en emergencia; igual en un mensaje repetido; en `ver_hilo`, mensaje propio antes de la respuesta, también con una pregunta de 80 palabras |
| 7 | La suite completa, sin cambiar pruebas |
| Límites | Grupo F, contraseña solo de letras con conector débil y el código de error oculto, en `test_guardian_limites.py` (pruebas nuevas) |

Al final: `diseno/evidencia/claves-despues.txt` (la misma sonda) y `claves-pytest.txt`.

**Comprobado antes de escribir este plan** (en memoria, sin código del producto ni archivo de evidencia, así que es **diseñado**, no probado): el diseño de las dos pasadas cierra 27 de las 28 frases y deja igual las de control; con él, y por separado con la advertencia antepuesta, las 1805 pruebas actuales pasan sin cambios.

**El 27 de 28 no basta como prueba:** los patrones se ajustaron mirando ese corpus. La evidencia de que sirven fuera de él son **frases nuevas** de los grupos A a E y controles nuevos, que escribe el verificador independiente **antes de leer `guardian.py`**. Su resultado va en `claves-despues.txt`, aunque salga mal.

**Verificación y revisión:** el cambio toca un control de seguridad. Lleva ese verificador independiente y la revisión nativa sobre sus commits.

## Ajustes al implementar (2026-12-08)
- **«Parece una clave» va dentro del patrón**, no en una función: así, si una palabra no cumple, se prueban las siguientes.
- **Son tres pasadas, no dos.** El verificador independiente rechazó la primera versión: ocultaba menos que antes en tres casos (partía una tarjeta o un teléfono; «era:» tras un complemento; una primera coincidencia se tragaba una segunda palabra clave).
  El patrón de la Unidad 3 vuelve sin cambios y corre primero; las pasadas nuevas extienden la máscara, hacia adelante y hacia atrás, si fueran a partir un dato personal o un nombre.
- **Comprobación añadida:** `diseno/evidencia/claves-diferencial.py` compara el filtro anterior y el nuevo.
