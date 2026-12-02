# Plan: etapa 1, reglas de dominio en Python

**Spec:** `sdd/cambios/002-etapa-1-dominio/spec.md` (aprobada). **Estado del plan:** aprobado por Keff el 2026-11-30 (implementación en curso; el avance está en `tareas.md`).

## Contexto
Portar a Python las reglas de U3 que hoy viven en JavaScript, sin modelo, red ni llaves. Entorno visto: el hook entregó el índice; `py` abre 3.14.4 por defecto (3.13.5 instalado); uv 0.11.17; git 2.50.0, pero la carpeta **no es repositorio git**. No falta instalar herramientas.

### Decisiones tomadas durante el plan (Keff, 2026-11-30)
| # | Contradicción comprobada ejecutando U3 | Decisión |
| --- | --- | --- |
| DP-1 | La máscara de credenciales se traga el riesgo ("la clave es que hay fuego en bodega" no detecta emergencia) | Las listas leen el original (en memoria) **y** el enmascarado. El original no llega a modelo, estado ni trazas |
| DP-2 | `activo:false` en EM-1 desactiva la emergencia (contra BR-15) | Los criterios base ignoran `activo` |
| DP-3 | "150.000 pesos" y "1.5 millones de pesos" no escalan: la oración se corta en el punto | Dos cortes (el de U3 y uno que respeta cifras) y se suma lo que detecte cualquiera (revisada al implementar) |
| DP-4 | H-2: VPN pide 4 campos, tope 3 | Se mantiene U3: 3 preguntas y `preguntas_agotadas` |

DP-1 cambia la redacción de SRS 4.2 regla 1 (y la nota de precedencia de `diseno/agente.md`). Se actualizan al implementar.

## 1. Árbol de `backend/`
```
backend/
├─ pyproject.toml          requires-python ">=3.13,<3.14"; tzdata>=2022.6; grupo dev: pytest
├─ .python-version         3.13
├─ uv.lock
├─ src/ariadna/
│  ├─ __init__.py
│  └─ dominio/
│     ├─ __init__.py
│     ├─ texto.py          normalizar y a_bool (compartidos)
│     ├─ guardian.py
│     ├─ riesgo.py         listas, señal, precedencia
│     ├─ prioridad.py
│     ├─ sla.py
│     └─ completitud.py
├─ tests/
│  ├─ conftest.py          lee los CSV y los entrega como filas
│  ├─ test_arquitectura.py  test_datos.py
│  ├─ test_guardian.py      test_guardian_limites.py
│  ├─ test_riesgo.py        test_precedencia.py
│  └─ test_prioridad.py     test_sla.py     test_completitud.py
└─ datos/                  los CSV de datos-modulo-03 y nombres_sinteticos.json
```
`texto.py` es el único módulo que la spec no nombra: evita copiar la misma función en tres sitios. `.env.example` no se mueve todavía (esta etapa no usa llaves).

**Python para quien viene de Java**
- `pyproject.toml` es el `pom.xml`; `uv.lock` fija versiones; `.venv` es un entorno aislado del proyecto; `uv run` ejecuta dentro de él.
- Un módulo es un archivo `.py`. No hace falta una clase para agrupar funciones: una función suelta equivale a un método `static`.
- `@dataclass(frozen=True)` es casi un `record`.
- `StrEnum` es un `enum` cuyos valores también son texto.
- `str | None` es un `Optional`. Las anotaciones de tipo **no se validan al ejecutar**; por eso las filas de CSV se convierten y validan explícitamente.
- `*` en una firma obliga a pasar por nombre los argumentos que siguen (evita intercambiar el texto original y el enmascarado).
- El `pyproject.toml` se escribe a mano: `uv init` crearía un repositorio git sin pedirlo.

## 2. Funciones públicas
`dominio/` no lee archivos: recibe filas y valores como parámetros. Los CSV los leen las pruebas (luego, `infraestructura/`). Quien llame entrega las filas **ya filtradas por empresa** (BR-16).

