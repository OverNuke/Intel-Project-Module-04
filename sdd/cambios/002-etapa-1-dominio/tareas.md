# Tareas: etapa 1, reglas de dominio en Python

**Estado:** aprobadas por Keff; T0 a T11 terminadas; cambios del SRS aprobados por Keff. Etapa cerrada. **Plan:** `plan.md` (DP-1 a DP-4 y secciones citadas).

Reglas para todas las tareas:
- Primero la prueba que falla, después la implementación, después la prueba que pasa.
- Los comandos se ejecutan desde `backend/` con `uv run`.
- Solo datos sintéticos y dominios `.example`.
- No se hace commit sin que Keff lo pida. Cada tarea cerrada es un punto natural para uno.

## T0. Antes de empezar
- [x] Repositorio creado con `git init` (Keff).
- [x] Keff aprueba estas tareas.
- [x] Keff autoriza el primer `uv sync` (descarga `tzdata`, `pytest` y la herramienta de construcción).

## T1. Esqueleto
- [x] `pyproject.toml` escrito a mano (`>=3.13,<3.14`, `tzdata>=2022.6`, grupo `dev` con `pytest`) y `.python-version`.
- [x] Paquete `src/ariadna/dominio/` vacío.
- [x] Copiar los CSV de `datos-modulo-03/` y `nombres_sinteticos.json` a `backend/datos/`.
- [x] `conftest.py` que lee los CSV.
- [x] `test_arquitectura.py`: lista de imports permitidos, leída con `ast`, con ejemplos que deben fallar (`sqlite3`, `langchain`).
- [x] `test_datos.py`: columnas esperadas, 9 filas de matriz por empresa, umbral de ESC-P4 igual al de `empresas.csv`, 15 criterios base por empresa.
- [x] `test_datos.py`: recorre `tests/` y `datos/` y falla si encuentra un correo cuyo dominio no termine en `.example` (criterio de la spec).

**Listo cuando:** `uv run python --version` muestra 3.13, `tzdata` se importa desde `.venv` y `uv run pytest` pasa.

## T2. `texto.py`
- [x] `normalizar`: minúsculas, sin acentos, `NBSP` como espacio, conserva saltos de línea.
- [x] `a_bool`: `"si"`/`True`, `"no"`/`False`, error con cualquier otro valor.

**Listo cuando:** las pruebas de ambas funciones pasan.

## T3. `guardian.py`: datos personales y credenciales
- [x] Pruebas portadas de `pruebas_guardian.js` y de la sección A de privacidad (máscaras, falsos positivos, nombres).
- [x] Pruebas de las diferencias: `p` pegada a una CURP, correo con acentos, texto NFD.
- [x] Implementación de las máscaras en el orden de U3.
- [x] Prueba de que `NOMBRES` y `APELLIDOS` son iguales al JSON.

**Listo cuando:** las pruebas pasan y el resultado no tiene campo de contacto.

## T4. `guardian.py`: banderas y límites
- [x] Pruebas portadas: inyección, vacío, "VPN", credencial más inyección, `None`.
- [x] Implementación de `bloqueado` y `vacio`.
- [x] `test_guardian_limites.py`: los 10 sondeos H-6, el nombre fuera de la lista y el falso positivo "sin aprobación".

**Listo cuando:** pasan y cada límite queda afirmado como comportamiento actual.

## T5. `riesgo.py`: listas
- [x] Pruebas: 29 casos de tabla (directos y pasando por `guardar`) y casos de emergencia solo con EM-1.
- [x] `criterio_desde_fila`, `validar_criterios`, `extraer_montos_mxn`, `evaluar_listas`.
- [x] DP-2: un criterio base con `activo` en "no" sigue activando; uno agregado por la empresa no.
- [x] DP-3: "150.000 pesos" y "1.5 millones" escalan; un monto bajo el umbral no.
- [x] Prueba con `NBSP`.

**Listo cuando:** todas pasan y la fila base ausente lanza error.

