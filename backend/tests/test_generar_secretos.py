"""`scripts/generar_secretos.py`: crea MESA_TOKEN y las claves ARIADNA_CLAVE_* con `secrets` y las escribe en el .env.

Todas las pruebas usan un archivo temporal: NUNCA el .env real.
"""

import re

import pytest

from ariadna.api.acceso import leer_claves
from mcp_mesa.servidor import configuracion_http
from scripts import generar_secretos
from scripts.generar_secretos import main

NOMBRES = ("MESA_TOKEN", "ARIADNA_CLAVE_USUARIO", "ARIADNA_CLAVE_TI", "ARIADNA_CLAVE_SUPERVISOR")
PLANTILLA = (
    "# comentario con acento: contraseña\n"
    "GOOGLE_API_KEY=sintetica-no-se-toca\n"
    "MESA_TOKEN=\n"
    "ARIADNA_CLAVE_USUARIO=\n"
    "ARIADNA_CLAVE_TI=\n"
    "ARIADNA_CLAVE_SUPERVISOR=\n"
    "# MESA_TOKEN=esto es un comentario\n"
)


def _valores(texto: str) -> dict[str, str]:
    return dict(re.findall(r"^(?:export )?([A-Z_]+)=(.*?)\r?$", texto, flags=re.MULTILINE))


@pytest.fixture
def archivo(tmp_path):
    def crear(contenido: str | bytes = PLANTILLA, nombre: str = ".env"):
        ruta = tmp_path / nombre
        ruta.write_bytes(contenido.encode("utf-8") if isinstance(contenido, str) else contenido)
        return ruta

    return crear


def test_llena_los_vacios_con_valores_largos_que_el_servidor_acepta(archivo):
    ruta = archivo()
    assert main(["--archivo", str(ruta)]) == 0
    valores = _valores(ruta.read_text(encoding="utf-8"))
    for nombre in NOMBRES:
        assert re.fullmatch(r"[A-Za-z0-9_-]{32,}", valores[nombre]), nombre
    assert len({valores[nombre] for nombre in NOMBRES}) == len(NOMBRES)  # ninguna se repite
    assert leer_claves(valores) == {
        "usuario": valores["ARIADNA_CLAVE_USUARIO"], "ti": valores["ARIADNA_CLAVE_TI"],
        "supervisor": valores["ARIADNA_CLAVE_SUPERVISOR"],
    }
    assert configuracion_http({**valores, "MESA_EMPRESA_ID": "ALFA"})[0] == valores["MESA_TOKEN"]


def test_el_resto_del_archivo_queda_igual(archivo):
    ruta = archivo()
    main(["--archivo", str(ruta)])
    nuevo = ruta.read_text(encoding="utf-8")
    valores = _valores(nuevo)
    esperado = PLANTILLA
    for nombre in NOMBRES:
        esperado = esperado.replace(f"{nombre}=\n", f"{nombre}={valores[nombre]}\n", 1)
    assert nuevo == esperado


@pytest.mark.parametrize("rotar", [False, True])
def test_nunca_muestra_un_valor(archivo, capsys, rotar):
    ruta = archivo("MESA_TOKEN=valor-anterior-sintetico\nARIADNA_CLAVE_TI=\n")
    main(["--archivo", str(ruta), *(["--rotar"] if rotar else [])])
    salida = capsys.readouterr()
    texto = salida.out + salida.err
    for valor in (*_valores(ruta.read_text(encoding="utf-8")).values(), "valor-anterior-sintetico"):
        assert valor not in texto
    assert all(nombre in texto for nombre in NOMBRES)


def test_sin_rotar_no_toca_lo_que_ya_tiene_valor(archivo):
    ruta = archivo(
        "MESA_TOKEN=valor-anterior-sintetico\nARIADNA_CLAVE_USUARIO=otra-anterior-sintetica\n"
        "ARIADNA_CLAVE_TI='una-mas-anterior-sintetica'\nARIADNA_CLAVE_SUPERVISOR=ultima-anterior-sintetica\n"
    )
    antes = ruta.read_bytes()
    assert main(["--archivo", str(ruta)]) == 0
    assert ruta.read_bytes() == antes


def test_rotar_reemplaza_todos(archivo):
    ruta = archivo(
        "MESA_TOKEN=valor-anterior-sintetico\nARIADNA_CLAVE_USUARIO=otra-anterior-sintetica\n"
        "ARIADNA_CLAVE_TI=una-mas-anterior-sintetica\nARIADNA_CLAVE_SUPERVISOR=ultima-anterior-sintetica\n"
    )
    main(["--archivo", str(ruta), "--rotar"])
    texto = ruta.read_text(encoding="utf-8")
    assert "anterior" not in texto
    assert all(len(_valores(texto)[nombre]) >= 32 for nombre in NOMBRES)


