"""Consola de Ariadna (ODD consola-y-composicion): corre el agente de punta a punta desde una terminal.

    cd backend && uv run python -m ariadna.consola                      # interactiva
    cd backend && uv run python -m ariadna.consola --guion sesion.txt   # reproducible (Figura 9)
    cd backend && uv run --env-file .env python -m ariadna.consola      # con tu .env local

Cada linea es un mensaje del usuario. Comandos: /estado /aprobar /rechazar /expirar /correos /nuevo /salir.
Un guion (archivo o stdin que no es una terminal) ignora lineas vacias y las que empiezan con `#`, y repite cada
linea como `> texto` para que la sesion se lea sola.

SEGURIDAD (Figura 12): TODO lo que sale pasa por `Salida.escribir`, que oculta los valores de las llaves y tokens
del entorno. Ningun otro lugar de este modulo escribe a la salida. De una excepcion inesperada solo se muestra su
clase, porque su texto puede citar la solicitud o una URL con credenciales. `/estado` no muestra el contacto.
"""

import argparse
import json
import os
import sys
import uuid
from collections.abc import Callable, Iterable, Iterator, Mapping
from functools import partial
from pathlib import Path
from typing import Any, TextIO

from ariadna.aplicacion.contexto import Contexto
from ariadna.aplicacion.decidir_aprobacion import decidir_aprobacion
from ariadna.aplicacion.enviar_mensaje import HiloInterrumpido, enviar_mensaje
from ariadna.aplicacion.expirar_pendientes import expirar_pendientes
from ariadna.aplicacion.ver_estado import ver_estado
from ariadna.composicion import EMPRESA, ConfiguracionDeEntorno, crear_aplicacion, leer_correo

SECRETOS = ("GOOGLE_API_KEY", "MESA_TOKEN", "LANGSMITH_API_KEY")
# Spec 010: no son llaves del modelo, pero tampoco salen a la pantalla.
DATOS_DE_CORREO = ("ARIADNA_SMTP_USUARIO", "ARIADNA_SMTP_CLAVE", "ARIADNA_CORREO_DEMO")
LARGO_MINIMO_DE_SECRETO = 6  # ocultar un valor de 1 o 2 letras destrozaria cualquier texto
CONTACTO_SINTETICO = "solicitante@alfa.example"  # BR-12: dato sintetico; nunca un correo real
COMANDOS = ("/estado", "/aprobar", "/rechazar", "/expirar", "/correos", "/nuevo", "/salir")

Escribir = Callable[[str], None]


class Salida:
    """El unico camino hacia la pantalla. Oculta los secretos del entorno en cada escritura."""

    def __init__(self, destino: TextIO, entorno: Mapping[str, str]) -> None:
        valores = {(entorno.get(nombre) or "").strip() for nombre in SECRETOS + DATOS_DE_CORREO}
        valores.add("".join((entorno.get("ARIADNA_SMTP_CLAVE") or "").split()))  # como la usa el envio
        # Los mas largos primero: si un secreto contiene a otro, se oculta completo.
        self._secretos = sorted((v for v in valores if len(v) >= LARGO_MINIMO_DE_SECRETO), key=len, reverse=True)
        self._destino = destino

    def escribir(self, texto: str = "") -> None:
        for secreto in self._secretos:
            texto = texto.replace(secreto, "[oculto]")
        self._destino.write(texto + "\n")
        if hasattr(self._destino, "flush"):
            self._destino.flush()


def _nuevo_hilo() -> str:
    return f"consola-{uuid.uuid4().hex[:8]}"


# --- Comandos


