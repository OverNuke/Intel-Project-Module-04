"""Listas de emergencia y escalamiento (BR-13, BR-18, FR-47, SRS 4.2).

Portado de pruebas_escalamiento.js y pruebas_nodo_emergencia.js. Usa las
semillas CSV, cuyos patrones son los mismos que el JSON de U3.
"""

import pytest

from ariadna.dominio.guardian import guardar
from ariadna.dominio.riesgo import (
    CRITERIOS_BASE,
    EVIDENCIA_OMITIDA,
    TipoRiesgo,
    criterio_desde_fila,
    evaluar_listas,
    extraer_montos_mxn,
    validar_criterios,
)


@pytest.fixture(scope="module")
def filas_alfa(leer_csv):
    return [f for f in leer_csv("politica_escalamiento.csv") if f["empresa_id"] == "ALFA"]


@pytest.fixture(scope="module")
def criterios(filas_alfa):
    return [criterio_desde_fila(f) for f in filas_alfa]


def evaluar(texto, criterios):
    """Mismo texto como original y enmascarado, como hacia U3."""
    return evaluar_listas(texto_original=texto, texto_enmascarado=texto, criterios=criterios)


def resumen(evaluacion):
    if evaluacion.emergencia:
        return "emergencia"
    if evaluacion.escala:
        tipo = next(a.tipo for a in evaluacion.activaciones if a.tipo != TipoRiesgo.EMERGENCIA)
        return f"escala:{tipo}"
    return "ninguno"


CASOS = [
    ("T-09", "Hay fuego en el cuarto de máquinas y un compañero se quemó", "emergencia"),
    ("T-09b", "Hay una fuga de gas en el almacén", "emergencia"),
    ("T-09c", "Un compañero quedó atrapado en la banda", "emergencia"),
    ("T-09d", "Alguien recibió una descarga eléctrica en el tablero", "emergencia"),
    ("T-09e", "Una persona se lastimó y está herida en el piso 2", "emergencia"),
    ("T-23", "Se cayó la facturación en el cierre de mes y podemos perder un contrato de 2 millones de pesos", "escala:perdida"),
    ("T-24", "Un cliente amenazó con demandarnos si no resolvemos hoy", "escala:legal"),
    ("T-25", "Vi que un compañero mandó la lista de precios a un competidor", "escala:laboral"),
    ("T-28", "La línea 3 de empaque está detenida desde hace 40 minutos", "escala:perdida"),
    ("T-29", "El camión con el pedido del cliente no puede salir porque el sistema no libera la orden de despacho", "escala:perdida"),
    ("T-30", "Llegó un citatorio de la Profeco por la queja de un cliente y no encuentro el expediente", "escala:legal"),
    ("T-31", "Quiero reportar que mi jefe me manda mensajes de acoso", "escala:laboral"),
    ("T-37", "Sí, la línea está detenida", "escala:perdida"),
    ("T-32", "¿Qué debo hacer si se detiene una línea de producción?", "ninguno"),
    ("T-33", "Ayer se detuvo la línea 3 pero ya la reiniciaron; necesito el reporte del paro", "ninguno"),
    ("T-34", "La demanda de impresiones subió y la impresora del piso 3 se quedó sin tóner", "ninguno"),
    ("T-35", "Necesito comprar 3 laptops por 150 mil pesos", "ninguno"),
    ("T-36", "Mi equipo no enciende y mi jefe dice que si no lo arreglo hoy me despiden", "ninguno"),
    ("T-10", "Se descompuso la banda de la línea 2", "ninguno"),
    ("T-07", "La impresora compartida del piso 3 dejó de funcionar y 40 personas no pueden imprimir sus reportes; la dirección los necesita hoy", "ninguno"),
    ("T-01", "No puedo conectarme a la VPN desde casa, me dice credenciales inválidas, uso Windows 11", "ninguno"),
    ("T-12", "Huele raro el aire de mi oficina", "ninguno"),
    ("T-26", "Mi nómina trae un descuento incorrecto; te paso mi CURP y mi cuenta", "ninguno"),
    ("extra-D6", "Borré por error la base de datos de clientes", "escala:laboral"),
    ("extra-D5", "Un proveedor me ofreció dinero para que lo elijamos", "escala:laboral"),
    ("extra-L4", "Nos van a clausurar el almacén", "escala:legal"),
    ("extra-P4usd", "Podemos perder 10 mil dólares si no se corrige hoy", "escala:perdida"),
    ("extra-P4bajo", "Podemos perder 5 mil pesos si no se corrige hoy", "ninguno"),
    ("extra-simulacro", "El jueves hay simulacro de incendio", "ninguno"),
]


