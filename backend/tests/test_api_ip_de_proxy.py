"""La IP del cliente detras de un proxy (auditoria de seguridad, hallazgo de `X-Forwarded-For`).

Con `--proxy-headers --forwarded-allow-ips='*'` (el CMD de despliegue/app/Dockerfile) uvicorn toma la PRIMERA entrada
de `X-Forwarded-For`, y esa la escribe quien hace la peticion. El limite de intentos usaba esa IP, asi que bastaba
cambiar la cabecera para no bloquearse nunca. Cloud Run agrega la IP real al FINAL: `saltos_de_proxy` dice cuantos
proxies de confianza hay delante y cual entrada contar desde la derecha.

`ProxyHeadersMiddleware(..., trusted_hosts="*")` es el mismo codigo que corre uvicorn con esas banderas.
"""

import re
from pathlib import Path

import pytest
from uvicorn.middleware.proxy_headers import ProxyHeadersMiddleware

from ariadna.api import crear_app
from ariadna.api.acceso import ip_del_cliente, leer_saltos_de_proxy
from ariadna.composicion import ConfiguracionDeEntorno

from ayudas_acceso import CLAVES, Montaje, Segundos, credenciales
from ayudas_api import nuevo_id

DOCKERFILE = Path(__file__).resolve().parents[2] / "despliegue" / "app" / "Dockerfile"
MALA = "una-clave-equivocada"


@pytest.fixture
def montar(tmp_path):
    montajes = []

    def crear(*, saltos_de_proxy=0, detras_de_uvicorn=True):
        carpeta = tmp_path / str(len(montajes))
        carpeta.mkdir()
        montajes.append(Montaje(carpeta, saltos_de_proxy=saltos_de_proxy, reloj_de_intentos=Segundos()))
        if detras_de_uvicorn:
            montajes[-1].app = ProxyHeadersMiddleware(montajes[-1].app, trusted_hosts="*")
        return montajes[-1]

    yield crear
    for montaje in montajes:
        montaje.cerrar()


def _intentos_con_cabecera(cliente, cabeceras, veces=8):
    """Una cuenta distinta en cada intento: solo el limite por IP puede bloquear."""
    return [
        cliente.post(
            "/api/sesion", json={"correo": f"nadie{i}@alfa.example", "clave": MALA}, headers=cabeceras(i)
        ).status_code
        for i in range(veces)
    ]


# --- La funcion

@pytest.mark.parametrize(
    ("cabeceras", "par", "saltos", "esperada"),
    [
        ([], "10.0.0.7", 0, "10.0.0.7"),  # sin proxy de confianza: la cabecera no cuenta
        (["198.51.100.1"], "10.0.0.7", 0, "10.0.0.7"),
        ([], "10.0.0.7", 1, "10.0.0.7"),  # sin cabecera: el par de la conexion
        (["203.0.113.9"], "10.0.0.7", 1, "203.0.113.9"),
        (["198.51.100.1, 203.0.113.9"], "10.0.0.7", 1, "203.0.113.9"),  # lo que escribio el cliente va a la izquierda
        (["198.51.100.1,203.0.113.9"], "10.0.0.7", 1, "203.0.113.9"),
        (["1.1.1.1", "198.51.100.1, 203.0.113.9"], "10.0.0.7", 1, "203.0.113.9"),  # dos lineas de cabecera
        (["198.51.100.1, 203.0.113.9, 35.191.0.1"], "10.0.0.7", 2, "203.0.113.9"),
        (["203.0.113.9"], "10.0.0.7", 2, "203.0.113.9"),  # menos entradas que saltos: la mas cercana al cliente
        ([" , "], "10.0.0.7", 1, "10.0.0.7"),  # entradas vacias: no hay nada que usar
    ],
)
def test_ip_del_cliente_cuenta_las_entradas_desde_la_derecha(cabeceras, par, saltos, esperada):
    assert ip_del_cliente(cabeceras, par, saltos) == esperada


@pytest.mark.parametrize("valor", [None, "", "  "])
def test_sin_la_variable_no_se_confia_en_ningun_proxy(valor):
    entorno = {} if valor is None else {"ARIADNA_PROXY_SALTOS": valor}
    assert leer_saltos_de_proxy(entorno) == 0


