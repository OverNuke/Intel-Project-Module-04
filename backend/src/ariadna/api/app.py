"""Las rutas HTTP (spec 006). Cada una traduce la peticion a una funcion de `aplicacion/` y su resultado a JSON.

Reglas de este modulo:
- Las rutas son `def` (sincronas): el grafo es sincrono y FastAPI las corre en un grupo de hilos.
- Todo lo que toca un hilo de conversacion pasa por su candado. Orden fijo: `mensaje:` y despues `hilo:`.
- Un error es `{"error": codigo}`. Nunca el texto de una excepcion (puede citar la solicitud): a la salida solo va
  su clase (BR-9). Se escribe por `consola.Salida`; ningun mensaje de este modulo lleva valores (Figura 12).
- No hay ninguna ruta que registre un ticket: solo el grafo, tras una aprobacion (BR-11, D-03).
"""

import re
import sys
import time
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Annotated, Any

import anyio.to_thread
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field, field_validator
from starlette.exceptions import HTTPException as ErrorHttp

from ariadna.api.acceso import DESAFIO, VENTANA_S, Credenciales, Portero, origen_permitido
from ariadna.api.candados import CandadosPorLlave
from ariadna.api.estaticos import TIPOS, buscar, listar_dist
from ariadna.aplicacion import mesa
from ariadna.aplicacion.contexto import Contexto
from ariadna.aplicacion.enviar_mensaje import HiloInterrumpido, enviar_mensaje
from ariadna.aplicacion.expirar_pendientes import expirar_pendientes
from ariadna.aplicacion.vista_hilo import ver_hilo
from ariadna.consola import Salida

CONTACTO_SINTETICO = "solicitante@alfa.example"  # BR-12: nunca un correo real
CANAL = "web"
TEXTO_MAXIMO = 4000
HILOS_DE_TRABAJO = 100  # AnyIO trae 40: con el modelo lento, 40 peticiones en espera dejarian a las demas sin hilo

_UUID = r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
_CODIGOS_HTTP = {404: "no_existe", 405: "metodo_no_permitido"}
_CABECERAS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    # `style-src-attr`: el esqueleto de la mesa usa un atributo style=. `data:`: el favicon.
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self'; style-src-attr 'unsafe-inline'; "
        "img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; "
        "form-action 'self'; frame-ancestors 'none'"
    ),
}


