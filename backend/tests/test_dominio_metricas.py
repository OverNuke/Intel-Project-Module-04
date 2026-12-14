"""SDD 016: cada formula de `diseno/metricas.md`, sin base ni web."""

from ariadna.dominio.metricas import resumir


def fila(decision=None, motivo=None, *, registrado_en=None, recibido_en="2026-12-01T10:00:00-06:00",
         preguntas=0, canal="chat"):
    return {
        "canal": canal, "decision_aprobacion": decision, "motivo_rechazo_o_transferencia": motivo,
        "preguntas_seguimiento": preguntas, "recibido_en": recibido_en, "registrado_en": registrado_en,
    }


def registrada(minutos=5, **campos):
    return fila("aprobado", registrado_en=f"2026-12-01T10:{minutos:02d}:00-06:00", **campos)


def transferida(motivo="emergencia", **campos):
    return fila(motivo=motivo, **campos)


def test_sin_filas_no_hay_cifras_ni_divisiones_entre_cero():
    assert resumir([], {}) == {
        "desde": None,
        "terminadas": 0,
        "transferidas": {"casos": 0, "porcentaje": None},
        "motivos": [],
        "aprobacion": {"casos": 0, "resultados": [
            {"resultado": "registradas", "casos": 0, "porcentaje": None},
            {"resultado": "rechazadas", "casos": 0, "porcentaje": None},
            {"resultado": "vencidas", "casos": 0, "porcentaje": None},
        ]},
        "preguntas": {"casos": 0, "promedio": None},
        "escalamientos": [{"fuente": "lista", "casos": 0}, {"fuente": "enrutador", "casos": 0}],
        "tiempoHastaRegistro": {"casos": 0, "medianaSegundos": None},
    }


def test_las_terminadas_son_los_cuatro_grupos_y_lo_demas_no_cuenta():
    filas = [
        registrada(), fila("rechazado"), fila("expirado"), transferida(),
        fila(motivo="bloqueado"), fila(motivo="entrada_vacia"), fila(),  # bloqueada, vacia y fuera de TI
    ]
    assert resumir(filas, {})["terminadas"] == 4


def test_una_aprobada_que_termina_transferida_cuenta_solo_como_transferida():
    resumen = resumir([fila("aprobado", "prioridad_critica", canal="formulario")], {})
    assert resumen["terminadas"] == 1
    assert resumen["transferidas"]["casos"] == 1
    assert resumen["aprobacion"]["casos"] == 0


def test_con_nueve_casos_hay_conteos_y_no_porcentajes_ni_mediana():
    resumen = resumir([registrada() for _ in range(5)] + [transferida() for _ in range(4)], {})
    assert resumen["terminadas"] == 9
    assert resumen["transferidas"] == {"casos": 4, "porcentaje": None}
    assert resumen["preguntas"] == {"casos": 9, "promedio": None}
    assert resumen["tiempoHastaRegistro"] == {"casos": 5, "medianaSegundos": None}


def test_con_diez_casos_hay_tasa_de_transferencia_pero_cada_cifra_usa_su_propio_denominador():
    resumen = resumir([registrada() for _ in range(7)] + [transferida() for _ in range(3)], {})
    assert resumen["transferidas"] == {"casos": 3, "porcentaje": 30}
    assert resumen["motivos"] == [{"motivo": "emergencia", "casos": 3, "porcentaje": None}]  # 3 transferidas
    assert resumen["aprobacion"]["casos"] == 7  # sin porcentaje: menos de 10 decisiones
    assert resumen["aprobacion"]["resultados"][0] == {"resultado": "registradas", "casos": 7, "porcentaje": None}


def test_los_motivos_y_los_resultados_se_reparten_sobre_su_total():
    filas = [transferida("falla_modelo") for _ in range(6)] + [transferida("escalamiento") for _ in range(4)]
    filas += [registrada() for _ in range(8)] + [fila("rechazado"), fila("expirado")]
    resumen = resumir(filas, {})
    assert resumen["motivos"] == [
        {"motivo": "escalamiento", "casos": 4, "porcentaje": 40},
        {"motivo": "falla_modelo", "casos": 6, "porcentaje": 60},
    ]
    assert [r["porcentaje"] for r in resumen["aprobacion"]["resultados"]] == [80, 10, 10]


def test_las_preguntas_por_solicitud_no_cuentan_el_formulario():
    filas = [registrada(preguntas=2) for _ in range(10)]
    filas += [registrada(canal="formulario") for _ in range(10)]
    assert resumir(filas, {})["preguntas"] == {"casos": 10, "promedio": 2.0}


def test_el_tiempo_hasta_el_registro_es_la_mediana_de_las_registradas():
    filas = [registrada(minutos=m) for m in (1, 2, 3, 4, 5, 6, 7, 8, 9, 30)] + [transferida()]
    assert resumir(filas, {})["tiempoHastaRegistro"] == {"casos": 10, "medianaSegundos": 330}


def test_con_un_numero_impar_la_mediana_es_el_valor_de_en_medio():
    filas = [registrada(minutos=m) for m in (1, 2, 3, 4, 5, 6, 7, 8, 9, 30, 40)]
    assert resumir(filas, {})["tiempoHastaRegistro"] == {"casos": 11, "medianaSegundos": 360}


def test_desde_es_el_primer_mensaje_recibido_de_cualquier_fila():
    filas = [
        registrada(recibido_en="2026-12-02T09:00:00-06:00"),
        fila(motivo="bloqueado", recibido_en="2026-12-01T08:00:00-06:00"),
    ]
    assert resumir(filas, {})["desde"] == "2026-12-01T08:00:00-06:00"


def test_los_escalamientos_se_muestran_como_conteo_por_fuente():
    assert resumir([], {"lista": 3})["escalamientos"] == [
        {"fuente": "lista", "casos": 3}, {"fuente": "enrutador", "casos": 0},
    ]
