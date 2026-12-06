"""Consola (ODD consola-y-composicion): una linea = un mensaje; comandos /estado /aprobar /rechazar /expirar ...

Agentes simulados con guion (`tests/ayudas.py`): sin red, sin Gemini. Llaves y tokens sinteticos.
"""

import io
from datetime import timedelta
from types import SimpleNamespace

import pytest
from ayudas import AGENTES, armar_contexto, guion_vpn

from ariadna.agentes.contratos import ServicioNoDisponible
from ariadna.composicion import ConfiguracionDeEntorno
from ariadna.consola import SECRETOS, Salida, main, sesion

TOKEN = "token-sintetico-mesa-0042"
LLAVE = "llave-sintetica-gemini-0042"
CONTACTO = "solicitante@alfa.example"
VPN = "No puedo conectarme a la VPN desde casa"
ENTORNO_CON_SECRETOS = {"GOOGLE_API_KEY": LLAVE, "MESA_TOKEN": TOKEN, "LANGSMITH_API_KEY": "ls-sintetica-0042"}


@pytest.fixture
def abrir(tmp_path):
    abiertos = []

    def _abrir(**kwargs):
        banco = armar_contexto(tmp_path, **kwargs)
        abiertos.append(banco)
        return banco

    yield _abrir
    for banco in abiertos:
        banco.cerrar()


def correr(banco, lineas, *, modo_guion=False, entorno=None, hilo="hilo-1"):
    destino = io.StringIO()
    salida = Salida(destino, entorno or {})
    codigo = sesion(banco.ctx, lineas, salida.escribir, id_hilo=hilo, contacto=CONTACTO, modo_guion=modo_guion)
    return codigo, destino.getvalue()


def dos_veces(guion):
    return {nombre: elementos * 2 for nombre, elementos in guion.items()}


# --- Texto normal y aprobacion


def test_un_texto_normal_llega_al_grafo_y_muestra_la_respuesta_sin_registrar(abrir):
    banco = abrir(guiones=guion_vpn())
    _, salida = correr(banco, [VPN])
    assert "en_aprobacion" in salida
    assert [banco.llamadas(n) for n in AGENTES] == [(1, 0)] * 4
    assert banco.tickets() == []


def test_aprobar_registra_el_ticket_y_muestra_el_folio_y_el_rol_del_aprobador(abrir):
    banco = abrir(guiones=guion_vpn())
    _, salida = correr(banco, [VPN, "/aprobar"])
    (folio, aprobador, _), = banco.tickets()
    assert folio in salida and "registrado" in salida
    assert aprobador == "agente_mesa_ti" and aprobador in salida  # el rol lo pone el codigo, no la consola


def test_rechazar_no_registra_nada(abrir):
    banco = abrir(guiones=guion_vpn())
    _, salida = correr(banco, [VPN, "/rechazar"])
    assert banco.tickets() == [] and "rechazado" in salida
    assert banco.consulta("SELECT COUNT(*) FROM folios WHERE ultimo_consecutivo > 0") == [(0,)]


def test_aprobar_dos_veces_no_duplica_y_dice_por_que_no_se_aplico(abrir):
    banco = abrir(guiones=guion_vpn())
    _, salida = correr(banco, [VPN, "/aprobar", "/aprobar"])
    assert len(banco.tickets()) == 1 and "ya_decidida" in salida


def test_aprobar_sin_nada_pendiente_lo_dice(abrir):
    banco = abrir()
    _, salida = correr(banco, ["/aprobar"])
    assert "no_espera_aprobacion" in salida and banco.tickets() == []


# --- Entradas raras


def test_una_linea_vacia_no_llega_al_grafo_y_la_consola_lo_avisa(abrir):
    banco = abrir()
    _, salida = correr(banco, ["", "   "])
    assert banco.total_llamadas() == 0 and salida.count("vacía") == 2


def test_en_modo_guion_las_lineas_vacias_y_los_comentarios_se_saltan_sin_ruido(abrir):
    banco = abrir(guiones=guion_vpn())
    _, salida = correr(banco, ["# solicitud de VPN", "", VPN], modo_guion=True)
    assert "vacía" not in salida and "# solicitud" not in salida
    assert [banco.llamadas(n) for n in AGENTES] == [(1, 0)] * 4


def test_un_comando_desconocido_no_llega_al_grafo_y_lista_los_validos(abrir):
    banco = abrir()
    _, salida = correr(banco, ["/volar ahora mismo"])
    assert banco.total_llamadas() == 0 and "desconocido" in salida
    for comando in ("/estado", "/aprobar", "/rechazar", "/expirar", "/correos", "/nuevo", "/salir"):
        assert comando in salida
    assert "ahora mismo" not in salida  # no se repite lo que escribio el usuario


def test_salir_corta_la_lectura(abrir):
    banco = abrir(guiones=guion_vpn())
    codigo, _ = correr(banco, ["/salir", VPN])
    assert codigo == 0 and banco.total_llamadas() == 0


# --- /estado, /correos, /expirar, /nuevo


def test_estado_de_un_hilo_inexistente_y_de_uno_en_espera(abrir):
    banco = abrir(guiones=guion_vpn())
    _, antes = correr(banco, ["/estado"])
    assert "no existe" in antes
    _, despues = correr(banco, [VPN, "/estado"])
    assert "esperando_aprobacion" in despues and "VPN" in despues


def test_estado_no_muestra_el_contacto_del_solicitante(abrir):
    banco = abrir(guiones=guion_vpn())
    _, salida = correr(banco, [VPN, "/estado"])
    assert banco.ctx.registro.leer_contacto("ALFA", "hilo-1") == CONTACTO  # si se guardo, en su tabla
    assert CONTACTO not in salida and "alfa.example" not in salida