class EntradaMensaje(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_mensaje: str = Field(pattern=_UUID)
    texto: str = Field(max_length=TEXTO_MAXIMO)

    @field_validator("texto")
    @classmethod
    def _con_contenido(cls, texto: str) -> str:
        if not texto.strip():
            raise ValueError("texto vacio")
        texto.encode("utf-8")  # un sustituto suelto no se puede guardar: mejor 422 que fallar al escribir
        return texto


def _uuid_de_ruta(id: str) -> str:  # noqa: A002 - es el nombre del parametro de la ruta
    if not re.match(_UUID, id):
        raise HTTPException(404)
    return id.lower()


Id = Annotated[str, Depends(_uuid_de_ruta)]


def _error(estado: int, codigo: str, cabeceras: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse({"error": codigo}, status_code=estado, headers=cabeceras)


def _es_de_la_mesa(ruta: str) -> bool:
    return any(ruta == base or ruta.startswith(base + "/") for base in ("/mesa", "/api/mesa"))


def construir_app(
    ctx: Contexto,
    *,
    credenciales: Credenciales,
    contacto: str = CONTACTO_SINTETICO,
    agentes: str = "gemini",
    dist: Path | None = None,
    al_cerrar: Callable[[], None] | None = None,
    reloj_de_intentos: Callable[[], float] = time.monotonic,
    anotar: Callable[[str], None] | None = None,
) -> FastAPI:
    anotar = anotar or Salida(sys.stderr, {}).escribir
    candados = CandadosPorLlave()
    portero = Portero(credenciales, reloj=reloj_de_intentos)
    archivos = listar_dist(dist)

    def candado_de_hilo(id_hilo: str):
        return candados.tomar(f"hilo:{id_hilo}")

    def expirar() -> None:
        """FR-25 sin planificador: al arrancar, al listar y al leer un hilo vencido. Un fallo no tumba la lectura."""
        try:
            expirar_pendientes(ctx, ctx.reloj.ahora(), candado=candado_de_hilo)
        except Exception as error:  # noqa: BLE001
            anotar(f"ariadna.api: fallo la expiración ({type(error).__name__})")

    @asynccontextmanager
    async def vida(_: FastAPI) -> AsyncIterator[None]:
        anyio.to_thread.current_default_thread_limiter().total_tokens = HILOS_DE_TRABAJO
        expirar()
        try:
            yield
        finally:
            if al_cerrar:
                al_cerrar()

    # Sin /docs ni /openapi.json: no se publica el esquema y la CSP no los dejaria funcionar.
    app = FastAPI(lifespan=vida, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.portero = portero

    # --- Errores y cabeceras

    @app.exception_handler(RequestValidationError)
    async def entrada_invalida(_: Request, __: RequestValidationError) -> JSONResponse:
        return _error(422, "entrada_invalida")  # el 422 por omision repite lo que se envio

    @app.exception_handler(ErrorHttp)
    async def error_http(_: Request, error: ErrorHttp) -> JSONResponse:
        # Un 400 de FastAPI es un cuerpo que no se pudo leer.
        if error.status_code == 400:
            return _error(422, "entrada_invalida")
        return _error(error.status_code, _CODIGOS_HTTP.get(error.status_code, "interno"), error.headers)

    def _puerta(request: Request) -> Response | None:
        """La mesa entera, tambien lo que no existe, pide credenciales."""
        ruta = request.scope["path"]
        if not _es_de_la_mesa(ruta):
            return None
        ip = request.client.host if request.client else ""
        negado = portero.revisar(ip, request.headers.get("authorization"))
        if negado == 429:
            return _error(429, "demasiados_intentos", {"Retry-After": str(VENTANA_S)})
        if negado:
            return _error(401, "no_autorizado", {"WWW-Authenticate": DESAFIO})
        if request.method not in ("GET", "HEAD") and not origen_permitido(request.headers):
            return _error(403, "origen_no_permitido")
        return None

    @app.middleware("http")
    async def guardian_http(request: Request, siguiente: Callable[[Request], Any]) -> Response:
        try:
            respuesta = _puerta(request) or await siguiente(request)
        except Exception as error:  # noqa: BLE001 - solo la clase: el texto puede citar la solicitud
            anotar(f"ariadna.api: error interno ({type(error).__name__})")
            respuesta = _error(500, "interno")
        respuesta.headers.update(_CABECERAS)
        if request.scope["path"].startswith("/api/"):
            respuesta.headers["Cache-Control"] = "no-store"
        return respuesta

    # --- Chat (abierto: no puede aprobar ni leer borradores)

    @app.post("/api/hilos/{id}/mensajes")
    def mandar(id_hilo: Id, cuerpo: EntradaMensaje):
        id_mensaje = cuerpo.id_mensaje.lower()
        # El candado del mensaje evita que el mismo id corra a la vez en dos hilos (BR-7).
        with candados.tomar(f"mensaje:{id_mensaje}"):
            previo = ctx.registro.buscar_mensaje(ctx.config.empresa_id, id_mensaje)
            if previo is not None and previo["id_hilo"] != id_hilo:
                return _error(409, "id_mensaje_en_otro_hilo")
            with candado_de_hilo(id_hilo):
                try:
                    enviar_mensaje(
                        ctx, empresa_id=ctx.config.empresa_id, id_hilo=id_hilo, id_mensaje=id_mensaje,
                        canal=CANAL, texto=cuerpo.texto, contacto=contacto,
                    )
                except HiloInterrumpido:
                    return _error(409, "hilo_interrumpido")
                return ver_hilo(ctx, id_hilo=id_hilo)

    @app.get("/api/hilos/{id}")
    def leer_hilo(id_hilo: Id):
        ficha = ctx.registro.ficha_de_aprobacion(ctx.config.empresa_id, id_hilo)
        if ficha and ficha["estado"] == "pendiente" and _vencida(ficha):
            expirar()  # antes de tomar el candado: la expiracion toma el suyo
        with candado_de_hilo(id_hilo):
            return ver_hilo(ctx, id_hilo=id_hilo)

    def _vencida(ficha: dict[str, Any]) -> bool:
        return ctx.reloj.ahora() >= datetime.fromisoformat(ficha["vence_en"])

    # --- La mesa (protegida por `_puerta`)

    @app.get("/api/mesa/solicitudes")
    def listar():
        expirar()
        return mesa.listar_solicitudes(ctx)

    def _con_solicitud(id_solicitud: str, hacer: Callable[[], Any]) -> Any:
        """Busca la solicitud y corre `hacer` con el candado de su hilo."""
        ficha = mesa.buscar_solicitud(ctx, id_solicitud)
        if ficha is None:
            return _error(404, "no_existe")
        with candado_de_hilo(ficha["id_hilo"]):
            try:
                return hacer()
            except HiloInterrumpido:
                return _error(409, "hilo_interrumpido")
            except mesa.NoEsperaAprobacion:
                return _error(409, "no_espera_aprobacion")

    @app.get("/api/mesa/solicitudes/{id}")
    def borrador(id_solicitud: Id):
        return _con_solicitud(
            id_solicitud, lambda: mesa.leer_borrador(ctx, id_solicitud) or _error(404, "no_existe")
        )

    @app.get("/api/mesa/solicitudes/{id}/resultado")
    def resultado(id_solicitud: Id):
        return _con_solicitud(
            id_solicitud, lambda: mesa.leer_resultado(ctx, id_solicitud) or _error(404, "sin_decision")
        )

    @app.post("/api/mesa/solicitudes/{id}/aprobar")
    def aprobar(id_solicitud: Id):
        return _con_solicitud(id_solicitud, lambda: mesa.decidir_solicitud(ctx, id_solicitud, True))

    @app.post("/api/mesa/solicitudes/{id}/rechazar")
    def rechazar(id_solicitud: Id):
        return _con_solicitud(id_solicitud, lambda: mesa.decidir_solicitud(ctx, id_solicitud, False))

    @app.get("/api/salud")
    def salud():
        return {"estado": "ok", "agentes": agentes}

    # --- El frontend compilado. Va al final: `/api` ya se resolvio arriba y nunca cae al indice.

    if archivos:

        @app.get("/{ruta:path}")
        def pagina(ruta: str):
            if ruta == "api" or ruta.startswith("api/"):
                return _error(404, "no_existe")
            archivo = buscar(archivos, ruta)
            if archivo is None:
                return _error(404, "no_existe")
            return FileResponse(archivo, media_type=TIPOS.get(archivo.suffix.lower(), "application/octet-stream"))

    return app