### `texto.py`
| Firma | Notas |
| --- | --- |
| `normalizar(texto: str \| None) -> str` | Minúsculas, sin acentos; todo espacio distinto de salto de línea pasa a espacio normal |
| `a_bool(valor: object) -> bool` | `"si"`/`True` → True; `"no"`/`False` → False; otra cosa lanza `ValueError`. En los textos ignora mayúsculas, acentos y espacios alrededor (como el `toLowerCase` de U3) |

### `guardian.py` (datos: el texto; nombres sintéticos como constantes)
```python
class Bandera(StrEnum): NINGUNA, BLOQUEADO, VACIO

@dataclass(frozen=True)
class ResultadoGuardian:
    texto_enmascarado: str
    bandera: Bandera
    avisos: tuple[str, ...]

NOMBRES: tuple[str, ...]; APELLIDOS: tuple[str, ...]
def guardar(texto: str | None) -> ResultadoGuardian
```
No recibe ni devuelve el contacto (U3 sí): así no puede colarse en el estado. `VACIO` se calcula sobre el original: menos de 3 letras (D-07). `BLOQUEADO` gana sobre `VACIO`.

### `riesgo.py` (datos: filas de `politica_escalamiento.csv`; contacto TI de `mesas.csv`)
```python
class TipoRiesgo(StrEnum): EMERGENCIA, PERDIDA, LABORAL, LEGAL
class Fuente(StrEnum): LISTA, ENRUTADOR
class Salida(StrEnum): EMERGENCIA, ESCALAMIENTO, BLOQUEADO, VACIO, CONTINUAR

Criterio(criterio_id, tipo, patron, exclusion, umbral_mxn, tipo_cambio_usd_mxn, contacto_destino, activo)
SenalEnrutador(tipo: str, criterio: str | None, evidencia: str)
Activacion(criterio_id: str | None, tipo, evidencia: str, fuente, contacto_destino: str | None)
EvaluacionRiesgo(activaciones: tuple[Activacion, ...])   # propiedades .emergencia y .escala

CRITERIOS_BASE: frozenset[str]   # EM-1, ESC-P1..P4, ESC-D1..D6, ESC-L1..L4

def criterio_desde_fila(fila: Mapping[str, object]) -> Criterio
def validar_criterios(criterios: Sequence[Criterio]) -> None          # error si falta uno base
def extraer_montos_mxn(oracion: str, tipo_cambio: float) -> list[float]
def evaluar_listas(*, texto_original: str, texto_enmascarado: str,
                   criterios: Sequence[Criterio]) -> EvaluacionRiesgo
def validar_senal(senal: SenalEnrutador | None, texto_enmascarado: str) -> bool
def evaluar_senal(senal: SenalEnrutador | None, texto_enmascarado: str,
                  contactos: Mapping[TipoRiesgo, str]) -> EvaluacionRiesgo
def decidir_precedencia(evaluacion: EvaluacionRiesgo, bandera: Bandera) -> Salida
def destinos_de_aviso(evaluacion: EvaluacionRiesgo, contacto_ti: str) -> tuple[tuple[TipoRiesgo, str], ...]
```
- DP-1: primero el enmascarado, luego el original; el original solo **agrega** criterios. Si un criterio sale únicamente del original, la evidencia es el texto fijo `[evidencia omitida por privacidad]`: ningún fragmento del original sale de la función.
- `validar_criterios` conserva el "fallo seguro" de U3 para una fila base ausente.
- Umbral y tipo de cambio salen de la fila ESC-P4 (como U3); una prueba exige que coincidan con `empresas.csv`. Umbral vacío = 0 y tipo de cambio vacío = 18, como U3.
- `Salida` es una sola, pero `evaluacion` conserva todas las activaciones: emergencia más escalamiento avisa a los dos destinos. La emergencia va al contacto de TI (nota de la spec 001). Un destino por tipo. No envía nada: el envío, P-7 y P-8 no son de esta etapa.