@pytest.mark.parametrize(
    ("vacio", "comentario"),
    [
        ('""', ""), ("''", ""), ("   ", ""), ('"   "', ""), ("'  '", ""),
        ("  # pendiente", "  # pendiente"), ('"" # pendiente', " # pendiente"), ('"  "\t# con # dos', "\t# con # dos"),
    ],
)
def test_las_formas_de_estar_vacio_conservan_el_comentario(archivo, vacio, comentario):
    ruta = archivo(f"export MESA_TOKEN={vacio}\nARIADNA_CLAVE_USUARIO = {vacio}\n")
    main(["--archivo", str(ruta)])
    lineas = ruta.read_text(encoding="utf-8").splitlines()
    fin = re.escape(comentario)
    assert re.fullmatch(rf"export MESA_TOKEN=[A-Za-z0-9_-]{{32,}}{fin}", lineas[0])
    # Esa linea ademas tenia un espacio despues del `=`: si hay comentario, se queda como separacion.
    separacion = " ?" if comentario else ""
    assert re.fullmatch(rf"ARIADNA_CLAVE_USUARIO=[A-Za-z0-9_-]{{32,}}{separacion}{fin}", lineas[1])


@pytest.mark.parametrize(
    ("anterior", "comentario"),
    [
        ("valor-anterior-sintetico # rotar cada mes", " # rotar cada mes"),
        ('"anterior # no es comentario"', ""),
        ("'anterior # tampoco'  # este si", "  # este si"),
        ("anterior#pegado", ""),  # sin espacio antes, el # es parte del valor
    ],
)
def test_al_rotar_se_conserva_el_comentario_y_nada_del_valor_anterior(archivo, anterior, comentario):
    ruta = archivo(f"MESA_TOKEN={anterior}\r\n")
    main(["--archivo", str(ruta), "--rotar"])
    primera = ruta.read_bytes().decode("utf-8").split("\r\n")[0]
    assert re.fullmatch(rf"MESA_TOKEN=[A-Za-z0-9_-]{{32,}}{re.escape(comentario)}", primera)


def test_se_fuerza_a_disco_el_archivo_completo_antes_de_reemplazar(archivo, monkeypatch):
    ruta = archivo()
    pasos: list[tuple[str, int]] = []
    sincronizar, reemplazar = generar_secretos.os.fsync, generar_secretos.os.replace

    def anotar_fsync(descriptor):
        pasos.append(("fsync", generar_secretos.os.fstat(descriptor).st_size))
        sincronizar(descriptor)

    def anotar_replace(origen, destino):
        pasos.append(("replace", generar_secretos.os.stat(origen).st_size))
        reemplazar(origen, destino)

    monkeypatch.setattr(generar_secretos.os, "fsync", anotar_fsync)
    monkeypatch.setattr(generar_secretos.os, "replace", anotar_replace)
    main(["--archivo", str(ruta)])
    largo = len(ruta.read_bytes())
    assert pasos == [("fsync", largo), ("replace", largo)]


def test_si_no_estan_se_agregan_al_final(archivo):
    ruta = archivo("OTRA=1")  # sin salto de linea final
    main(["--archivo", str(ruta)])
    lineas = ruta.read_text(encoding="utf-8").split("\n")
    assert lineas[0] == "OTRA=1"
    assert [linea.split("=")[0] for linea in lineas[1:]] == [*NOMBRES, ""]


def test_respeta_los_saltos_de_windows_y_la_marca_de_orden(archivo):
    ruta = archivo(b"\xef\xbb\xbfMESA_TOKEN=\r\nOTRA=1\r\n")
    main(["--archivo", str(ruta)])
    crudo = ruta.read_bytes()
    assert crudo.startswith(b"\xef\xbb\xbfMESA_TOKEN=")
    assert crudo.count(b"\r\n") == 5 and crudo.count(b"\n") == 5  # ninguno suelto: 2 lineas y 3 agregadas


@pytest.mark.parametrize(
    ("contenido", "dice"),
    [
        (b"MESA_TOKEN=\nMESA_TOKEN=valor-anterior-sintetico\n", "MESA_TOKEN"),  # repetida: cual manda
        ("OTRA=contraseña\n".encode("latin-1"), "UTF-8"),
    ],
)
def test_ante_la_duda_no_escribe_nada(archivo, capsys, contenido, dice):
    ruta = archivo(contenido)
    assert main(["--archivo", str(ruta)]) == 2
    assert ruta.read_bytes() == contenido
    error = capsys.readouterr().err
    assert dice in error and "anterior" not in error


def test_no_escribe_secretos_en_un_archivo_de_ejemplo(archivo, capsys):
    ruta = archivo(nombre=".env.example")  # ese archivo SI se sube a git
    assert main(["--archivo", str(ruta)]) == 2
    assert ruta.read_text(encoding="utf-8") == PLANTILLA
    assert "example" in capsys.readouterr().err


def test_si_el_archivo_no_existe_no_lo_crea(tmp_path, capsys):
    ruta = tmp_path / ".env"
    assert main(["--archivo", str(ruta)]) == 2
    assert not ruta.exists()
    assert "no existe" in capsys.readouterr().err


def test_si_falla_la_escritura_el_archivo_queda_como_estaba_y_sin_temporales(archivo, monkeypatch, tmp_path):
    ruta = archivo()

    def falla(*_):
        raise PermissionError("simulado")

    monkeypatch.setattr(generar_secretos.os, "replace", falla)
    assert main(["--archivo", str(ruta)]) == 2
    assert ruta.read_text(encoding="utf-8") == PLANTILLA
    assert [p.name for p in tmp_path.iterdir()] == [".env"]


def test_por_omision_es_el_env_de_backend():
    """Solo se mira la ruta: no se ejecuta sobre el archivo real."""
    assert generar_secretos.ARCHIVO.name == ".env"
    assert generar_secretos.ARCHIVO.parent.name == "backend"