def _estado(ctx: Contexto, id_hilo: str, escribir: Escribir) -> None:
    info = ver_estado(ctx, empresa_id=EMPRESA, id_hilo=id_hilo)
    if not info["existe"]:
        escribir(f"Hilo {id_hilo}: no existe todavía.")
        return
    escribir(f"Hilo {id_hilo} · situación: {info['situacion']} · resultado: {info['resultado']} · motivo: {info['motivo']}")
    if info["folio"]:
        escribir(f"Folio: {info['folio']}")
    if info["resumen"]:
        escribir(f"Resumen: {info['resumen']}")
    escribir(f"Campos: {json.dumps(info['campos'], ensure_ascii=False)}")
    escribir(f"Preguntas contestadas: {len(info['preguntas_y_respuestas'])}")
    for n, mensaje in enumerate(info["transcripcion"], 1):
        escribir(f"  [{n}] {mensaje}")
    if info["aviso_evidencia_omitida"]:
        escribir(info["aviso_evidencia_omitida"])
    escribir("Contacto: " + ("guardado en su tabla (no se muestra)" if info["contacto"] else "ninguno"))


def _decidir(ctx: Contexto, id_hilo: str, decision: bool, escribir: Escribir) -> None:
    resultado = decidir_aprobacion(ctx, empresa_id=EMPRESA, id_hilo=id_hilo, decision=decision)
    if not resultado.aplicada:
        escribir(f"No se aplicó la decisión: {resultado.motivo}")
        if resultado.respuesta is not None:
            escribir(f"Ariadna> {resultado.respuesta.respuesta}")
        return
    escribir(f"Decisión: {'aprobada' if decision else 'rechazada'} · aprobador (rol): {ctx.config.aprobador_rol}")
    escribir(f"Ariadna> {resultado.respuesta.respuesta}")
    escribir(f"[resultado: {resultado.respuesta.resultado}]")
    folio = ver_estado(ctx, empresa_id=EMPRESA, id_hilo=id_hilo)["folio"]
    if folio:
        escribir(f"Folio: {folio}")


def _expirar(ctx: Contexto, escribir: Escribir) -> None:
    avisos = expirar_pendientes(ctx, ctx.reloj.ahora())
    escribir("1 aviso" if len(avisos) == 1 else f"{len(avisos)} avisos")
    for aviso in avisos:
        escribir(f"  {aviso.id_hilo}: {aviso.respuesta.respuesta} [{aviso.respuesta.resultado}]")


def _correos(ctx: Contexto, escribir: Escribir, *, correo_real: bool = False) -> None:
    filas = ctx.registro.correos_simulados()
    if not filas:
        escribir("No hay correos simulados guardados.")
        return
    aviso = "los envíos reales no se listan" if correo_real else "no se envió nada real"
    escribir(f"{len(filas)} correo(s) simulado(s) guardado(s); {aviso}:")
    for fila in filas:
        escribir(f"- [{fila['tipo']}] para {fila['destinatario']} · hilo {fila['id_hilo']}")
        escribir(f"  Asunto: {fila['asunto']}")
        for linea in str(fila["cuerpo"]).splitlines():
            escribir(f"    {linea}")


def _mensaje(ctx: Contexto, id_hilo: str, texto: str, contacto: str, escribir: Escribir) -> None:
    respuesta = enviar_mensaje(
        ctx, empresa_id=EMPRESA, id_hilo=id_hilo, id_mensaje=uuid.uuid4().hex, canal="consola",
        texto=texto, contacto=contacto,
    )
    escribir(f"Ariadna> {respuesta.respuesta}")
    escribir(f"[resultado: {respuesta.resultado}]")


# --- La sesion