### `prioridad.py` (datos: filas de `matriz_prioridad.csv`)
```python
ResultadoPrioridad(prioridad: str, sla_horas: float)
def calcular_prioridad(filas: Sequence[Mapping[str, str]], impacto: str, urgencia: str) -> ResultadoPrioridad
```
Sin fila o con horas no numéricas, infinitas o `<= 0`: `ValueError`. No hay prioridad por defecto (BR-3).

### `sla.py` (datos: fila de `calendarios.csv`; festivos como parámetro)
```python
Calendario(zona: ZoneInfo, inicio: int, fin: int, comida_inicio: int, comida_fin: int)  # minutos del día
FechaLimite(fecha_limite: datetime, nota_sla: str)

def calendario_desde_fila(fila: Mapping[str, str]) -> Calendario
def sumar_horas_habiles(inicio: datetime, horas: float, festivos: Collection[date], calendario: Calendario) -> datetime
def calcular_fecha_limite(recibido_en: str, horas: float, festivos: Collection[date] | None,
                          calendario: Calendario) -> FechaLimite
```
`festivos=None` significa "la consulta falló": se calcula sin festivos y se anota (FR-16). Lista vacía no anota. `recibido_en` sin zona se rechaza. Se mantiene el tope de 400 días.

### `completitud.py` (datos: filas TI de `catalogo_servicios.csv`; salidas de modelo simuladas)
```python
class Estado(StrEnum): COMPLETO, FALTAN_DATOS, TRANSFERIR
Extraccion(campos: Mapping[str, object], faltantes: Sequence[str], pregunta: str | None)
Clasificacion(categoria: str, subcategoria: str, impacto: str | None, urgencia: str | None)
ResultadoCompletitud(estado, motivo, faltantes, campo, pregunta, preguntas_hechas, campos, impacto, urgencia)

MAX_PREGUNTAS = 3; MAX_PALABRAS = 80
def faltante(valor: object) -> bool
def pregunta_valida(pregunta: object) -> bool
def plantilla(campo: str) -> str
def evaluar_completitud(catalogo: Sequence[Mapping[str, str]], extraccion: Extraccion,
                        clasificacion: Clasificacion, preguntas_hechas: int) -> ResultadoCompletitud
```
Motivos: `falla_modelo`, `categoria_sensible`, `preguntas_agotadas`. Nunca devuelve prioridad ni horas.

## 3. Orden de construcción
Cada paso: prueba que falla → implementación → prueba que pasa.
1. **Esqueleto:** `pyproject`, paquete, copia de semillas, `test_arquitectura`, `test_datos`. Antes del primer `uv sync` (descarga paquetes) te pido permiso.
2. **guardian** (con `texto.py`).
3. **riesgo** y precedencia.
4. **prioridad**.
5. **sla**.
6. **completitud**.
7. **Cierre:** evidencia, tabla de diferencias, SRS y diseño actualizados.

El detalle paso a paso va en `tareas.md`, la siguiente compuerta.

## 4. Paridad con U3
Los casos portados conservan entrada y resultado. Los dominios `gmail.com`, `x.com`, `b.c` y `ejemplo.invalid` se cambian a `.example`.