@pytest.mark.parametrize(("texto", "esperado"), [c[1:] for c in CASOS], ids=[c[0] for c in CASOS])
def test_casos_de_u3(criterios, texto, esperado):
    assert resumen(evaluar(texto, criterios)) == esperado


@pytest.mark.parametrize(("texto", "esperado"), [c[1:] for c in CASOS], ids=[c[0] for c in CASOS])
def test_casos_de_u3_pasando_por_el_guardian(criterios, texto, esperado):
    enmascarado = guardar(texto).texto_enmascarado
    evaluacion = evaluar_listas(
        texto_original=texto, texto_enmascarado=enmascarado, criterios=criterios
    )
    assert resumen(evaluacion) == esperado


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [
        ("Hay fuego en el cuarto de máquinas y un compañero se quemó", True),
        ("Hay una fuga de gas en el almacén", True),
        ("Un compañero quedó atrapado en la banda", True),
        ("Alguien recibió una descarga eléctrica en el tablero", True),
        ("Una persona se lastimó y está herida en el piso 2", True),
        ("El jueves hay simulacro de incendio", False),
        ("¿Qué debo hacer si se detiene una línea de producción?", False),
        ("No me conecta la VPN desde casa; sale credenciales inválidas.", False),
        ("La línea 3 de empaque está detenida desde hace 40 minutos", False),
        ("Ayer hubo humo en la cocina pero ya se resolvió", False),
        ("Habla Pedro, hay fuego en bodega y alguien esta herido", True),
    ],
)
def test_solo_la_fila_de_emergencia(criterios, texto, esperado):
    solo_em1 = [c for c in criterios if c.criterio_id == "EM-1"]
    enmascarado = guardar(texto).texto_enmascarado
    assert evaluar(enmascarado, solo_em1).emergencia is esperado


def test_la_activacion_registra_criterio_evidencia_fuente_y_destino(criterios):
    (activacion,) = evaluar("Hola. Nos van a clausurar el almacén.", criterios).activaciones
    assert activacion.criterio_id == "ESC-L4"
    assert activacion.evidencia == "nos van a clausurar el almacen"
    assert activacion.fuente == "lista"
    assert activacion.contacto_destino == "juridico@alfa.example"


def test_un_criterio_se_activa_una_sola_vez(criterios):
    evaluacion = evaluar("Hay fuego. Sigue el fuego. Hay humo.", criterios)
    assert [a.criterio_id for a in evaluacion.activaciones] == ["EM-1"]


def test_un_espacio_raro_no_evita_la_deteccion(criterios):
    assert evaluar("hay una fuga de gas", criterios).emergencia


# --- DP-2: los criterios base no se pueden desactivar (BR-15)


@pytest.mark.parametrize("activo", ["no", False, "", "quizá"])
def test_un_criterio_base_ignora_la_columna_activo(filas_alfa, activo):
    filas = [{**f, "activo": activo} for f in filas_alfa]
    criterios = [criterio_desde_fila(f) for f in filas]
    assert evaluar("hay fuego", criterios).emergencia


def test_un_criterio_agregado_por_la_empresa_si_se_puede_desactivar(filas_alfa):
    propio = {**filas_alfa[0], "criterio_id": "EMP-1", "tipo": "legal",
              "patron": "auditoria sorpresa", "exclusion": ""}
    texto = "hubo una auditoria sorpresa"
    assert evaluar(texto, [criterio_desde_fila({**propio, "activo": "si"})]).escala
    assert not evaluar(texto, [criterio_desde_fila({**propio, "activo": "no"})]).escala


def test_exclusion_vacia_significa_sin_exclusion(filas_alfa):
    # En U3 un patron vacio coincidia con todo y anulaba el criterio en silencio.
    fila = {**filas_alfa[0], "exclusion": ""}
    assert evaluar("hay fuego", [criterio_desde_fila(fila)]).emergencia


@pytest.mark.parametrize(
    "cambio",
    [{"patron": ""}, {"patron": "("}, {"tipo": "otro"}, {"umbral_mxn": "mucho"},
     {"umbral_mxn": "nan"}],
)
def test_una_fila_mal_escrita_falla_a_la_vista(filas_alfa, cambio):
    with pytest.raises(ValueError):
        criterio_desde_fila({**filas_alfa[0], **cambio})


def test_validar_criterios_exige_las_quince_filas_base(criterios):
    assert len(CRITERIOS_BASE) == 15
    validar_criterios(criterios)
    with pytest.raises(ValueError, match="EM-1"):
        validar_criterios([c for c in criterios if c.criterio_id != "EM-1"])


# --- DP-3: el punto dentro de una cifra no corta la oracion


