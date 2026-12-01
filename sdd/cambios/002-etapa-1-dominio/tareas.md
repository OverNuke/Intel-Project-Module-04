# Tareas: etapa 1, reglas de dominio en Python

**Estado:** aprobadas por Keff; T0 y T1 terminadas, sigue T2. **Plan:** `plan.md` (DP-1 a DP-4 y secciones citadas).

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
- [ ] `normalizar`: minúsculas, sin acentos, `NBSP` como espacio, conserva saltos de línea.
- [ ] `a_bool`: `"si"`/`True`, `"no"`/`False`, error con cualquier otro valor.

**Listo cuando:** las pruebas de ambas funciones pasan.

## T3. `guardian.py`: datos personales y credenciales
- [ ] Pruebas portadas de `pruebas_guardian.js` y de la sección A de privacidad (máscaras, falsos positivos, nombres).
- [ ] Pruebas de las diferencias: `p` pegada a una CURP, correo con acentos, texto NFD.
- [ ] Implementación de las máscaras en el orden de U3.
- [ ] Prueba de que `NOMBRES` y `APELLIDOS` son iguales al JSON.

**Listo cuando:** las pruebas pasan y el resultado no tiene campo de contacto.

## T4. `guardian.py`: banderas y límites
- [ ] Pruebas portadas: inyección, vacío, "VPN", credencial más inyección, `None`.
- [ ] Implementación de `bloqueado` y `vacio`.
- [ ] `test_guardian_limites.py`: los 10 sondeos H-6, el nombre fuera de la lista y el falso positivo "sin aprobación".

**Listo cuando:** pasan y cada límite queda afirmado como comportamiento actual.

## T5. `riesgo.py`: listas
- [ ] Pruebas: 29 casos de tabla (directos y pasando por `guardar`) y casos de emergencia solo con EM-1.
- [ ] `criterio_desde_fila`, `validar_criterios`, `extraer_montos_mxn`, `evaluar_listas`.
- [ ] DP-2: un criterio base con `activo` en "no" sigue activando; uno agregado por la empresa no.
- [ ] DP-3: "150.000 pesos" y "1.5 millones" escalan; un monto bajo el umbral no.
- [ ] Prueba con `NBSP`.

**Listo cuando:** todas pasan y la fila base ausente lanza error.

## T6. `riesgo.py`: texto original (DP-1)
- [ ] Pruebas que fallan: "la clave es que hay fuego en bodega" y "Mi token es urgente: nos van a clausurar el almacén".
- [ ] Evaluar enmascarado y original; el original solo agrega criterios.
- [ ] Prueba de que ningún fragmento del original aparece en el resultado (evidencia fija).
- [ ] Prueba que documenta el falso positivo aceptado (una clave que contiene "fuego").

**Listo cuando:** ambos casos activan su criterio y la prueba de fuga pasa.

## T7. `riesgo.py`: señal del Enrutador y precedencia
- [ ] Pruebas de la señal: literal, inventada, menos de 3 y más de 20 palabras, tipo desconocido, `None`.
- [ ] `validar_senal` y `evaluar_senal`.
- [ ] `test_precedencia.py`: inyección más demanda; bloqueado sin riesgo; emergencia más escalamiento (dos destinos); vacío; trabajo normal.
- [ ] `decidir_precedencia` y `destinos_de_aviso`.

**Listo cuando:** los criterios de precedencia de la spec 001 que no requieren envío pasan sin modelo.

## T8. `prioridad.py`
- [ ] Pruebas: 9 combinaciones, BR-3, sin fila, horas inválidas (incluidas `nan` e `inf`).
- [ ] `calcular_prioridad`.

**Listo cuando:** pasan (NFR-14).

## T9. `sla.py`
- [ ] Pruebas portadas de `pruebas_sla.js`: mismo día, fin de semana, festivo, comida, bordes, UTC, cambio de año, tope.
- [ ] Pruebas nuevas: julio da `-06:00`, sin zona se rechaza, `festivos=None` anota, segundos como U3, calendario inválido.
- [ ] `calendario_desde_fila`, `sumar_horas_habiles`, `calcular_fecha_limite`.

**Listo cuando:** pasan (NFR-15). Si julio no da `-06:00`, se corrige la versión mínima de `tzdata`.

## T10. `completitud.py`
- [ ] Pruebas portadas de los casos `completitud:`, con el catálogo de 3 filas de U3 dentro de la prueba.
- [ ] DP-4: VPN sin ningún campo hace 3 preguntas y transfiere por `preguntas_agotadas`.
- [ ] `faltante`, `pregunta_valida`, `plantilla`, `evaluar_completitud`.

**Listo cuando:** pasan y el resultado no contiene prioridad ni horas.

## T11. Cierre y evidencia
- [ ] Introducir un import prohibido, ver fallar la prueba de arquitectura y quitarlo.
- [ ] Guardar la salida de `uv run pytest -v` en `diseno/evidencia/etapa-1-pytest.txt`.
- [ ] Comparar la tabla de paridad del plan con las pruebas escritas y anotar toda diferencia.
- [ ] SRS: regla 1 de la sección 4.2 (DP-1), evidencia fija (FR-47, P-7), DP-2, DP-3 y DP-4 (H-2).
- [ ] `diseno/agente.md`: nota de precedencia con DP-1 y la regla de no trazar la llamada con el texto original.
- [ ] `README.md`: cómo ejecutar las pruebas.

**Listo cuando:** la evidencia se puede volver a abrir y Keff revisa los cambios del SRS. Ahí se detiene la etapa.
