"""Formulario manual de respaldo (SDD 015): contrato de la API."""

import json
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from ariadna.agentes.contratos import ServicioNoDisponible

from ayudas_acceso import SOLICITUDES, Montaje
from ayudas_api import mensaje, nuevo_id

VALORES = {
    "que_ocurre": "No conecta la VPN",
    "donde": "casa",
    "desde_cuando": "hoy",
    "sistema_operativo": "Windows 11",
    "tipo_conexion": "VPN",
    "mensaje_error": "tiempo de espera agotado",
}
MEDIA = {"impacto": "Medio", "urgencia": "Media"}


@pytest.fixture
def montaje(tmp_path):
    caido = [ServicioNoDisponible(401)] * 5
    montaje = Montaje(tmp_path, guiones={"enrutador": caido})
    yield montaje
    montaje.cerrar()


def hilo_fallido(cliente) -> str:
    id_hilo = nuevo_id()
    assert mensaje(cliente, id_hilo).status_code == 200
    return id_hilo


def cuerpo(origen: str, **cambios):
    return {
        "id_mensaje": nuevo_id(), "hilo_origen": origen, "categoria": "Red y VPN", "subcategoria": "VPN",
        "valores": VALORES,
    } | cambios


def formulario(cliente, datos, id_hilo=None):
    # JSON ya escapado: asi un sustituto suelto llega al servidor en vez de fallar en el cliente.
    return cliente.post(
        f"/api/hilos/{id_hilo or nuevo_id()}/formulario", content=json.dumps(datos),
        headers={"Content-Type": "application/json"},
    )


def test_el_catalogo_pide_sesion_y_trae_los_campos_de_cada_categoria(montaje):
    assert montaje.cliente().get("/api/catalogo").status_code == 401

    catalogo = montaje.cliente("usuario").get("/api/catalogo").json()

    vpn = next(c for c in catalogo["categorias"] if c["subcategoria"] == "VPN")
    assert vpn["campos"] == [
        {"nombre": "sistema_operativo", "etiqueta": "sistema operativo"},
        {"nombre": "tipo_conexion", "etiqueta": "tipo de conexión"},
        {"nombre": "mensaje_error", "etiqueta": "mensaje de error"},
    ]
    assert vpn["requeridos"] == ["que_ocurre", "desde_cuando"]
    assert [g["nombre"] for g in catalogo["generales"]] == [
        "que_ocurre", "donde", "desde_cuando", "afectados", "ya_intentado"
    ]
    assert catalogo["generales"][0]["largo"] == 400 and catalogo["largoDeCampo"] == 100


def test_con_el_modelo_caido_el_usuario_levanta_su_solicitud(montaje):
    usuario, ti = montaje.cliente("usuario"), montaje.cliente("ti")
    origen = hilo_fallido(usuario)
    assert usuario.get(f"/api/hilos/{origen}").json()["datos"]["formularioDisponible"] is True
    nuevo = nuevo_id()

    respuesta = formulario(usuario, cuerpo(origen), nuevo)

    assert respuesta.status_code == 200 and respuesta.json()["estado"] == "en_revision"
    assert nuevo in [h["id"] for h in usuario.get("/api/hilos").json()]
    (ficha,) = ti.get(SOLICITUDES).json()
    assert ficha["prioridad"] is None


@pytest.mark.parametrize(
    ("cambios", "codigo"),
    [
        ({"prioridad": "Crítica"}, "entrada_invalida"),
        ({"impacto": "Alto"}, "entrada_invalida"),
        ({"valores": VALORES | {"urgencia": "Alta"}}, "campo_no_permitido"),
        ({"valores": VALORES | {"sistema_operativo": ""}}, "faltan_datos"),
        ({"valores": VALORES | {"que_ocurre": "\ud800 no prende"}}, "entrada_invalida"),
    ],
)
def test_un_envio_invalido_es_422_y_no_deja_un_hilo_vacio(montaje, cambios, codigo):
    usuario = montaje.cliente("usuario")
    origen = hilo_fallido(usuario)

    respuesta = formulario(usuario, cuerpo(origen, **cambios))

    assert (respuesta.status_code, respuesta.json()["error"]) == (422, codigo)
    assert [h["id"] for h in usuario.get("/api/hilos").json()] == [origen]


def test_solo_se_acepta_tras_una_falla_propia(montaje):
    usuario, ti = montaje.cliente("usuario"), montaje.cliente("ti")
    origen = hilo_fallido(usuario)

    ajeno = formulario(ti, cuerpo(origen))
    inventado = formulario(usuario, cuerpo(nuevo_id()))

    assert (ajeno.status_code, inventado.status_code) == (404, 404)


def test_un_hilo_sin_falla_no_sirve_de_origen(tmp_path):
    montaje = Montaje(tmp_path, guiones={"enrutador": [{"ruta": "fuera_de_alcance", "area": None}]})
    usuario = montaje.cliente("usuario")
    origen = hilo_fallido(usuario)

    respuesta = formulario(usuario, cuerpo(origen))

    assert (respuesta.status_code, respuesta.json()["error"]) == (409, "formulario_no_disponible")
    montaje.cerrar()


def test_reenviar_es_idempotente_y_reusar_el_hilo_no(montaje):
    usuario, ti = montaje.cliente("usuario"), montaje.cliente("ti")
    origen = hilo_fallido(usuario)
    datos, id_hilo = cuerpo(origen), nuevo_id()
    formulario(usuario, datos, id_hilo)

    repetida = formulario(usuario, datos, id_hilo)
    otra = formulario(usuario, cuerpo(origen), id_hilo)
    sobre_el_origen = formulario(usuario, cuerpo(origen), origen)

    assert repetida.status_code == 200 and len(ti.get(SOLICITUDES).json()) == 1
    assert (otra.status_code, otra.json()["error"]) == (409, "hilo_en_uso")
    assert sobre_el_origen.status_code == 409