## T6. `riesgo.py`: texto original (DP-1)
- [x] Pruebas que fallan: "la clave es que hay fuego en bodega" y "Mi token es urgente: nos van a clausurar el almacén".
- [x] Evaluar enmascarado y original; el original solo agrega criterios.
- [x] Prueba de que ningún fragmento del original aparece en el resultado (evidencia fija).
- [x] Prueba que documenta el falso positivo aceptado (una clave que contiene "fuego").

**Listo cuando:** ambos casos activan su criterio y la prueba de fuga pasa.

## T7. `riesgo.py`: señal del Enrutador y precedencia
- [x] Pruebas de la señal: literal, inventada, menos de 3 y más de 20 palabras, tipo desconocido, `None`.
- [x] `validar_senal` y `evaluar_senal`.
- [x] `test_precedencia.py`: inyección más demanda; bloqueado sin riesgo; emergencia más escalamiento (dos destinos); vacío; trabajo normal.
- [x] `decidir_precedencia` y `destinos_de_aviso`.

**Listo cuando:** los criterios de precedencia de la spec 001 que no requieren envío pasan sin modelo.

## T8. `prioridad.py`
- [x] Pruebas: 9 combinaciones, BR-3, sin fila, horas inválidas (incluidas `nan` e `inf`).
- [x] `calcular_prioridad`.

**Listo cuando:** pasan (NFR-14).

## T9. `sla.py`
- [x] Pruebas portadas de `pruebas_sla.js`: mismo día, fin de semana, festivo, comida, bordes, UTC, cambio de año, tope.
- [x] Pruebas nuevas: julio da `-06:00`, sin zona se rechaza, `festivos=None` anota, segundos como U3, calendario inválido.
- [x] `calendario_desde_fila`, `sumar_horas_habiles`, `calcular_fecha_limite`.

**Listo cuando:** pasan (NFR-15). Si julio no da `-06:00`, se corrige la versión mínima de `tzdata`.

## T10. `completitud.py`
- [x] Pruebas portadas de los casos `completitud:`, con el catálogo de 3 filas de U3 dentro de la prueba.
- [x] DP-4: VPN sin ningún campo hace 3 preguntas y transfiere por `preguntas_agotadas`.
- [x] `faltante`, `pregunta_valida`, `plantilla`, `evaluar_completitud`.

**Listo cuando:** pasan y el resultado no contiene prioridad ni horas.

## T11. Cierre y evidencia
- [x] Introducir un import prohibido, ver fallar la prueba de arquitectura y quitarlo.
- [x] Guardar la salida de `uv run pytest -v` en `diseno/evidencia/etapa-1-pytest.txt`.
- [x] Comparar la tabla de paridad del plan con las pruebas escritas y anotar toda diferencia.
- [x] SRS: regla 1 de la sección 4.2 (DP-1), evidencia fija (FR-47, P-7), DP-2, DP-3 y DP-4 (H-2).
- [x] `diseno/agente.md`: nota de precedencia con DP-1 y la regla de no trazar la llamada con el texto original.
- [x] `README.md`: cómo ejecutar las pruebas.

**Listo cuando:** la evidencia se puede volver a abrir y Keff revisa los cambios del SRS. Ahí se detiene la etapa.

## T12. Ajustes del 2-dic
- [x] Montos (ESC-P4): decimales tras millares, `MXN`/`USD` antes o después de la cifra y `US$` (DP-5, P-13).
- [x] Controles bajo el umbral, borde de 100 000 exactos y umbral por empresa (ALFA y BETA).
- [x] Límites declarados con prueba: "$2000k" y "medio millón de pesos".
- [x] Caracteres invisibles Cf: `quitar_invisibles` en `guardar` y `normalizar` (DP-6, P-14).
- [x] Pruebas de no regresión: ZWJ entre emojis, acentos, NBSP, saltos de línea, números sin moneda.
- [x] Límites declarados con prueba: invisible como separador, U+3164 y U+2800, homoglifos.
- [x] `plan.md` (sección 8), SRS (P-13 y P-14) y `etapa-1-pytest.txt` actualizados.