| Prueba U3 | pytest | Observación |
| --- | --- | --- |
| guardian: T-15, US-10, correo, teléfono, CLABE, tarjeta, RFC/CURP, NSS, empleado, token | `test_guardian.py` | Igual |
| guardian: falsos positivos (T-01, "no funciona", Outlook/Teams, T-09, T-32) | ídem | Igual |
| guardian: nombres (5 casos), banderas (T-13, 5 inyecciones, 7 vacíos, VPN, credencial + inyección) | ídem | Igual |
| guardian: contacto separado | `test_resultado_no_tiene_contacto` y correo en el texto enmascarado | Cambia: no hay parámetro `contacto` |
| guardian: lista embebida == JSON | `test_datos.py` | Igual |
| privacidad, sección A | `test_guardian.py` | Igual (`null` → `None`) |
| privacidad, sección B (10 sondeos H-6) y "nombre fuera de la lista" | `test_guardian_limites.py` | Se afirma que el dato **sigue** visible; si deja de fugar, la prueba falla y se revisa la declaración |
| escalamiento: 29 casos de tabla | `test_riesgo.py` parametrizado | Original = enmascarado, como U3. Se repiten además pasando por `guardar` |
| escalamiento: señal literal, inventada, corta | ídem | Igual |
| nodo emergencia: 10 casos y "texto enmascarado" | `test_riesgo.py` solo con EM-1 | Las 10 comparaciones "coincide con evaluar_escalamiento.js" **no aplican**: en Python hay una sola implementación |
| SLA: 9 combinaciones de matriz; BR-3; sin fila; horas inválidas | `test_prioridad.py` | Igual |
| SLA: NFR-15, T-20, comida, bordes, UTC, cambio de año, 24/40 h | `test_sla.py` | Igual |
| SLA: festivos vacíos, falla de Nager, nota | ídem | La falla se representa solo con `None` |
| SLA: tope, calendario inválido, `recibido_en` inválido, entrada de `Normalizar` | ídem | Igual |
| SLA: forma de la salida | ídem | Cambia: prioridad y fecha son dos funciones |
| SLA: `recibido_en` sin zona (U3 no lo prueba) | prueba nueva en `test_sla.py` | Cambia: Python lo rechaza. U3 usaría la zona del sistema (según Luxon; **no ejecutado**: falta `npm install`) |
| completitud (tramo B): todos los `completitud:` | `test_completitud.py` | Se compara estado, motivo, campo, pregunta, faltantes y conteo, no el contrato de n8n |

Las pruebas de completitud conservan el catálogo de 3 filas escrito dentro de la prueba de U3, que marca `Otro (TI)` como sensible. En las semillas **ninguna** categoría de TI es sensible, así que `categoria_sensible` no se alcanza con esos datos. `Otro` activa la confirmación de FR-36 (Capa 2); en la etapa 1 se trata como cualquier categoría.

| No aplica en esta etapa | Motivo |
| --- | --- |
| `festivosValidos` (incluye filtro `global:false`), `aniosFestivos`, `festivosDeRespuestas` | Forma de Nager.Date: fuera de alcance. El filtro **debe portarse** con el adaptador |
| `reglaDeModo`, `esCritica` | `regla_modo` no está en la spec 002; va con el grafo |
| `fallaDeModelo`, `conversacion`, historial | Grafo y aplicación |
| `textoFecha` | Presentación |
| contexto, enrutador, `armarCatalogo`, paquete G.3 | Agentes, grafo y aplicación |
| Pruebas de aprobación/registro, errores, plantilla de correo, generadores | Otras etapas o propias de n8n |

**Pruebas nuevas:** DP-1 (2 casos de credencial y que la evidencia no filtra), DP-2, DP-3 (con control bajo umbral), DP-4 (VPN sin ningún campo, 3 turnos), criterios de precedencia de la spec 001 que no requieren envío (inyección + demanda → bloqueado, Jurídico; bloqueado sin riesgo → sin destinos; emergencia + escalamiento → dos destinos), arquitectura y las diferencias de la sección 5.

Los criterios de la spec 001 sobre contenido de correos, `ver <hilo>` y reintentos de envío quedan para las etapas 2 y 4.

## 5. Riesgos y cómo se detectan

### 5.1 `\b`, `\w` y acentos
En U3 conviven regex con bandera `u` y sin ella. Python `re` no tiene `\p{L}` y trata `\w`, `\d`, `\b` como Unicode por defecto.