def test_correos_muestra_los_simulados_guardados(abrir):
    banco = abrir(guiones=guion_vpn())
    _, vacio = correr(banco, ["/correos"])
    assert "No hay correos" in vacio
    _, salida = correr(banco, [VPN, "/correos"])
    assert "aprobacion" in salida and "simulado" in salida.lower()


def test_expirar_sin_vencidos_dice_cero_y_con_reloj_adelantado_cierra_la_aprobacion(abrir):
    banco = abrir(guiones=guion_vpn())
    _, cero = correr(banco, [VPN, "/expirar"])
    assert "0 avisos" in cero and banco.tickets() == []
    banco.reloj.avanzar(timedelta(hours=25))
    _, salida = correr(banco, ["/expirar"])
    assert "1 aviso" in salida and "expirado" in salida and banco.tickets() == []


def test_sin_nuevo_un_hilo_terminado_responde_cerrado_y_con_nuevo_arranca_otro(abrir):
    banco = abrir(guiones=dos_veces(guion_vpn()))
    _, sin = correr(banco, [VPN, "/aprobar", VPN])
    assert "cerrado" in sin and len(banco.tickets()) == 1
    _, con = correr(banco, ["/nuevo", VPN, "/aprobar"], hilo="hilo-2")
    assert "cerrado" not in con and len(banco.tickets()) == 2


# --- Fallas: la consola no repite el texto de una excepcion


def test_un_error_inesperado_muestra_solo_la_clase_y_la_sesion_sigue(abrir):
    banco = abrir(guiones={"enrutador": [RuntimeError("texto-secreto-de-la-excepcion")]})
    codigo, salida = correr(banco, [VPN, "/estado"])
    assert "RuntimeError" in salida and "texto-secreto-de-la-excepcion" not in salida
    assert codigo == 1  # hubo un error, aunque la sesion llego al final


def test_un_servicio_no_disponible_muestra_la_respuesta_estandar(abrir):
    banco = abrir(guiones={"enrutador": [ServicioNoDisponible(401)]})
    _, salida = correr(banco, [VPN])
    assert "servicio_no_disponible" in salida and "401" in salida


# --- Llaves y tokens nunca salen


def test_la_salida_oculta_cualquier_secreto_del_entorno_aunque_el_usuario_lo_escriba(abrir):
    banco = abrir()
    _, salida = correr(banco, [f"mi llave es {LLAVE} y el token {TOKEN}", "/estado"], modo_guion=True,
                       entorno=ENTORNO_CON_SECRETOS)
    assert LLAVE not in salida and TOKEN not in salida and "ls-sintetica-0042" not in salida
    assert "[oculto]" in salida  # el eco del guion estaba ahi y se tapo


def test_salida_oculta_los_secretos_en_cada_escritura():
    destino = io.StringIO()
    Salida(destino, ENTORNO_CON_SECRETOS).escribir(f"a {LLAVE} b {TOKEN} c")
    assert destino.getvalue() == "a [oculto] b [oculto] c\n"
    assert set(SECRETOS) == {"GOOGLE_API_KEY", "MESA_TOKEN", "LANGSMITH_API_KEY"}


def test_valores_muy_cortos_no_se_usan_para_ocultar():
    destino = io.StringIO()
    Salida(destino, {"GOOGLE_API_KEY": "a"}).escribir("la casa")  # ocultar "a" destrozaria todo el texto
    assert destino.getvalue() == "la casa\n"


# --- main: argumentos, banner, guion y errores de configuracion


def fabrica(banco, informe=("mesa: simulada para la prueba",)):
    cerrado = []
    app = SimpleNamespace(ctx=banco.ctx, informe=tuple(informe), cerrar=lambda: cerrado.append(True))
    return (lambda entorno, carpeta: app), cerrado


def test_main_lee_un_guion_de_archivo_y_muestra_el_informe_pero_oculta_el_secreto(abrir, tmp_path):
    banco = abrir(guiones=guion_vpn())
    crear, cerrado = fabrica(banco, informe=("mesa: ok", f"descuido: {TOKEN}"))
    guion = tmp_path / "guion.txt"
    guion.write_text(f"# VPN sintetica\n{VPN}\n/aprobar\n/salir\n", encoding="utf-8")
    destino = io.StringIO()
    codigo = main(
        ["--guion", str(guion), "--hilo", "mi-hilo", "--carpeta", str(tmp_path / "c")],
        entorno=ENTORNO_CON_SECRETOS, stdout=destino, crear=crear,
    )
    salida = destino.getvalue()
    assert codigo == 0 and cerrado == [True]
    assert "mesa: ok" in salida and "mi-hilo" in salida and "simulado" in salida.lower()
    assert TOKEN not in salida and LLAVE not in salida
    assert len(banco.tickets()) == 1 and f"> {VPN}" in salida  # el guion se ve en la sesion (reproducible)


def test_main_acepta_el_guion_por_stdin_si_no_es_una_terminal(abrir):
    banco = abrir(guiones=guion_vpn())
    crear, _ = fabrica(banco)
    destino = io.StringIO()
    codigo = main([], entorno={}, stdin=io.StringIO(f"{VPN}\n/rechazar\n"), stdout=destino, crear=crear)
    assert codigo == 0 and banco.tickets() == [] and "rechazado" in destino.getvalue()


def test_main_con_configuracion_invalida_sale_con_codigo_2_sin_traza(tmp_path):
    def crear(entorno, carpeta):
        raise ConfiguracionDeEntorno("falta GOOGLE_API_KEY")

    destino = io.StringIO()
    codigo = main([], entorno={}, stdin=io.StringIO(""), stdout=destino, crear=crear)
    assert codigo == 2 and "falta GOOGLE_API_KEY" in destino.getvalue() and "Traceback" not in destino.getvalue()
