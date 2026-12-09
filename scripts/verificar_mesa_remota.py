"""Verifica `mesa` en linea: llama a la URL sin token, con un token incorrecto y con el token real.

Uso:
    python scripts/verificar_mesa_remota.py https://SERVICIO.run.app
    python scripts/verificar_mesa_remota.py            (toma la URL de MESA_URL)

El token sale de la variable MESA_TOKEN o de `backend/.env`; nunca se imprime. Solo usa la biblioteca
estandar, asi corre desde otra red o desde otra PC sin instalar nada.

Que comprueba (todas deben salir bien):
    1. sin token          -> HTTP 401
    2. token incorrecto   -> HTTP 401
    3. con token          -> HTTP 200, `tools/list` devuelve exactamente `consultar_catalogo`, y
                             `consultar_catalogo(mesa="TI")` devuelve al menos una categoria (los datos llegaron).

La primera llamada tambien mide el arranque en frio: si la instancia estaba dormida, tarda mas que las siguientes.

Codigos de salida: 0 todo bien, 1 alguna comprobacion fallo, 2 falta la URL o el token, o la URL es http://
fuera de localhost (el token viajaria en claro; no se hace ninguna llamada).
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ENV_POR_DEFECTO = RAIZ / "backend" / ".env"
HERRAMIENTAS_ESPERADAS = ["consultar_catalogo"]
TOKEN_INCORRECTO = "token-incorrecto-de-prueba"
VERSION_PROTOCOLO = "2025-06-18"
MESA_DE_PRUEBA = "TI"
TIEMPO_MAXIMO = 60.0  # la primera llamada puede incluir un arranque en frio


@dataclass
class Comprobacion:
    nombre: str
    ok: bool = False
    estado: int | None = None
    segundos: float = 0.0
    detalle: str = ""
    herramientas: list[str] | None = None
    categorias: int | None = None


@dataclass
class _Respuesta:
    estado: int
    cabeceras: dict[str, str] = field(default_factory=dict)
    cuerpo: bytes = b""


# --- Configuracion: el token y la URL salen del entorno o de un .env, y el token no se imprime


def cargar_valor(nombre: str, env: Mapping[str, str], archivo: Path | None) -> str | None:
    """El entorno manda sobre el archivo. Quita espacios, comillas y saltos de linea. Vacio cuenta como ausente."""
    valor = (env.get(nombre) or "").strip()
    if valor:
        return valor
    if archivo is None or not archivo.is_file():
        return None
    for linea in archivo.read_text(encoding="utf-8-sig").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        if linea.startswith("export "):
            linea = linea[len("export "):].lstrip()
        clave, separador, resto = linea.partition("=")
        if separador and clave.strip() == nombre:
            resto = resto.strip()
            if len(resto) >= 2 and resto[0] == resto[-1] and resto[0] in "\"'":
                resto = resto[1:-1]
            resto = resto.strip()
            return resto or None
    return None


def cargar_token(env: Mapping[str, str], archivo: Path | None) -> str | None:
    return cargar_valor("MESA_TOKEN", env, archivo)


# --- Protocolo MCP sobre HTTP (JSON-RPC; la respuesta llega como JSON o como SSE)


def leer_respuesta(cuerpo: bytes, tipo_contenido: str) -> dict:
    texto = cuerpo.decode("utf-8", errors="replace").strip()
    if not texto:
        return {}
    if "text/event-stream" not in tipo_contenido:
        return json.loads(texto)
    datos: list[str] = []
    for linea in texto.splitlines() + [""]:
        if linea.startswith("data:"):
            datos.append(linea[len("data:"):].strip())
        elif not linea and datos:
            mensaje = json.loads("\n".join(datos))
            if "result" in mensaje or "error" in mensaje:
                return mensaje
            datos = []
    return {}


HOSTS_LOCALES = {"localhost", "127.0.0.1", "::1"}


def esquema_inseguro(url: str) -> bool:
    """True si mandar el token a esa URL lo expondria: solo vale https, o http hacia esta misma maquina."""
    partes = urllib.parse.urlsplit(url.strip())
    if partes.scheme == "https":
        return False
    return not (partes.scheme == "http" and (partes.hostname or "").lower() in HOSTS_LOCALES)


def _normalizar(url: str) -> str:
    partes = urllib.parse.urlsplit(url.strip())
    ruta = partes.path if partes.path not in ("", "/") else "/mcp"
    return urllib.parse.urlunsplit((partes.scheme, partes.netloc, ruta, "", ""))


def _enviar(
    url: str, mensaje: dict, *, token: str | None, sesion: str | None, version: str | None, timeout: float
) -> _Respuesta:
    cabeceras = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "User-Agent": "verificar-mesa-remota/1",
    }
    if token is not None:
        cabeceras["Authorization"] = f"Bearer {token}"
    if sesion:
        cabeceras["Mcp-Session-Id"] = sesion
    if version:
        cabeceras["MCP-Protocol-Version"] = version
    peticion = urllib.request.Request(url, data=json.dumps(mensaje).encode(), headers=cabeceras, method="POST")
    try:
        with urllib.request.urlopen(peticion, timeout=timeout) as respuesta:
            return _Respuesta(
                respuesta.status, {k.lower(): v for k, v in respuesta.headers.items()}, respuesta.read()
            )
    except urllib.error.HTTPError as error:  # 401, 4xx y 5xx llegan aqui: son una respuesta, no una falla de red
        return _Respuesta(error.code, {k.lower(): v for k, v in error.headers.items()}, error.read())


def _solicitud(identificador: int, metodo: str, parametros: dict | None = None) -> dict:
    mensaje: dict = {"jsonrpc": "2.0", "id": identificador, "method": metodo}
    if parametros is not None:
        mensaje["params"] = parametros
    return mensaje


def _inicializar(url: str, token: str | None, timeout: float) -> _Respuesta:
    parametros = {
        "protocolVersion": VERSION_PROTOCOLO,
        "capabilities": {},
        "clientInfo": {"name": "verificar-mesa-remota", "version": "1"},
    }
    return _enviar(
        url, _solicitud(1, "initialize", parametros), token=token, sesion=None, version=None, timeout=timeout
    )


def _esperando_401(nombre: str, url: str, token: str | None, timeout: float) -> Comprobacion:
    resultado = Comprobacion(nombre)
    inicio = time.monotonic()
    try:
        resultado.estado = _inicializar(url, token, timeout).estado
        resultado.ok = resultado.estado == 401
        resultado.detalle = "" if resultado.ok else "debia responder 401"
    except OSError as error:
        resultado.detalle = f"sin respuesta: {type(error).__name__}"
    resultado.segundos = time.monotonic() - inicio
    return resultado


def _contar_categorias(resultado: dict) -> int | None:
    estructurado = (resultado.get("structuredContent") or {}).get("result")
    if isinstance(estructurado, list):
        return len(estructurado)
    for bloque in resultado.get("content") or []:
        try:
            datos = json.loads(bloque.get("text", ""))
        except (ValueError, AttributeError):
            continue
        if isinstance(datos, list):
            return len(datos)
    return None


def _con_token(url: str, token: str, timeout: float) -> Comprobacion:
    resultado = Comprobacion("con token")
    inicio = time.monotonic()
    try:
        inicial = _inicializar(url, token, timeout)
        resultado.estado = inicial.estado
        if inicial.estado != 200:
            resultado.detalle = "debia responder 200"
            return resultado
        contenido = leer_respuesta(inicial.cuerpo, inicial.cabeceras.get("content-type", ""))
        version = (contenido.get("result") or {}).get("protocolVersion", VERSION_PROTOCOLO)
        sesion = inicial.cabeceras.get("mcp-session-id")

        def enviar(mensaje: dict) -> _Respuesta:
            return _enviar(url, mensaje, token=token, sesion=sesion, version=version, timeout=timeout)

        enviar({"jsonrpc": "2.0", "method": "notifications/initialized"})
        lista = enviar(_solicitud(2, "tools/list", {}))
        cuerpo = leer_respuesta(lista.cuerpo, lista.cabeceras.get("content-type", ""))
        resultado.herramientas = sorted(t.get("name", "") for t in (cuerpo.get("result") or {}).get("tools", []))
        if resultado.herramientas != HERRAMIENTAS_ESPERADAS:
            resultado.detalle = f"debia listar solo {', '.join(HERRAMIENTAS_ESPERADAS)}"
            return resultado
        llamada = enviar(
            _solicitud(3, "tools/call", {"name": "consultar_catalogo", "arguments": {"mesa": MESA_DE_PRUEBA}})
        )
        cuerpo = leer_respuesta(llamada.cuerpo, llamada.cabeceras.get("content-type", ""))
        datos = cuerpo.get("result") or {}
        if llamada.estado != 200 or datos.get("isError") or "error" in cuerpo:
            resultado.detalle = f"consultar_catalogo fallo (HTTP {llamada.estado})"
            return resultado
        resultado.categorias = _contar_categorias(datos)
        if not resultado.categorias:
            resultado.detalle = "consultar_catalogo no devolvio categorias (faltan los datos?)"
            return resultado
        resultado.ok = True
    except (OSError, ValueError) as error:  # ValueError: la respuesta no era JSON ni SSE
        resultado.detalle = f"sin respuesta valida: {type(error).__name__}"
    finally:
        resultado.segundos = time.monotonic() - inicio
    return resultado


def verificar(url: str, token: str, *, timeout: float = TIEMPO_MAXIMO) -> list[Comprobacion]:
    url = _normalizar(url)
    return [
        _esperando_401("sin token", url, None, timeout),
        _esperando_401("token incorrecto", url, TOKEN_INCORRECTO, timeout),
        _con_token(url, token, timeout),
    ]


# --- Salida y arranque


def _linea(r: Comprobacion) -> str:
    partes = [f"HTTP {r.estado}" if r.estado is not None else "sin estado"]
    if r.herramientas is not None:
        partes.append("herramientas: " + (", ".join(r.herramientas) or "ninguna"))
    if r.categorias is not None:
        partes.append(f"catalogo {MESA_DE_PRUEBA}: {r.categorias} categorias")
    if r.detalle:
        partes.append(r.detalle)
    return f"[{'OK ' if r.ok else 'FALLO'}] {r.nombre:<17} " + "; ".join(partes) + f"  ({r.segundos:.1f} s)"


def main(argv: Sequence[str] | None = None, env: Mapping[str, str] | None = None) -> int:
    usa_archivo_por_defecto = env is None  # las pruebas pasan `env` y no deben leer el .env real
    env = os.environ if env is None else env
    analizador = argparse.ArgumentParser(description="Verifica `mesa` en linea, con y sin token.")
    analizador.add_argument("url", nargs="?", help="URL del servicio (si no, se usa MESA_URL)")
    analizador.add_argument("--env", type=Path, help=f"archivo .env con MESA_TOKEN (por defecto {ENV_POR_DEFECTO.name})")
    analizador.add_argument("--timeout", type=float, default=TIEMPO_MAXIMO, help="segundos por llamada")
    argumentos = analizador.parse_args(argv)
    archivo = argumentos.env or (ENV_POR_DEFECTO if usa_archivo_por_defecto else None)

    url = argumentos.url or cargar_valor("MESA_URL", env, archivo)
    if not url:
        print("falta la URL: pasala como argumento o define MESA_URL", file=sys.stderr)
        return 2
    if esquema_inseguro(url):
        print("la URL debe ser https:// (http:// solo vale hacia localhost): el token viajaria en claro", file=sys.stderr)
        return 2
    token = cargar_token(env, archivo)
    if not token:
        print("falta MESA_TOKEN: definelo en el entorno o en backend/.env", file=sys.stderr)
        return 2

    print(f"mesa remota: {_normalizar(url)}")
    print(f"token: definido ({len(token)} caracteres, no se muestra)")
    resultados = verificar(url, token, timeout=argumentos.timeout)
    for resultado in resultados:
        print(_linea(resultado))
    print(f"primer llamado: {resultados[0].segundos:.1f} s (si es mucho mayor que los siguientes, la instancia dormia)")
    fallos = [r.nombre for r in resultados if not r.ok]
    print("RESULTADO: todo correcto" if not fallos else f"RESULTADO: FALLO en {', '.join(fallos)}")
    return 1 if fallos else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")  # una consola antigua no debe romper la salida
    raise SystemExit(main())