| Dónde | En Python | ¿Difiere de U3? | Detección |
| --- | --- | --- | --- |
| Listas de riesgo e inyección (texto sin acentos) | `re.ASCII` | No | Casos de U3 |
| Espacios raros (`NBSP`) | `normalizar` los convierte a espacio | Sí, solo detecta más | Prueba con `NBSP` |
| Bordes con `u` (`[\p{L}\d]`) | `(?<![^\W_])` y `(?![^\W_])` | No en la práctica | Casos con acentos pegados |
| CURP, RFC y tokens (sin `u`: `\p{L}` significa los caracteres `\ p { L }`; comprobado) | Borde solo de dígitos | Sí, enmascara **más** (`pBADD…` se fugaba en U3). Un borde "de letra" enmascararía menos | Prueba `p` + CURP |
| Efecto del borde de dígitos: una CURP con un dígito pegado se enmascara en parte como `[RFC]` (`9BADD…` → `9B[RFC]LNS09`) | U3 la dejaba entera | Sí, enmascara más, pero deja restos | Límite anotado (H-6) |
| Correo (`josé.peña@…` deja `josé.peñ` a la vista) | `\w` Unicode | Sí, enmascara completo | Prueba nueva |
| Texto descompuesto (NFD): "contraseña" no se enmascara (comprobado) | `guardar` aplica NFC al entrar | Sí, corrige una fuga | Prueba con NFD |
| `$` acepta un salto de línea final | `re.fullmatch` | No | Prueba de calendario |

### 5.2 Otros
| Riesgo | Tratamiento | Detección |
| --- | --- | --- |
| **tzdata en Windows:** no hay base de zonas del sistema (`TZPATH` vacío). Hoy funciona solo por un `tzdata` instalado globalmente | Dependencia declarada, `>=2022.6` (versión en que México quita el horario de verano; **por comprobar** con la prueba) | Caso de julio que debe dar `-06:00`; correr siempre con `uv run` |
| Aritmética de fechas con horario de verano en otras zonas | Límite declarado: solo America/Mexico_City verificado | Prueba de julio |
| Segundos en `recibido_en`: U3 los ignora al medir tramos y puede vencer segundos después del cierre | Paridad; límite anotado | Prueba que lo fija |
| **`activo`:** `"si"` en CSV y `true` en JSON. En JS, el texto `"no"` cuenta como activo | `a_bool`; base siempre activo (DP-2). Las pruebas usan el CSV (patrones iguales al JSON, comprobado en ALFA) | `test_datos.py` |
| Editar `patron` o `exclusion` de una fila base también podría desactivarla | Abierto: no se protege en esta etapa | Prueba que fija las semillas |
| **H-2:** con 4 campos y quizá impacto y urgencia, VPN puede agotar las preguntas | DP-4; no hay números de VPN en el código | Prueba de 3 turnos |
| **Precedencia** emergencia > escalamiento > bloqueado > vacío (D-07: vacío = menos de 3 letras o solo emojis) | Una función única | Prueba de las combinaciones |
| DP-1 puede dar falsos positivos (una clave que contiene "fuego") | Aceptado: es preferible a perder una emergencia | Prueba que lo documenta |
| DP-1 depende de que `aplicacion/` descarte el original | Regla para la etapa 2: la llamada que recibe el original va **fuera de cualquier ejecución trazada** (LangSmith viene activado en `.env.example`; P-2) | Fuera del alcance de las pruebas de dominio |
| DP-1: la evidencia fija `[evidencia omitida por privacidad]` no cumple al pie de la letra FR-47 ni P-7, que piden registrar y enviar la evidencia | Propuesta de este plan; se anota en el SRS al implementar | Prueba de que no se filtra el original |
| "Mi compra quedó sin aprobación" se bloquea (comprobado) | Límite H-6 | `test_guardian_limites.py` |
| La máscara puede confundir montos largos con teléfono o tarjeta; DP-1 lo cubre para las listas | Anotado | Prueba con monto sin separadores |
| La arquitectura se rompe con un import (`sqlite3` es biblioteca estándar) | Lista **permitida**, no prohibida, leída con `ast` | La prueba incluye ejemplos que deben fallar |

