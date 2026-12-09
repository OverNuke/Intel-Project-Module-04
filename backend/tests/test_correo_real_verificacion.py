"""Spec 010: regresiones que salieron de la verificacion independiente. Transporte falso; datos sinteticos."""

import io
from functools import partial

import pytest
from ayudas import escanear_base
from ayudas_acceso import CLAVES, COSTO_DE_PRUEBA, entrar
from ayudas_api import mensaje, nuevo_id
from ayudas_correo import BUZON, CLAVE, REMITENTE, TransporteFalso
from fastapi.testclient import TestClient

from ariadna import composicion
from ariadna.agentes.simulados import AgenteDeDiagnostico
from ariadna.api import fabrica
from ariadna.consola import main
from ariadna.grafo.puertos import Agentes, ConjuntoAgentes, Correo, ErrorDeEnvio
from ariadna.infraestructura.festivos_simulados import FestivosSimulados
from ariadna.infraestructura.notificador_smtp import NotificadorSmtp

SECRETOS = (BUZON, REMITENTE, CLAVE)
REAL = {
    "ARIADNA_CORREO": "real",
    "ARIADNA_SMTP_USUARIO": REMITENTE,
    "ARIADNA_SMTP_CLAVE": CLAVE,
    "ARIADNA_CORREO_DEMO": BUZON,
}
GUION = "Hay fuego en la sala de servidores\n/nuevo\nUn cliente amenazó con demandarnos\n/correos\n/salir\n"


def _crear(entorno, carpeta):
    grupo = Agentes(**{n: AgenteDeDiagnostico(n) for n in ("enrutador", "validador", "clasificador", "redactor")})
    return composicion.crear_aplicacion(
        entorno, carpeta, agentes=ConjuntoAgentes(principal=grupo, respaldo=grupo),
        festivos=FestivosSimulados([]), abrir_smtp=TransporteFalso(),
    )


@pytest.mark.parametrize(("entorno", "real"), [(REAL, True), ({}, False)])
def test_la_lista_de_correos_no_niega_los_envios_reales(tmp_path, entorno, real):
    salida = io.StringIO()

    main(["--carpeta", str(tmp_path)], entorno=entorno, stdin=io.StringIO(GUION), stdout=salida, crear=_crear)

    texto = salida.getvalue()
    assert ("no se envió nada real" in texto) is not real  # en simulado, el texto de siempre
    assert ("los envíos reales no se listan" in texto) is real


def test_el_modo_real_declara_que_enviado_no_es_entregado(tmp_path):
    app = _crear(REAL, tmp_path)
    try:
        (linea,) = [x for x in app.informe if x.startswith("correo:")]
        assert "aceptado por el servidor, no entregado" in linea
    finally:
        app.cerrar()


def test_si_anotar_falla_el_envio_sigue_saliendo_como_error_de_envio():
    def roto(_):
        raise OSError("sin salida")

    notificador = NotificadorSmtp(
        None, contacto_ti="ti@alfa.example", usuario=REMITENTE, clave=CLAVE, buzon=BUZON,
        abrir=TransporteFalso(falla_al_enviar=TimeoutError()), anotar=roto,
    )

    with pytest.raises(ErrorDeEnvio, match="TimeoutError"):
        notificador.enviar(Correo("emergencia", "ALFA", "h1", "ti@alfa.example", "a", "b"))


@pytest.mark.parametrize("falla", [None, RuntimeError(" ".join(SECRETOS))], ids=["exito", "falla"])
def test_ca5_la_api_no_filtra_el_buzon_ni_la_clave(tmp_path, monkeypatch, capsys, falla):
    transporte = TransporteFalso(falla_al_enviar=falla)
    monkeypatch.setattr(fabrica, "crear_aplicacion", partial(composicion.crear_aplicacion, abrir_smtp=transporte))
    entorno = REAL | {"ARIADNA_AGENTES": "simulados"} | {
        f"ARIADNA_CLAVE_{rol.upper()}": CLAVES[rol] for rol in ("usuario", "ti", "supervisor")
    }
    app = fabrica.crear_app(entorno, carpeta=tmp_path, dist=tmp_path / "sin-dist", costo_de_clave=COSTO_DE_PRUEBA)

    with TestClient(app) as cliente:
        entrar(cliente, "ti")
        id_hilo = nuevo_id()
        respuesta = mensaje(cliente, id_hilo, "Hay fuego en la sala de servidores")
        cuerpos = respuesta.text + cliente.get(f"/api/hilos/{id_hilo}").text

    salida = capsys.readouterr()
    assert respuesta.status_code == 200 and transporte.aperturas
    for secreto in SECRETOS:
        assert secreto not in cuerpos + salida.out + salida.err
        for base in tmp_path.glob("*.db"):
            assert escanear_base(base, secreto) == []