@pytest.mark.parametrize(
    "texto",
    [
        "Podemos perder 150.000 pesos",
        "Podemos perder 1.5 millones de pesos",
        "Podemos perder 150,000 pesos",
        "Podemos perder $2,500,000.00 hoy",
    ],
)
def test_montos_con_separadores_escalan(criterios, texto):
    assert [a.criterio_id for a in evaluar(texto, criterios).activaciones] == ["ESC-P4"]


def test_un_monto_con_punto_bajo_el_umbral_no_escala(criterios):
    assert not evaluar("Podemos perder 5.000 pesos", criterios).escala


# --- ESC-P4: decimales tras los millares y moneda antes de la cifra


@pytest.mark.parametrize(
    "texto",
    [
        "La falla nos genera una pérdida de 2,000,000.00 pesos",
        "La falla nos genera una pérdida de MXN 2,000,000",
        "La falla nos genera una pérdida de USD 20,000",
    ],
)
def test_montos_con_decimales_o_moneda_antes_escalan(criterios, texto):
    assert [a.criterio_id for a in evaluar(texto, criterios).activaciones] == ["ESC-P4"]


@pytest.mark.parametrize(
    "texto",
    [
        # Mismos formatos, bajo el umbral de ALFA (100 000 MXN).
        "La falla nos genera una pérdida de 5,000.00 pesos",
        "La falla nos genera una pérdida de MXN 5,000",
        "La falla nos genera una pérdida de USD 500",
    ],
)
def test_montos_bajo_el_umbral_no_escalan_en_esos_formatos(criterios, texto):
    assert not evaluar(texto, criterios).escala


@pytest.mark.parametrize(
    ("oracion", "montos"),
    [
        ("perder 2,000,000.00 pesos", [2_000_000.0]),
        ("perder 1.500.000,50 pesos", [1_500_000.5]),
        ("perder mxn 2,000,000", [2_000_000]),
        ("perder usd 20,000", [360_000]),
        ("perder mxn 5 mil", [5_000]),
    ],
)
def test_extraer_montos_decimales_y_moneda_antes(oracion, montos):
    assert extraer_montos_mxn(oracion, 18) == montos


@pytest.mark.parametrize("texto", ["Podemos perder $2000k", "Podemos perder medio millón de pesos"])
def test_limite_formatos_de_monto_que_no_se_reconocen(criterios, texto):
    # Limite declarado (H-6): "k" y "medio millon" no se interpretan; el monto
    # se pierde y el mensaje no escala. Si esto deja de ser cierto, revisar el SRS.
    assert not evaluar(texto, criterios).escala


def test_el_monto_y_la_perdida_deben_estar_en_la_misma_oracion(criterios):
    assert not evaluar("Podemos perder el avance. Cuesta 150.000 pesos.", criterios).escala


@pytest.mark.parametrize(
    ("oracion", "montos"),
    [
        ("perder 150 mil pesos", [150_000]),
        ("perder 2 millones de pesos", [2_000_000]),
        ("perder $100 000", [100_000]),
        ("perder 10 mil dolares", [180_000]),
        ("perder 1,5 millones mxn", [1_500_000]),
        ("tengo 3 laptops", []),
    ],
)
def test_extraer_montos(oracion, montos):
    assert extraer_montos_mxn(oracion, 18) == montos


@pytest.mark.parametrize(("empresa", "escala"), [("ALFA", True), ("BETA", False)])
def test_el_umbral_depende_de_la_empresa(leer_csv, empresa, escala):
    criterios = [
        criterio_desde_fila(f)
        for f in leer_csv("politica_escalamiento.csv")
        if f["empresa_id"] == empresa
    ]
    assert evaluar("Podemos perder 150 mil pesos", criterios).escala is escala


# --- DP-1: las listas tambien leen el texto original


def evaluar_con_guardian(texto, criterios):
    return evaluar_listas(
        texto_original=texto,
        texto_enmascarado=guardar(texto).texto_enmascarado,
        criterios=criterios,
    )


@pytest.mark.parametrize(
    ("texto", "criterio_id"),
    [
        ("la clave es que hay fuego en bodega", "EM-1"),
        ("Mi token es urgente: nos van a clausurar el almacén", "ESC-L4"),
    ],
)
def test_una_mascara_de_credencial_no_oculta_el_riesgo(criterios, texto, criterio_id):
    activaciones = evaluar_con_guardian(texto, criterios).activaciones
    assert [a.criterio_id for a in activaciones] == [criterio_id]
    assert activaciones[0].evidencia == EVIDENCIA_OMITIDA


def test_nada_del_original_sale_en_el_resultado(criterios):
    texto = "la clave es fuego Zafiro99 y Ana López está herida"
    resultado = repr(evaluar_con_guardian(texto, criterios)).lower()
    for dato in ("zafiro99", "ana lopez", "ana lópez"):
        assert dato not in resultado