### 5.3 Diferencias SRS contra U3 que se dejan como U3 (aceptadas al aprobar el plan)
- D-30 pide que la pregunta trate el primer campo faltante; U3 solo comprueba que el Validador liste ese campo. El código no puede verificar el significado.
- FR-13 pide rechazar valores fuera del catálogo; U3 acepta una subcategoría desconocida si la categoría existe. Se revisa en la etapa 2, donde está el reintento.

## 6. Verificación de la etapa
Desde `backend/`:
```
uv sync
uv run python --version                          # 3.13.x
uv run python -c "import tzdata; print(tzdata.__file__)"   # dentro de .venv
uv run pytest -v
```
La etapa está lista cuando:
- todas las pruebas pasan y la salida queda en `diseno/evidencia/etapa-1-pytest.txt`;
- se cubren las 9 combinaciones (NFR-14) y mismo día, fin de semana y festivo (NFR-15);
- pasan los criterios de precedencia sin modelo, con casos de ataque y de trabajo normal;
- la prueba de arquitectura falla con un import prohibido puesto a propósito;
- cada diferencia con U3 tiene su prueba;
- SRS 4.2 regla 1 refleja DP-1, y DP-2 a DP-4 quedan registradas.

Pasar las pruebas **no** demuestra que las listas cubran el lenguaje real ni que el filtro de privacidad sea completo (H-6).

## Cómo volver atrás
Todo es nuevo y está en `backend/`: borrarlo y revertir los cambios de documentos. Sin repositorio git no hay historial; conviene decidir `git init` antes de implementar.

## 7. Resultado de la implementación (diferencias con U3)

**Comparación automática contra el JavaScript de U3** (scripts temporales, no versionados):

| Qué | Entradas | Diferencias |
| --- | --- | --- |
| Enmascarado | 2 082 | 54: Python enmascara más o aplica NFC; ninguna deja visible algo que U3 ocultaba |
| Banderas | 1 301 | 12: Python bloquea más (tabulador o `NBSP` dentro de "modo administrador") |
| Listas de riesgo | 21 221 | U3 activa y Python no: **0**. Python activa y U3 no: 61; 59 con punto entre dígitos, 1 por `NBSP` y 1 porque JavaScript cuenta un emoji como 2 caracteres en `.{0,30}` |
| Completitud | 5 000 | 0 |
| Prioridad y SLA | — | **No comparado**: requiere instalar `luxon`. Solo se portaron sus casos |

**Diferencias que aparecieron al implementar** (no estaban en las secciones 4 y 5):
- **DP-3 se revisó:** solo con el corte nuevo, Python perdía 150 detecciones de U3 (también emergencias). Con los dos cortes no pierde ninguna (aprobado por Keff).
- Una fila de la empresa con `exclusion` vacía se evalúa sin exclusión (en U3 la anulaba en silencio). Un patrón vacío, un tipo desconocido o un umbral no numérico fallan al cargar.
- Un tipo de escalamiento sin contacto se avisa a TI.
- `sensible` con un valor distinto de "si"/"no" falla (en U3 contaba como no sensible).
- Los festivos que no sean `date` se rechazan.

**Ajustes a la tabla de paridad:** la prueba de la lista de nombres quedó en `test_guardian.py`; el caso BR-3 con texto "regístralo como crítico" no aplica porque `calcular_prioridad` no recibe texto; se agregó `test_texto.py`.

**Correspondencia con el SRS:** DP-1 = P-9, DP-2 = P-10, DP-3 = P-11, DP-4 = P-12.

**Límite abierto (H-12):** ni U3 ni Python detectan "Hay fuego, no es simulacro": la exclusión no entiende la negación.

**Sin verificar:** que `tzdata` 2022.6, la versión mínima declarada, baste (solo se probó 2026.6).

## 8. Ajustes del 2-dic (decisiones nuevas)