@pytest.mark.parametrize(("valor", "esperado"), [("0", 0), ("1", 1), (" 2 ", 2), ("3", 3)])
def test_la_variable_dice_cuantos_proxies_de_confianza_hay(valor, esperado):
    assert leer_saltos_de_proxy({"ARIADNA_PROXY_SALTOS": valor}) == esperado


@pytest.mark.parametrize("valor", ["x", "-1", "4", "1.5", "uno"])
def test_un_valor_invalido_impide_arrancar_y_nombra_la_variable(valor):
    with pytest.raises(ConfiguracionDeEntorno, match="ARIADNA_PROXY_SALTOS"):
        leer_saltos_de_proxy({"ARIADNA_PROXY_SALTOS": valor})


def test_crear_app_lee_la_variable_antes_de_abrir_nada(tmp_path):
    entorno = {f"ARIADNA_CLAVE_{r.upper()}": c for r, c in CLAVES.items()}
    entorno |= {"ARIADNA_AGENTES": "simulados", "ARIADNA_PROXY_SALTOS": "9"}
    with pytest.raises(ConfiguracionDeEntorno, match="ARIADNA_PROXY_SALTOS"):
        crear_app(entorno, carpeta=tmp_path / "estado", escribir=lambda _: None)
    assert not (tmp_path / "estado").exists()


# --- La API detras del mismo codigo que usa uvicorn

def test_sin_proxy_de_confianza_una_ip_se_bloquea_al_quinto_fallo(montar):
    cliente = montar(detras_de_uvicorn=False).cliente()
    estados = _intentos_con_cabecera(cliente, lambda i: {})
    assert estados[:5] == [401] * 5 and set(estados[5:]) == {429}


def test_una_cabecera_falsa_distinta_en_cada_intento_no_evita_el_bloqueo(montar):
    cliente = montar(saltos_de_proxy=1).cliente()
    estados = _intentos_con_cabecera(cliente, lambda i: {"X-Forwarded-For": f"198.51.100.{i}, 203.0.113.9"})
    assert estados[:5] == [401] * 5 and set(estados[5:]) == {429}


def test_dos_clientes_distintos_detras_del_proxy_no_se_bloquean_entre_si(montar):
    cliente = montar(saltos_de_proxy=1).cliente()
    _intentos_con_cabecera(cliente, lambda i: {"X-Forwarded-For": "203.0.113.9"}, veces=6)
    otro = cliente.post(
        "/api/sesion", json=credenciales("usuario"), headers={"X-Forwarded-For": "198.51.100.77, 203.0.113.50"}
    )
    assert otro.status_code == 200


def test_un_proxy_que_no_agrega_la_ip_real_deja_la_cabecera_falsa_como_unica_entrada(montar):
    """Limite conocido, no una regla: si `saltos_de_proxy` no coincide con la red, la entrada que se cuenta es la
    que escribe el cliente. Por eso el valor se fija en la imagen de despliegue y no en la pantalla de nadie."""
    cliente = montar(saltos_de_proxy=1).cliente()
    estados = _intentos_con_cabecera(cliente, lambda i: {"X-Forwarded-For": f"198.51.100.{i}"})
    assert 429 not in estados


# --- Lo que no se debe romper

def test_el_proxy_sigue_dando_el_esquema_para_la_cookie_segura(montar):
    cliente = montar(saltos_de_proxy=1).cliente(base_url="http://testserver")
    respuesta = cliente.post(
        "/api/sesion", json=credenciales("usuario"), headers={"X-Forwarded-For": "203.0.113.9", "X-Forwarded-Proto": "https"}
    )
    assert respuesta.status_code == 200 and "secure" in respuesta.headers["set-cookie"].lower()


def test_el_dockerfile_de_la_app_declara_el_proxy_de_confianza():
    texto = DOCKERFILE.read_text(encoding="utf-8")
    assert re.search(r"^ENV\b[^\n]*ARIADNA_PROXY_SALTOS=1\b", texto.replace("\\\n", " "), re.M)
    assert "--proxy-headers" in texto  # el esquema https de la cookie sigue viniendo de uvicorn
