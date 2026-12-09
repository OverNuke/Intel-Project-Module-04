# Tareas: el filtro deja pasar contraseñas (011)
Plan aprobado por Keff el 2026-12-08 («comienza a implementar»). Estas tareas no tuvieron una aprobación aparte.

## A. Pruebas en rojo
- [x] A1. Filtro: corpus (27), controles (6), texto disfrazado, riesgo con credencial, tiempo (`tests/test_guardian_claves.py`)
- [x] A2. Advertencia y recorrido de punta a punta (`tests/test_app_advertencia_credencial.py`)
- [x] A3. Salida en `diseno/evidencia/claves-pruebas-en-rojo.txt`

## B. Implementación
- [x] B1. `dominio/guardian.py`: conector claro ampliado y pasada de conector débil
- [x] B2. `dominio/mensajes.py`: texto de la advertencia, anteponer y separar
- [x] B3. `aplicacion/enviar_mensaje.py` y `aplicacion/vista_hilo.py`
- [x] B4. Pruebas de límite nuevas en `tests/test_guardian_limites.py`

## C. Evidencia y documentos
- [x] C1. Suite completa sin cambiar pruebas existentes (`claves-pytest.txt`)
- [x] C2. SRS (§1.1, §2, H-6) y `diseno/`

## D. Verificación
- [x] D1. Verificador independiente con frases nuevas, escritas antes de leer el filtro (`claves-despues.txt`)

## E. Corrección tras la verificación
- [x] E1. Casos del verificador como pruebas, en rojo y luego en verde
- [x] E2. Diferencial contra el filtro anterior y frases del verificador (`claves-despues.txt`)
- [x] E3. Comprobación de los bloqueos por el mismo verificador: dos resueltos y un resto del primero
- [x] E4. Segunda corrección del resto (el inicio de la máscara) y comparador corregido. **El verificador no la volvió a comprobar.**
