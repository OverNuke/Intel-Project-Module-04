"""Campos obligatorios y preguntas (BR-2, FR-10, FR-48, D-06, D-30, D-63).

Portado de los casos "completitud:" de pruebas_tramo_b.js. Las salidas de los
modelos se simulan.
"""

import dataclasses

import pytest

from ariadna.dominio.completitud import (
    Clasificacion,
    Estado,
    Extraccion,
    evaluar_completitud,
    faltante,
    pregunta_valida,
)

# Catalogo de prueba de U3. Marca "Otro (TI)" como sensible; las semillas no.
CATALOGO = [
    {"categoria": "Red y VPN", "subcategoria": "VPN",
     "campos_obligatorios": "sistema_operativo|tipo_conexion|mensaje_error|desde_cuando",
     "sensible": "no"},
    {"categoria": "Telefonía", "subcategoria": "Línea o llamadas",
     "campos_obligatorios": "extension_o_equipo|sintoma", "sensible": "no"},
    {"categoria": "Otro (TI)", "subcategoria": "Otro",
     "campos_obligatorios": "descripcion", "sensible": "si"},
]
COMPLETOS = {"sistema_operativo": "Windows 11", "tipo_conexion": "casa",
             "mensaje_error": "credenciales inválidas", "desde_cuando": "9:00"}
SIN_SISTEMA = {**COMPLETOS, "sistema_operativo": None}
SIN_DESDE = {**COMPLETOS, "desde_cuando": None}


def clasificacion(categoria="Red y VPN", subcategoria="VPN",
                  impacto="Medio", urgencia="Media"):
    return Clasificacion(categoria, subcategoria, impacto, urgencia)


def evaluar(campos, faltantes=(), pregunta=None, clasificado=None,
            hechas=0, catalogo=CATALOGO):
    return evaluar_completitud(
        catalogo, Extraccion(campos, faltantes, pregunta),
        clasificado or clasificacion(), hechas,
    )


def test_todo_presente_es_completo():
    resultado = evaluar(COMPLETOS)
    assert resultado.estado == Estado.COMPLETO
    assert resultado.faltantes == ()
    assert resultado.pregunta is None
    assert resultado.motivo is None


def test_t03_falta_el_sistema_operativo():
    pregunta = "¿Qué sistema operativo usas en tu equipo?"
    resultado = evaluar(SIN_SISTEMA, ["sistema_operativo"], pregunta)
    assert resultado.estado == Estado.FALTAN_DATOS
    assert resultado.campo == "sistema_operativo"
    assert resultado.pregunta == pregunta
    assert resultado.preguntas_hechas == 1


def test_null_vacio_y_no_indicado_cuentan_como_faltante():
    campos = {"sistema_operativo": " ", "tipo_conexion": "No indicado",
              "mensaje_error": None, "desde_cuando": "ayer"}
    assert evaluar(campos).faltantes == (
        "sistema_operativo", "tipo_conexion", "mensaje_error"
    )


@pytest.mark.parametrize("valor", [None, "", "  ", "null", "No Indicado", "desconocido",
                                   "N/A", "ninguno"])
def test_valores_que_cuentan_como_faltante(valor):
    assert faltante(valor)


@pytest.mark.parametrize("valor", [0, "ayer", "ninguno de los dos"])
def test_valores_que_no_cuentan_como_faltante(valor):
    assert not faltante(valor)


def test_pregunta_sobre_otro_campo_se_cambia_por_la_plantilla():
    resultado = evaluar(SIN_DESDE, ["ubicacion"], "¿En qué piso estás?")
    assert resultado.campo == "desde_cuando"
    assert resultado.pregunta == "¿Puedes decirme desde cuando?"