def sesion(
    ctx: Contexto, lineas: Iterable[str], escribir: Escribir, *,
    id_hilo: str, contacto: str = CONTACTO_SINTETICO, modo_guion: bool = False, correo_real: bool = False,
) -> int:
    """Lee lineas hasta `/salir` o el final. Devuelve 0, o 1 si algo fallo por el camino."""
    hubo_error = False
    for cruda in lineas:
        linea = cruda.strip()
        if modo_guion:
            if not linea or linea.startswith("#"):
                continue
            escribir(f"> {linea}")
        elif not linea:
            escribir("(línea vacía: no se envió nada)")
            continue
        try:
            if not linea.startswith("/"):
                _mensaje(ctx, id_hilo, linea, contacto, escribir)
                continue
            comando = linea.split()[0].lower()
            if comando == "/salir":
                break
            if comando == "/nuevo":
                id_hilo = _nuevo_hilo()
                escribir(f"Hilo nuevo: {id_hilo}")
            elif comando == "/estado":
                _estado(ctx, id_hilo, escribir)
            elif comando in ("/aprobar", "/rechazar"):
                _decidir(ctx, id_hilo, comando == "/aprobar", escribir)
            elif comando == "/expirar":
                _expirar(ctx, escribir)
            elif comando == "/correos":
                _correos(ctx, escribir, correo_real=correo_real)
            else:
                escribir("Comando desconocido. Comandos: " + " ".join(COMANDOS))
        except HiloInterrumpido:
            hubo_error = True
            escribir("El hilo quedó a medias porque un nodo falló. Usa /nuevo para empezar otro.")
        except Exception as error:  # noqa: BLE001 - la consola no se cae por un mensaje; solo se cita la clase
            hubo_error = True
            escribir(f"Error inesperado ({type(error).__name__}). La sesión sigue.")
    return 1 if hubo_error else 0


# --- Programa


def _interactivo() -> Iterator[str]:
    while True:
        try:
            yield input("> ")
        except EOFError:
            return


def _argumentos(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m ariadna.consola", description="Consola de Ariadna (empresa ALFA).")
    parser.add_argument("--hilo", default=None, help="id del hilo; sin él se genera uno")
    parser.add_argument("--guion", default=None, help="archivo con un mensaje o comando por línea")
    parser.add_argument("--carpeta", default="estado-consola", help="carpeta de mesa.db y estado.db (*.db no se sube a git)")
    parser.add_argument("--contacto", default=CONTACTO_SINTETICO, help="contacto sintético del solicitante (nunca uno real)")
    return parser.parse_args(argv)


def main(
    argv: list[str] | None = None, *, entorno: Mapping[str, str] | None = None, stdin: Any = None,
    stdout: TextIO | None = None, crear: Callable[..., Any] | None = None,
) -> int:
    args = _argumentos(argv)
    entorno = os.environ if entorno is None else entorno
    salida = Salida(stdout or sys.stdout, entorno)
    crear = crear or partial(crear_aplicacion, anotar=salida.escribir)
    try:
        app = crear(entorno, Path(args.carpeta))
    except ConfiguracionDeEntorno as problema:
        salida.escribir(f"Configuración inválida: {problema}")
        return 2
    try:
        entrada = stdin or sys.stdin
        modo_guion = True
        if args.guion:
            try:
                with open(args.guion, encoding="utf-8") as archivo:
                    lineas: Iterable[str] = archivo.read().splitlines()
            except OSError:
                salida.escribir("No se pudo leer el guion.")
                return 2
        elif entrada.isatty():
            modo_guion, lineas = False, _interactivo()
        else:
            lineas = entrada
        id_hilo = args.hilo or _nuevo_hilo()
        salida.escribir(f"Ariadna · consola · empresa {EMPRESA} · hilo {id_hilo}")
        for linea in app.informe:
            salida.escribir(f"  {linea}")
        correo_real = leer_correo(entorno) is not None
        salida.escribir(
            "Límite declarado: el correo es SIMULADO; /correos muestra lo guardado, no se envía nada."
            if not correo_real else
            "Límite declarado: el correo es REAL para el contacto de TI; /correos muestra solo lo simulado."
        )
        salida.escribir("Comandos: " + " ".join(COMANDOS))
        return sesion(
            app.ctx, lineas, salida.escribir, id_hilo=id_hilo, contacto=args.contacto, modo_guion=modo_guion,
            correo_real=correo_real,
        )
    except KeyboardInterrupt:
        salida.escribir("Interrumpido.")
        return 130
    finally:
        app.cerrar()


if __name__ == "__main__":
    sys.exit(main())
