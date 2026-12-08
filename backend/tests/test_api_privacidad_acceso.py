"""Lo que no se filtra (spec 007 §8, A13): ni claves, ni hash, ni cookie, ni correos o nombres ajenos, ni el contacto."""

import logging

import pytest

from ayudas_acceso import CLAVES, CORREOS, COOKIE, NOMBRES, SOLICITUDES, Montaje, credenciales, entrar
from ayudas_api import mensaje, nuevo_id

CONTACTO = "contacto-secreto@alfa.example"


@pytest.fixture
def montar(tmp_path):
    montajes = []

    def crear(**opciones):
        carpeta = tmp_path / str(len(montajes))
        carpeta.mkdir()
        montajes.append(Montaje(carpeta, **opciones))
        return montajes[-1]

    yield crear
    for montaje in montajes:
        montaje.cerrar()


def test_una_corrida_completa_no_filtra_nada_en_respuestas_ni_registros(montar, caplog, capsys):
    anotadas: list[str] = []
    m = montar(contacto=CONTACTO, anotar=anotadas.append)
    ana, ti, sup = m.cliente(), m.cliente(), m.cliente()
    with caplog.at_level(logging.DEBUG):
        respuestas = {"ana": [entrar(ana, "usuario")], "ti": [entrar(ti, "ti")], "sup": [entrar(sup, "supervisor")]}
        entrar(m.cliente(), "usuario", clave="una-clave-equivocada")  # tambien el camino de fallo
        hilo = nuevo_id()
        respuestas["ana"] += [mensaje(ana, hilo, "No conecta la VPN, mi correo es ana.ruiz@alfa.example"),
                              ana.get(f"/api/hilos/{hilo}"), ana.get("/api/hilos")]
        lista = ti.get(SOLICITUDES)
        base = f"{SOLICITUDES}/{lista.json()[0]['id']}"
        respuestas["ti"] += [lista, ti.get(base), ti.post(f"{base}/aprobar"), ti.get(f"{base}/resultado")]
        respuestas["ana"] += [ana.get(f"/api/hilos/{hilo}"), ana.get("/api/hilos"), ana.get("/api/sesion")]
        respuestas["sup"] += [sup.get("/api/hilos"), sup.get(SOLICITUDES), sup.get("/api/sesion")]
        ana.delete("/api/sesion")
    salida = capsys.readouterr()
    registros = caplog.text + salida.out + salida.err + "".join(anotadas)

    todas = [r for rs in respuestas.values() for r in rs]
    cookies = {c for c in (ana.cookies.get(COOKIE), ti.cookies.get(COOKIE), sup.cookies.get(COOKIE)) if c}
    secretos = [*CLAVES.values(), "una-clave-equivocada", "scrypt$", *cookies]
    for secreto in secretos:
        assert all(secreto not in r.text for r in todas), secreto  # ni en el cuerpo de ninguna respuesta
        assert secreto not in registros, secreto  # ni en los registros

    def de_sesion(r):
        return r.request.url.path.startswith("/api/sesion")

    # la cookie solo viaja en el Set-Cookie de entrar y de cerrar
    assert all("set-cookie" not in r.headers for r in todas if not de_sesion(r))
    # el contacto del solicitante nunca sale
    assert all(CONTACTO not in r.text for r in todas) and CONTACTO not in registros
    # nombre y correo de las cuentas: solo por /api/sesion (y nunca en los registros)
    identidad = (*CORREOS.values(), *NOMBRES.values())
    for dato in identidad:
        assert all(dato not in r.text for r in todas if not de_sesion(r)), dato
        assert dato not in registros, dato
    assert any(r.request.url.path == "/api/sesion" and r.request.method == "GET" for r in todas)  # no es una prueba vacia


def test_una_falla_al_entrar_no_cita_el_correo_ni_la_clave_ni_en_el_cuerpo_ni_en_el_registro(montar, caplog, capsys, monkeypatch):
    anotadas: list[str] = []
    m = montar(anotar=anotadas.append)
    cliente = m.cliente()

    def falla(correo, clave):
        raise RuntimeError(f"fallo con {correo} {clave}")

    monkeypatch.setattr(m.acceso, "iniciar_sesion", falla)
    with caplog.at_level(logging.DEBUG):
        respuesta = cliente.post("/api/sesion", json=credenciales("ti"))
    assert (respuesta.status_code, respuesta.json()) == (500, {"error": "interno"})
    salida = capsys.readouterr()
    todo = respuesta.text + caplog.text + salida.out + salida.err + "".join(anotadas)
    assert CORREOS["ti"] not in todo and CLAVES["ti"] not in todo
    assert anotadas == ["ariadna.api: error interno (RuntimeError)"]


def test_un_cuerpo_invalido_al_entrar_no_repite_la_clave(montar):
    respuesta = montar().cliente().post("/api/sesion", json={"correo": CORREOS["ti"], "clave": CLAVES["ti"], "otro": 1})
    assert respuesta.status_code == 422 and CLAVES["ti"] not in respuesta.text and CORREOS["ti"] not in respuesta.text