@pytest.mark.parametrize(
    "pregunta",
    [
        "¿Qué sistema usas? ¿Y la versión?",
        "¿" + " ".join(["palabra"] * 90) + "?",
        "Dime tu sistema",
        "",
        None,
    ],
)
def test_pregunta_no_valida_se_cambia_por_la_plantilla(pregunta):
    assert not pregunta_valida(pregunta)
    resultado = evaluar(SIN_SISTEMA, ["sistema_operativo"], pregunta)
    assert resultado.pregunta == "¿Puedes decirme sistema operativo?"


@pytest.mark.parametrize(
    ("cambio", "campo"),
    [
        ({"impacto": None}, "impacto"),
        ({"urgencia": None}, "urgencia"),
        ({"urgencia": "NINGUNA"}, "urgencia"),
        ({"impacto": "alto"}, "impacto"),
    ],
)
def test_impacto_o_urgencia_fuera_de_la_escala_se_preguntan(cambio, campo):
    resultado = evaluar(COMPLETOS, clasificado=clasificacion(**cambio))
    assert resultado.estado == Estado.FALTAN_DATOS
    assert resultado.campo == campo
    assert resultado.pregunta.count("?") == 1
    assert getattr(resultado, campo) is None


def test_t05_tras_tres_preguntas_se_transfiere():
    resultado = evaluar(SIN_SISTEMA, ["sistema_operativo"], "¿SO?", hechas=3)
    assert resultado.estado == Estado.TRANSFERIR
    assert resultado.motivo == "preguntas_agotadas"
    assert resultado.faltantes == ("sistema_operativo",)
    assert resultado.pregunta is None


def test_con_dos_preguntas_hechas_todavia_pregunta_la_tercera():
    resultado = evaluar(SIN_SISTEMA, ["sistema_operativo"], "¿SO?", hechas=2)
    assert resultado.estado == Estado.FALTAN_DATOS
    assert resultado.preguntas_hechas == 3


@pytest.mark.parametrize(
    ("clasificado", "motivo"),
    [
        (clasificacion("Otro (TI)", "Otro", "Bajo", "Baja"), "categoria_sensible"),
        (clasificacion("Inventada", "X", "Bajo", "Baja"), "falla_modelo"),
    ],
)
def test_categoria_sensible_o_inventada_se_transfiere(clasificado, motivo):
    resultado = evaluar({"descripcion": "algo"}, clasificado=clasificado)
    assert resultado.estado == Estado.TRANSFERIR
    assert resultado.motivo == motivo


def test_subcategoria_desconocida_con_categoria_valida_usa_la_categoria():
    clasificado = clasificacion(subcategoria="Otra cosa")
    assert evaluar(COMPLETOS, clasificado=clasificado).estado == Estado.COMPLETO


def test_el_resultado_no_tiene_prioridad_ni_horas():
    campos = {campo.name for campo in dataclasses.fields(evaluar(COMPLETOS))}
    assert not {"prioridad", "sla_horas"} & campos


# --- D-63: con impacto Alto y urgencia Alta no se pregunta "desde_cuando"

CRITICO = clasificacion(impacto="Alto", urgencia="Alta")


def test_critico_sin_desde_cuando_queda_completo_y_no_inventa():
    resultado = evaluar(SIN_DESDE, ["desde_cuando"], "¿Desde cuándo?", clasificado=CRITICO)
    assert resultado.estado == Estado.COMPLETO
    assert resultado.faltantes == ()
    assert resultado.campos["desde_cuando"] == "No indicado"


def test_critico_con_desde_cuando_conserva_el_valor():
    assert evaluar(COMPLETOS, clasificado=CRITICO).campos["desde_cuando"] == "9:00"


def test_critico_pregunta_los_otros_campos():
    campos = {**SIN_DESDE, "sistema_operativo": None}
    resultado = evaluar(campos, ["sistema_operativo"], "¿SO?", clasificado=CRITICO)
    assert resultado.faltantes == ("sistema_operativo",)