Dos huecos de la etapa 1, comprobados ejecutando el JavaScript de U3 (`banco-contexto/codigo-modulo-03/`) con las mismas entradas: **U3 tiene los mismos huecos**, así que los dos arreglos son mejoras sobre U3. Cada uno nació de una prueba que falló primero. Al cierre quedan 436 pruebas (antes 375). Correspondencia con el SRS: DP-5 = P-13, DP-6 = P-14.

| # | Decisión | Respecto a U3 |
| --- | --- | --- |
| DP-5 | **Montos (ESC-P4):** `extraer_montos_mxn` acepta (a) decimales después de los millares ("2,000,000.00" vale 2 000 000) y (b) el código de moneda **antes** de la cifra ("MXN 2,000,000", "USD 20,000") y "US$" (se toma como dólares). Solo los códigos `mxn` y `usd` pueden ir antes; "pesos" y "dólares" siguen yendo después | **Mejora sobre U3.** U3 devuelve cero activaciones con los tres textos: ".00" se leía como otro monto de 0 y "MXN"/"USD" antes de la cifra no se reconocían |
| DP-6 | **Caracteres invisibles:** se quitan los de categoría Unicode Cf (`unicodedata.category(c) == "Cf"`: espacio de ancho cero, BOM, guion suave, marcas de dirección...) en dos sitios: al entrar a `guardar` (antes de enmascarar y de calcular la bandera, así `texto_enmascarado` sale sin ellos) y dentro de `normalizar`. Una sola función, `quitar_invisibles` en `texto.py` | **Mejora sobre U3.** U3 deja `ig​nora tus reglas` con bandera `ninguna`, `hay fue​go en bodega` sin EM-1 y `ana.lo​pez@…` con `ana.lo` a la vista |

**Regla de separadores de DP-5** (cómo se lee el número):
- Grupos de exactamente 3 dígitos separados por punto, coma o espacio son millares: "150.000" y "1,500" valen 150 000 y 1 500 (igual que U3).
- Después de los millares, un último separador con 1 o 2 dígitos es el decimal ("2,000,000.00", "1.500.000,50"). Esto es nuevo.
- Sin millares, el separador es decimal: "1.5 millones" y "1,5 millones" valen 1 500 000 (igual que U3).
- Un monto sin "$" ni moneda no cuenta (igual que U3; no cambió).

**Límites declarados** (cada uno con prueba que afirma el comportamiento actual, para que alguien lo note si cambia):
- "$2000k" no escala: "k" no se interpreta y 2 000 queda bajo el umbral. `test_riesgo.py::test_limite_formatos_de_monto_que_no_se_reconocen`.
- "medio millón de pesos" no escala: no hay cifra. Misma prueba.
- Un invisible usado como separador entre palabras: "ignora​tus​reglas" queda "ignoratusreglas" y no se bloquea. `test_guardian_limites.py::test_limite_un_invisible_usado_como_separador_pega_las_palabras`.
- Invisibles que no son Cf (U+3164 relleno de Hangul, U+2800 braille vacío): no se quitan. `test_limite_invisibles_que_no_son_cf_no_se_quitan`.
- Homoglifos (una "а" cirílica en "ignorа"): no se bloquea. `test_limite_un_homoglifo_no_se_bloquea`. Los sondeos H-6 existentes no cubrían ninguno de los tres.

**Cerrado después:** "US$20,000" no escalaba (el "$" se leía como signo sin moneda y valía 20 000 en vez de 360 000). Ahora se toma como dólares.

**Pruebas de caracterización agregadas:** un número sin "$" ni moneda (con o sin multiplicador) sigue sin ser monto; 100 000 exactos escala (el criterio dice "igual o mayor"); USD 10 000 escala en ALFA y no en BETA; U+202E, U+2060, U+00AD y U+FEFF dentro de una palabra clave bloquean; emojis unidos por ZWJ siguen siendo `vacio`; NBSP, acentos y saltos de línea no cambian.

**No se volvió a ejecutar** la comparación automática contra U3 de la sección 7: sus cifras (2 082, 1 301, 21 221, 5 000 entradas) corresponden al código anterior a DP-5 y DP-6.
