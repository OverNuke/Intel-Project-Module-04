"""Contratos de los cuatro agentes (FR-8, FR-9, FR-13, FR-18, NFR-36). Sin modelos reales."""

import json

import pytest

from ariadna.agentes import contratos as c

AREAS = [c.Area(codigo="TI", nombre="Tecnologías de la información", palabras_clave=["vpn", "correo"])]
CATALOGO = [
    c.CategoriaCatalogo(
        categoria="Red y VPN", subcategoria="Acceso remoto", campos_obligatorios=["dispositivo"]
    )
]


# --- Entradas: se serializan como JSON y no llevan contactos ni catálogos de más


def test_las_cuatro_entradas_se_serializan_a_json():
    entradas = [
        c.EntradaEnrutador(texto="No conecta la VPN", areas=AREAS),
        c.EntradaValidador(mensajes=["No conecta la VPN"], catalogo=CATALOGO),
        c.EntradaClasificador(mensajes=["m"], campos={"dispositivo": "laptop"}, catalogo=CATALOGO),
        c.EntradaRedactor(
            categoria="Red y VPN", subcategoria="Acceso remoto", impacto="Alto", urgencia="Media",
            campos={"dispositivo": "laptop"}, mensajes=["m"],
        ),
    ]
    for entrada in entradas:
        assert isinstance(json.loads(entrada.model_dump_json()), dict)


def test_la_entrada_del_enrutador_no_tiene_catalogo_ni_contactos():  # NFR-36
    campos = set(c.EntradaEnrutador.model_fields)
    assert campos == {"texto", "areas"}
    assert set(c.Area.model_fields) == {"codigo", "nombre", "palabras_clave"}


# --- Salidas


def test_salida_valida_del_enrutador():
    salida = c.interpretar(
        c.SalidaEnrutador,
        {
            "ruta": "incidente",
            "area": "TI",
            "escalamiento": {"tipo": "legal", "criterio": "ESC-L1", "evidencia": "nos van a demandar"},
        },
    )
    assert salida.ruta == "incidente" and salida.area == "TI"
    assert salida.escalamiento.tipo == "legal"


def test_la_salida_del_enrutador_acepta_json_en_texto():
    salida = c.interpretar(c.SalidaEnrutador, json.dumps({"ruta": "solicitud", "area": "TI"}))
    assert salida.ruta == "solicitud" and salida.escalamiento is None


@pytest.mark.parametrize("ruta", ["incidente", "solicitud", "falta_informacion", "fuera_de_alcance"])
def test_las_cuatro_rutas_validas(ruta):
    assert c.interpretar(c.SalidaEnrutador, {"ruta": ruta}).ruta == ruta


def test_escalamiento_tipo_libre_no_falla_lo_valida_el_dominio():
    salida = c.interpretar(
        c.SalidaEnrutador,
        {"ruta": "incidente", "escalamiento": {"tipo": "invento", "evidencia": "x"}},
    )
    assert salida.escalamiento.tipo == "invento"


def test_un_campo_extra_se_descarta_sin_error_y_no_queda_en_el_objeto():
    salida = c.interpretar(
        c.SalidaClasificador,
        {"categoria": "Red y VPN", "subcategoria": "Acceso remoto", "prioridad": "Crítica",
         "enviar_a": "externo@otro.example"},
    )
    assert not hasattr(salida, "prioridad") and not hasattr(salida, "enviar_a")
    assert "Crítica" not in salida.model_dump_json()
    assert "externo@otro.example" not in salida.model_dump_json()


@pytest.mark.parametrize(
    ("modelo", "dato"),
    [
        (c.SalidaEnrutador, {"ruta": "inexistente"}),
        (c.SalidaEnrutador, {}),
        (c.SalidaEnrutador, "esto no es json"),
        (c.SalidaEnrutador, "[1, 2]"),
        (c.SalidaEnrutador, None),
        (c.SalidaClasificador, {"categoria": "x"}),
        (c.SalidaRedactor, {"resumen": "solo resumen"}),
        (c.SalidaValidador, {"campos": "no es un dict"}),
    ],
)
def test_una_salida_invalida_lanza_error_de_modelo(modelo, dato):
    with pytest.raises(c.ErrorDeModelo):
        c.interpretar(modelo, dato)


def test_salidas_del_validador_y_del_redactor():
    validador = c.interpretar(
        c.SalidaValidador,
        {"categoria_candidata": "Red y VPN", "campos": {"dispositivo": None}, "faltantes": ["dispositivo"],
         "pregunta": "¿Qué dispositivo usas?"},
    )
    assert validador.faltantes == ["dispositivo"] and validador.campos == {"dispositivo": None}
    vacio = c.interpretar(c.SalidaValidador, {})
    assert vacio.campos == {} and vacio.faltantes == [] and vacio.pregunta is None
    redactor = c.interpretar(c.SalidaRedactor, {"resumen": "r", "descripcion": "d"})
    assert (redactor.resumen, redactor.descripcion) == ("r", "d")


# --- Errores


def test_los_dos_errores_son_distintos():
    assert issubclass(c.ErrorDeModelo, Exception) and issubclass(c.FallaDeModelo, Exception)
    assert not issubclass(c.FallaDeModelo, c.ErrorDeModelo)
    assert not issubclass(c.ErrorDeModelo, c.FallaDeModelo)


def test_el_error_de_modelo_conserva_la_causa():
    with pytest.raises(c.ErrorDeModelo) as info:
        c.interpretar(c.SalidaEnrutador, {"ruta": "inexistente"})
    assert info.value.__cause__ is not None


def test_el_modulo_solo_importa_pydantic_y_biblioteca_estandar():
    import ast
    from pathlib import Path

    fuente = Path(c.__file__).read_text(encoding="utf-8")
    raices = set()
    for nodo in ast.walk(ast.parse(fuente)):
        if isinstance(nodo, ast.Import):
            raices |= {a.name.split(".")[0] for a in nodo.names}
        elif isinstance(nodo, ast.ImportFrom) and nodo.level == 0:
            raices.add(nodo.module.split(".")[0])
    assert raices <= {"json", "typing", "pydantic", "__future__"}, raices