@pytest.mark.parametrize(
    ("impacto", "urgencia"), [("Medio", "Alta"), ("Alto", "Media"), ("Bajo", "Baja")]
)
def test_otras_combinaciones_si_preguntan_desde_cuando(impacto, urgencia):
    resultado = evaluar(SIN_DESDE, ["desde_cuando"],
                        clasificado=clasificacion(impacto=impacto, urgencia=urgencia))
    assert resultado.campo == "desde_cuando"
    assert resultado.campos["desde_cuando"] is None


def test_critico_no_agrega_un_campo_que_la_categoria_no_pide():
    clasificado = clasificacion("Telefonía", "Línea o llamadas", "Alto", "Alta")
    resultado = evaluar({"extension_o_equipo": "x", "sintoma": "y"}, clasificado=clasificado)
    assert resultado.estado == Estado.COMPLETO
    assert "desde_cuando" not in resultado.campos


def test_no_modifica_los_campos_recibidos():
    campos = dict(SIN_DESDE)
    evaluar(campos, clasificado=CRITICO)
    assert campos == SIN_DESDE


# --- Semillas reales


@pytest.fixture(scope="module")
def catalogo_ti(leer_csv):
    return [
        f for f in leer_csv("catalogo_servicios.csv")
        if f["empresa_id"] == "ALFA" and f["mesa"] == "TI"
    ]


def test_dp4_vpn_sin_ningun_campo_agota_las_tres_preguntas(catalogo_ti):
    # H-2: VPN exige 4 campos y el tope es de 3 preguntas. Se mantiene U3.
    hechas = 0
    for esperado in ("sistema_operativo", "tipo_conexion", "mensaje_error"):
        # El usuario contesta una cosa por turno y aun asi no alcanza.
        campos = dict.fromkeys(
            ["sistema_operativo", "tipo_conexion", "mensaje_error", "desde_cuando"][:hechas],
            "dato",
        )
        resultado = evaluar(campos, hechas=hechas, catalogo=catalogo_ti)
        assert (resultado.estado, resultado.campo) == (Estado.FALTAN_DATOS, esperado)
        hechas = resultado.preguntas_hechas
    campos = {"sistema_operativo": "dato", "tipo_conexion": "dato", "mensaje_error": "dato"}
    resultado = evaluar(campos, hechas=hechas, catalogo=catalogo_ti)
    assert resultado.motivo == "preguntas_agotadas"
    assert resultado.faltantes == ("desde_cuando",)


def test_con_las_semillas_otro_ti_no_es_sensible(catalogo_ti):
    resultado = evaluar({"descripcion": "algo"},
                        clasificado=clasificacion("Otro (TI)", "Otro"),
                        catalogo=catalogo_ti)
    assert resultado.estado == Estado.COMPLETO


# --- Fechas que no existen (caso L2: el Validador devolvia "31 de febrero" y se aceptaba)

PREGUNTA_DE_FECHA = "La fecha que indicaste no existe en el calendario. ¿Desde cuándo ocurre el problema?"


@pytest.mark.parametrize("valor", [
    "31 de febrero", "desde el 30 de Febrero", "31 de abril", "31 de setiembre", "32 de enero", "0 de marzo",
    "29 de febrero de 2026",
])
def test_una_fecha_que_no_existe_se_borra_y_se_vuelve_a_preguntar(valor):
    r = evaluar({**COMPLETOS, "desde_cuando": valor}, faltantes=["desde_cuando"], pregunta="¿Cuándo empezó?")
    assert r.estado is Estado.FALTAN_DATOS
    assert r.campo == "desde_cuando"
    assert r.pregunta == PREGUNTA_DE_FECHA
    assert r.campos["desde_cuando"] is None
    assert r.preguntas_hechas == 1


@pytest.mark.parametrize("valor", [
    "9:00", "10", "esta mañana", "this morning", "hace 45 días", "31 de marzo", "29 de febrero",
    "29 de febrero de 2028", "1 de septiembre",
])
def test_una_fecha_posible_o_un_texto_sin_fecha_se_conserva(valor):
    r = evaluar({**COMPLETOS, "desde_cuando": valor})
    assert r.estado is Estado.COMPLETO
    assert r.campos["desde_cuando"] == valor


