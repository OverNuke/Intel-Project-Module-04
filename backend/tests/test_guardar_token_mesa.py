"""`scripts/guardar_token_mesa.py`: guarda MESA_TOKEN de `backend/.env` como version del secreto de Cloud Run (ODD despliegue-mesa).

Existe porque PowerShell 5.1 antepone una marca BOM (U+FEFF) al texto que canaliza a un programa externo: el servidor
`mesa` no la recorta (`str.strip()` no la considera espacio) y rechazaba con 401 el token correcto. Aqui no se llama a
`gcloud`: un ejecutor falso registra lo que el script le manda.
"""

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

RUTA_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "guardar_token_mesa.py"
TOKEN = "t0ken-sintetico-" + "x" * 27  # 43 caracteres, como los que genera `generar_secretos`


def _cargar_script():
    especificacion = importlib.util.spec_from_file_location("guardar_token_mesa", RUTA_SCRIPT)
    modulo = importlib.util.module_from_spec(especificacion)
    especificacion.loader.exec_module(modulo)
    return modulo


@pytest.fixture
def script(monkeypatch):
    modulo = _cargar_script()
    monkeypatch.setattr(modulo, "localizar_gcloud", lambda: "gcloud")
    return modulo


class EjecutorFalso:
    """Imita `subprocess.run` para las dos llamadas: agregar la version y leer la ultima."""

    def __init__(self, devuelve: bytes | None = None, codigo_de_agregar: int = 0):
        self.llamadas: list[dict] = []
        self._devuelve = devuelve
        self._codigo_de_agregar = codigo_de_agregar

    def __call__(self, orden, **opciones):
        self.llamadas.append({"orden": list(orden), **opciones})
        if "add" in orden:
            return SimpleNamespace(returncode=self._codigo_de_agregar, stdout=b"", stderr=b"fallo de gcloud")
        leido = (TOKEN + "\r\n").encode() if self._devuelve is None else self._devuelve
        return SimpleNamespace(returncode=0, stdout=leido, stderr=b"")


def _env(tmp_path, texto: str) -> Path:
    ruta = tmp_path / ".env"
    ruta.write_bytes(texto.encode("utf-8"))
    return ruta


# --- leer_token


def test_lee_el_token_sin_comillas_ni_espacios(script):
    assert script.leer_token(f"OTRA=1\r\nMESA_TOKEN = \"{TOKEN}\" \r\n") == TOKEN


def test_dos_lineas_con_el_mismo_valor_valen(script):
    assert script.leer_token(f"MESA_TOKEN={TOKEN}\nMESA_TOKEN={TOKEN}\n") == TOKEN


def test_dos_valores_distintos_se_rechazan_sin_mostrar_ninguno(script):
    with pytest.raises(ValueError) as error:
        script.leer_token("MESA_TOKEN=uno-uno-uno\nMESA_TOKEN=dos-dos-dos\n")
    assert "uno-uno-uno" not in str(error.value) and "dos-dos-dos" not in str(error.value)


@pytest.mark.parametrize("texto", ["", "OTRA=1\n", "MESA_TOKEN=\n", "MESA_TOKEN=   \n", "# MESA_TOKEN=abc\n"])
def test_sin_token_se_rechaza(script, texto):
    with pytest.raises(ValueError):
        script.leer_token(texto)


# --- guardar_token: lo que viaja a gcloud


def test_manda_el_token_exacto_sin_marca_bom_ni_salto_de_linea(script):
    ejecutor = EjecutorFalso()
    assert script.guardar_token(TOKEN, "proyecto-x", "mesa-token", ejecutor) is True
    agregar = next(c for c in ejecutor.llamadas if "add" in c["orden"])
    assert agregar["input"] == TOKEN.encode("utf-8")
    assert not agregar["input"].startswith(b"\xef\xbb\xbf")
    assert "--data-file=-" in agregar["orden"] and "--project=proyecto-x" in agregar["orden"]


def test_el_token_nunca_va_en_la_linea_de_comandos(script):
    ejecutor = EjecutorFalso()
    script.guardar_token(TOKEN, "proyecto-x", "mesa-token", ejecutor)
    assert all(TOKEN not in " ".join(c["orden"]) for c in ejecutor.llamadas)


def test_si_lo_guardado_trae_una_marca_bom_no_coincide(script):
    ejecutor = EjecutorFalso(devuelve=b"\xef\xbb\xbf" + TOKEN.encode())
    assert script.guardar_token(TOKEN, "proyecto-x", "mesa-token", ejecutor) is False


def test_el_salto_de_linea_final_de_lo_leido_no_cuenta(script):
    assert script.guardar_token(TOKEN, "p", "s", EjecutorFalso(devuelve=TOKEN.encode() + b"\n")) is True


def test_si_gcloud_falla_al_agregar_se_avisa_sin_revelar_el_token(script):
    with pytest.raises(RuntimeError) as error:
        script.guardar_token(TOKEN, "p", "s", EjecutorFalso(codigo_de_agregar=1))
    assert TOKEN not in str(error.value)


# --- main


def test_main_informa_el_largo_y_la_coincidencia_sin_imprimir_el_token(script, tmp_path, capsys):
    ruta = _env(tmp_path, f"﻿MESA_TOKEN={TOKEN}\r\n")  # un .env guardado con BOM tambien se lee bien
    codigo = script.main(["--env", str(ruta), "--proyecto", "proyecto-x"], ejecutar=EjecutorFalso())
    salida = capsys.readouterr()
    assert codigo == 0
    assert "43 caracteres" in salida.out and "coincide: si" in salida.out
    assert TOKEN not in salida.out and TOKEN not in salida.err


def test_main_sale_con_1_si_lo_guardado_no_coincide(script, tmp_path, capsys):
    ruta = _env(tmp_path, f"MESA_TOKEN={TOKEN}\n")
    ejecutor = EjecutorFalso(devuelve=b"\xef\xbb\xbf" + TOKEN.encode())
    assert script.main(["--env", str(ruta), "--proyecto", "p"], ejecutar=ejecutor) == 1
    assert "coincide: NO" in capsys.readouterr().out


def test_main_sale_con_2_si_el_env_no_tiene_token_y_no_llama_a_gcloud(script, tmp_path):
    ejecutor = EjecutorFalso()
    assert script.main(["--env", str(_env(tmp_path, "OTRA=1\n")), "--proyecto", "p"], ejecutar=ejecutor) == 2
    assert ejecutor.llamadas == []
