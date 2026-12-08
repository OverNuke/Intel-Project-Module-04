# Tareas: Cuentas, sesiones y roles (007)

**Estado:** implementadas y probadas (pendiente la revisión de Keff). Aprobadas el 2026-12-07 ("OK, implementa"). Incluye cambiar las pruebas existentes que se listan abajo; ninguna otra se toca.
**Rama:** `sdd/sesiones-y-roles` (sin commit). **Línea base (reproducida):** 1651 pasan, 2 excluidas, en tres tandas (`tests/test_[a-f]*` 643 + `[g-h]*` 409 + `[i-z]*` 599). Entorno: `UV_PROJECT_ENVIRONMENT=$HOME/venv-ariadna` (fuera de la carpeta del repo).

## Prueba que falla
- [x] `tests/test_acceso_cuentas.py` (A15, A16, scrypt, siembra y rotación)
- [x] `tests/test_acceso_sesiones.py` (A8, A9, tope, renovar)
- [x] `tests/test_api_sesion.py` (A1, A2, A3, A4, cookie)
- [x] `tests/test_api_roles.py` (A5, A10, A11, A12)
- [x] `tests/test_api_hilos_con_dueno.py` (A6, A7)
- [x] `tests/test_api_mis_solicitudes.py` (A14)
- [x] `tests/test_api_privacidad_acceso.py` (A13)
- [x] Cada una se corre y se muestra fallando por la razón correcta (falta el módulo o la ruta), no por un error de la prueba.

## Implementación
- [x] `infraestructura/acceso_db.py`, `aplicacion/acceso.py`, `api/acceso.py` (límites e `origen_permitido`), `api/app.py`, `api/fabrica.py`
- [x] `infraestructura/esquema.py` + `mesa_db.py`: columna `aprobador_cuenta_id` y `anotar_aprobador`/`soltar_aprobador`
- [x] `scripts/generar_secretos.py` (`ARIADNA_CLAVE_*`), `backend/.env.example`
- [x] No cambian: `grafo/`, `dominio/`, `agentes/`, `grafo/puertos.py` (se comprueba con `git diff --stat`)

## Pruebas existentes que se modifican (aprobadas)
| Archivo | Qué cambia |
| --- | --- |
| `tests/ayudas_api.py` | `basic()` y `Credenciales` salen; entran `acceso_de`, `iniciar_sesion` y `app_de` con cuentas sembradas y reloj propio |
| `tests/test_api_http.py` | Las del chat y la mesa usan sesión (la fixture `abrir` entra como TI). **Se eliminan por la spec:** `test_sin_credenciales_buenas_la_mesa_responde_401`, `test_cinco_fallos_bloquean_la_ip_durante_un_minuto`, `test_pedir_sin_credenciales_no_cuenta_como_intento`, `test_sin_las_variables_de_la_mesa_no_hay_credenciales_y_no_se_citan_valores`, `test_las_credenciales_no_se_muestran_al_imprimirlas`. **Se reescriben:** `test_aprobar_desde_otro_sitio…` y `test_desde_el_mismo_sitio…` (con sesión) |
| `tests/test_api_arranque.py` | `ENTORNO` con `ARIADNA_CLAVE_*`; las páginas de `/mesa` entregan el índice sin credenciales (006 A21 → 007); `/api/nada` y `/api/hilos` sin sesión responden 401 (precisión 6) |
| `tests/test_api_simultaneidad.py` | Solo el helper: el cliente entra con sesión; ningún assert cambia |
| `tests/test_generar_secretos.py` | `NOMBRES` y `PLANTILLA` con las cuatro variables; `leer_credenciales` → `leer_claves` |

## Prueba que pasa y evidencia
- [x] Las nuevas pasan; la suite completa en tandas; salida en `diseno/evidencia/acceso-pytest.txt`
- [x] Cada prueba reescrita se compara con su original: el mismo escenario, no un assert más flojo (`git diff -U0` de los cuatro archivos: solo salen `headers=basic()` y las pruebas que la spec elimina)

## SRS y diseño actualizados
- [x] `diseno/sistema.md` (flujo de acceso), nota en la spec 006 de qué criterios reemplaza esta, `.env.example`
- [x] SRS sin editar (FR-51 y FR-52 siguen como propuestas)

## Resultado
- Suite completa: 1797 pasan, 2 excluidas (línea base 1651). Salida en `diseno/evidencia/acceso-pytest.txt`; fase en rojo en `acceso-pruebas-en-rojo.txt`.
- Mutación manual: 9 de 9 cambios dañinos son detectados (tabla al final de `acceso-pytest.txt`).
- **No probado:** navegador real, Cloud Run, cookie `Secure` detrás de proxy (solo con base_url https).