def test_ti_aprueba_un_borrador_manual_con_impacto_y_urgencia(montaje):
    usuario, ti = montaje.cliente("usuario"), montaje.cliente("ti")
    formulario(usuario, cuerpo(hilo_fallido(usuario)))
    (ficha,) = ti.get(SOLICITUDES).json()
    ruta = f"{SOLICITUDES}/{ficha['id']}"

    borrador = ti.get(ruta).json()
    assert borrador["manual"] is True and borrador["prioridad"] is None and len(borrador["opciones"]) == 9

    sin_cuerpo = ti.post(f"{ruta}/aprobar")
    assert (sin_cuerpo.status_code, sin_cuerpo.json()["error"]) == (422, "requiere_impacto_y_urgencia")
    assert ti.post(f"{ruta}/aprobar", json=MEDIA | {"prioridad": "Baja"}).status_code == 422
    assert ti.post(f"{ruta}/aprobar", json=MEDIA).json() == {"tipo": "aprobada", "folio": "ALFA-TI-2026-000001"}


def test_una_aprobacion_del_chat_sigue_sin_cuerpo_y_no_lo_admite(tmp_path):
    from ayudas import guion_vpn

    montaje = Montaje(tmp_path, guiones=guion_vpn())
    ti = montaje.cliente("ti")
    hilo_fallido(ti)
    (ficha,) = ti.get(SOLICITUDES).json()
    ruta = f"{SOLICITUDES}/{ficha['id']}/aprobar"

    con_cuerpo = ti.post(ruta, json=MEDIA)

    assert (con_cuerpo.status_code, con_cuerpo.json()["error"]) == (422, "ajuste_no_permitido")
    assert ti.post(ruta).json()["tipo"] == "aprobada"
    montaje.cerrar()


def test_el_resultado_de_una_transferida_se_puede_volver_a_leer(montaje):
    usuario, ti = montaje.cliente("usuario"), montaje.cliente("ti")
    formulario(usuario, cuerpo(hilo_fallido(usuario)))
    (ficha,) = ti.get(SOLICITUDES).json()
    ruta = f"{SOLICITUDES}/{ficha['id']}"
    ti.post(f"{ruta}/aprobar", json={"impacto": "Alto", "urgencia": "Alta"})

    respuesta = ti.get(f"{ruta}/resultado")

    assert (respuesta.status_code, respuesta.json()) == (200, {"tipo": "transferida"})


def test_el_mismo_envio_se_puede_reintentar_si_no_se_guardo_la_respuesta(montaje, monkeypatch):
    usuario, ti = montaje.cliente("usuario"), montaje.cliente("ti")
    datos, id_hilo = cuerpo(hilo_fallido(usuario)), nuevo_id()
    registro = montaje.banco.ctx.registro
    with monkeypatch.context() as parche:
        parche.setattr(registro, "guardar_mensaje", lambda *a, **k: (_ for _ in ()).throw(OSError("disco lleno")))
        assert formulario(usuario, datos, id_hilo).status_code == 500

    respuesta = formulario(usuario, datos, id_hilo)

    assert respuesta.status_code == 200 and respuesta.json()["estado"] == "en_revision"
    assert len(ti.get(SOLICITUDES).json()) == 1


# --- Un solo envio por conversacion fallida


def test_una_conversacion_fallida_admite_un_solo_envio(montaje):
    usuario, ti = montaje.cliente("usuario"), montaje.cliente("ti")
    origen = hilo_fallido(usuario)
    assert formulario(usuario, cuerpo(origen)).status_code == 200

    segundo = formulario(usuario, cuerpo(origen))

    assert (segundo.status_code, segundo.json()["error"]) == (409, "formulario_no_disponible")
    assert "formularioDisponible" not in usuario.get(f"/api/hilos/{origen}").json()["datos"]
    assert len(ti.get(SOLICITUDES).json()) == 1 and len(usuario.get("/api/hilos").json()) == 2


def test_un_formulario_rechazado_no_gasta_el_envio(montaje):
    usuario = montaje.cliente("usuario")
    origen = hilo_fallido(usuario)
    assert formulario(usuario, cuerpo(origen, valores=VALORES | {"sistema_operativo": ""})).status_code == 422

    assert usuario.get(f"/api/hilos/{origen}").json()["datos"]["formularioDisponible"] is True
    assert formulario(usuario, cuerpo(origen)).status_code == 200


def test_dos_envios_a_la_vez_desde_la_misma_conversacion_dejan_una_solicitud(montaje, monkeypatch):
    usuario, ti = montaje.cliente("usuario"), montaje.cliente("ti")
    origen = hilo_fallido(usuario)
    registro, guardar = montaje.banco.ctx.registro, montaje.banco.ctx.registro.guardar_mensaje

    def lento(*args, **kwargs):
        time.sleep(0.5)  # abre la ventana entre "esta disponible" y "quedo enviado"
        return guardar(*args, **kwargs)

    monkeypatch.setattr(registro, "guardar_mensaje", lento)
    otra_ventana = montaje.cliente("usuario")

    with ThreadPoolExecutor(max_workers=2) as grupo:
        estados = list(grupo.map(lambda c: formulario(c, cuerpo(origen)).status_code, (usuario, otra_ventana)))

    assert sorted(estados) == [200, 409]
    assert len(ti.get(SOLICITUDES).json()) == 1