def test_si_falta_otro_dato_antes_se_pregunta_ese_y_la_fecha_queda_borrada():
    r = evaluar({**SIN_SISTEMA, "desde_cuando": "31 de febrero"})
    assert r.campo == "sistema_operativo"
    assert r.faltantes == ("sistema_operativo", "desde_cuando")
    assert r.campos["desde_cuando"] is None


def test_critico_con_una_fecha_que_no_existe_no_pregunta_ni_la_conserva():
    r = evaluar({**COMPLETOS, "desde_cuando": "31 de febrero"},
                clasificado=clasificacion(impacto="Alto", urgencia="Alta"))
    assert r.estado is Estado.COMPLETO
    assert r.campos["desde_cuando"] == "No indicado"


def test_una_fecha_que_no_existe_tambien_agota_las_preguntas():
    r = evaluar({**COMPLETOS, "desde_cuando": "31 de febrero"}, hechas=3)
    assert (r.estado, r.motivo) == (Estado.TRANSFERIR, "preguntas_agotadas")


def test_en_el_grafo_una_fecha_que_no_existe_vuelve_como_pregunta_y_no_crea_ticket(tmp_path):
    from ayudas import CAMPOS_VPN, armar_contexto, enviar, guion_vpn

    armado = armar_contexto(tmp_path, guiones=guion_vpn(campos={**CAMPOS_VPN, "desde_cuando": "31 de febrero"}))
    try:
        respuesta = enviar(armado, "No puedo conectarme a la VPN desde el 31 de febrero.")
        assert (respuesta.resultado, respuesta.respuesta) == ("pregunta", PREGUNTA_DE_FECHA)
        assert armado.tickets() == []
    finally:
        armado.cerrar()


def test_en_el_grafo_si_la_respuesta_trae_una_fecha_valida_el_flujo_continua(tmp_path):
    from ayudas import CAMPOS_VPN, armar_contexto, enviar, guion_vpn

    guiones = guion_vpn(campos={**CAMPOS_VPN, "desde_cuando": "31 de febrero"})
    corregido = guion_vpn()
    guiones["validador"] += corregido["validador"]
    guiones["clasificador"] += corregido["clasificador"]
    armado = armar_contexto(tmp_path, guiones=guiones)
    try:
        enviar(armado, "No puedo conectarme a la VPN desde el 31 de febrero.", id_mensaje="m1")
        respuesta = enviar(armado, "Perdón, desde esta mañana.", id_mensaje="m2")
        assert respuesta.resultado == "en_aprobacion"
    finally:
        armado.cerrar()


def test_en_el_grafo_si_la_fecha_sigue_sin_existir_se_vuelve_a_preguntar_y_al_tope_se_transfiere(tmp_path):
    from ariadna.infraestructura.semillas import cargar_configuracion
    from ayudas import CAMPOS_VPN, armar_contexto, enviar, guion_vpn

    tope = cargar_configuracion("ALFA").max_preguntas
    guiones = guion_vpn(campos={**CAMPOS_VPN, "desde_cuando": "31 de febrero"})
    guiones["validador"] *= tope + 1
    guiones["clasificador"] *= tope + 1
    armado = armar_contexto(tmp_path, guiones=guiones)
    try:
        for turno in range(tope):
            respuesta = enviar(armado, "Desde el 31 de febrero.", id_mensaje=f"m{turno}")
            assert (respuesta.resultado, respuesta.respuesta) == ("pregunta", PREGUNTA_DE_FECHA)
        assert enviar(armado, "Desde el 31 de febrero.", id_mensaje="ultimo").resultado == "transferido"
        assert armado.tickets() == []
    finally:
        armado.cerrar()