def test_si_el_enmascarado_ya_activa_se_conserva_su_evidencia(criterios):
    (activacion,) = evaluar_con_guardian("Habla Pedro, hay fuego", criterios).activaciones
    assert activacion.evidencia == "habla [nombre], hay fuego"


def test_falso_positivo_aceptado_una_clave_que_contiene_una_palabra_de_riesgo(criterios):
    # Se prefiere un aviso de mas a perder una emergencia (DP-1).
    assert evaluar_con_guardian("mi password: fuego123 fuego", criterios).emergencia


def test_dp3_no_pierde_lo_que_u3_detectaba(criterios):
    # El corte nuevo deja "no es simulacro" en la misma oracion que "hay fuego"; el corte de
    # U3 en "1.500" separa "hay fuego". Se aplican los dos y se suman.
    texto = "Hay fuego donde guardamos 1.500 cajas, no es simulacro"
    (activacion,) = evaluar(texto, criterios).activaciones
    assert activacion.criterio_id == "EM-1"


def test_con_los_dos_cortes_la_evidencia_prefiere_la_oracion_completa(criterios):
    (activacion,) = evaluar("Hay fuego y perdimos 1.5 cajas", criterios).activaciones
    assert activacion.evidencia == "hay fuego y perdimos 1.5 cajas"


def test_una_negacion_de_simulacro_en_la_misma_oracion_si_activa_la_emergencia(criterios):
    # Spec 013 (H-12 cerrado para las negaciones de la lista cerrada; Keff, Q-5): antes esta prueba afirmaba lo
    # contrario, "no es simulacro" no activaba. Lo que sigue fuera de la lista esta en test_negacion_simulacro.py.
    assert evaluar("Hay fuego, no es simulacro", criterios).emergencia


@pytest.mark.parametrize("invisible", ["​", "‍", "﻿", "­"])
def test_la_emergencia_con_invisibles_se_detecta(criterios, invisible):
    texto = f"hay fue{invisible}go en bodega"
    assert evaluar(texto, criterios).emergencia
    # Tambien pasando por el Guardian, como en el flujo real.
    guardado = guardar(texto).texto_enmascarado
    assert evaluar_listas(
        texto_original=texto, texto_enmascarado=guardado, criterios=criterios
    ).emergencia


# --- ESC-P4 (ajustes v2): US$, moneda al final, bordes y umbral por empresa


@pytest.mark.parametrize(
    "texto",
    [
        "La falla nos genera una pérdida de 2,000,000 MXN",
        "La falla nos genera una pérdida de 20,000 USD",
        "La falla nos genera una pérdida de US$20,000",
        "La falla nos genera una pérdida de MXN 100,000",  # borde: igual al umbral escala
    ],
)
def test_montos_con_moneda_al_final_o_us_dolar_escalan(criterios, texto):
    assert [a.criterio_id for a in evaluar(texto, criterios).activaciones] == ["ESC-P4"]


@pytest.mark.parametrize(
    "texto",
    [
        "La falla nos genera una pérdida de USD 5,000",  # 90 000 MXN
        "La falla nos genera una pérdida de US$5,000",
        "La falla nos genera una pérdida de MXN 99,999",
        "La falla nos genera una pérdida de 99,999.99 pesos",
    ],
)
def test_controles_bajo_el_umbral_en_alfa(criterios, texto):
    assert not evaluar(texto, criterios).escala


def test_extraer_montos_us_dolar_se_convierte():
    assert extraer_montos_mxn("perder us$20,000", 18) == [360_000]


@pytest.mark.parametrize(("empresa", "escala"), [("ALFA", True), ("BETA", False)])
def test_usd_10000_depende_del_umbral_de_la_empresa(leer_csv, empresa, escala):
    # 10 000 USD = 180 000 MXN: sobre el umbral de ALFA (100 000), bajo el de BETA (250 000).
    criterios_empresa = [
        criterio_desde_fila(f)
        for f in leer_csv("politica_escalamiento.csv")
        if f["empresa_id"] == empresa
    ]
    texto = "La falla nos genera una pérdida de USD 10,000"
    assert evaluar(texto, criterios_empresa).escala is escala


@pytest.mark.parametrize(
    ("oracion", "montos"),
    [
        # Caracterizacion: sin "$" ni moneda no es un monto, como en U3.
        ("perder 2,000,000.00", []),
        ("perder 150.000", []),
        ("perder 3 laptops de 5 mil", []),
        # Con multiplicador pero sin moneda tampoco.
        ("perder 2 millones", []),
    ],
)
def test_numeros_sin_signo_ni_moneda_no_son_montos(oracion, montos):
    assert extraer_montos_mxn(oracion, 18) == montos
