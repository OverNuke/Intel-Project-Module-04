"""Las rutas HTTP (spec 006). Cada una traduce la peticion a una funcion de `aplicacion/` y su resultado a JSON.

Reglas de este modulo:
- Las rutas son `def` (sincronas): el grafo es sincrono y FastAPI las corre en un grupo de hilos.
- Todo lo que toca un hilo de conversacion pasa por su candado. Orden fijo: `mensaje:` y despues `hilo:`. `AccesoDB`
  es una hoja: nunca se sostiene mientras se espera un candado (spec 007).
- Quien es la persona sale SIEMPRE de la sesion del servidor (cookie), nunca del cuerpo ni de una cabecera (spec 007 §3).
- Un error es `{"error": codigo}`. Nunca el texto de una excepcion (puede citar la solicitud): a la salida solo va
  su clase (BR-9). Se escribe por `consola.Salida`; ningun mensaje de este modulo lleva valores (Figura 12).
- No hay ninguna ruta que registre un ticket: solo el grafo, tras una aprobacion (BR-11, D-03).
- Cerrar un ticket (spec 008) es irreversible y solo esta bajo `/api/mesa/`: `_puerta` exige TI y origen permitido.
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

from ariadna.api.acceso import COOKIE, POR_CUENTA, POR_IP, LimiteDeIntentos, ip_del_cliente, origen_permitido
from ariadna.api.candados import CandadosPorLlave
from ariadna.api.estaticos import TIPOS, buscar, listar_dist
from ariadna.aplicacion import mesa, metricas, tickets
from ariadna.aplicacion.acceso import Acceso, Cuenta, SesionActiva
from ariadna.aplicacion.enviar_formulario import (
    FormularioInvalido,
    catalogo_del_formulario,
    enviar_formulario,
    formulario_disponible,
    validar_formulario,
)
from ariadna.aplicacion.contexto import Contexto
from ariadna.aplicacion.enviar_mensaje import HiloInterrumpido, configuracion_de_hilo, enviar_mensaje
from ariadna.aplicacion.expirar_pendientes import expirar_pendientes
from ariadna.aplicacion.vista_hilo import ver_hilo
from ariadna.consola import Salida

CONTACTO_SINTETICO = "solicitante@alfa.example"  # BR-12: nunca un correo real
CANAL = "web"
TEXTO_MAXIMO = 4000
LISTA_MAXIMA = 50  # `GET /api/hilos`: las solicitudes mas recientes de la cuenta
LARGO_DE_CLAVE_MAXIMO = 256
SOLUCION_MAXIMA = 1000  # spec 008 O-2
HILOS_DE_TRABAJO = 100  # AnyIO trae 40: con el modelo lento, 40 peticiones en espera dejarian a las demas sin hilo

_UUID = r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
_FOLIO = r"^[A-Z0-9]{1,16}-[A-Z0-9]{1,16}-\d{4}-\d{6}$"  # {EMPRESA}-{MESA}-{AAAA}-{NNNNNN} (BR-6)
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


class EntradaSesion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    correo: str = Field(max_length=254)
    clave: str = Field(max_length=LARGO_DE_CLAVE_MAXIMO)

    @field_validator("correo", "clave")
    @classmethod
    def _se_puede_guardar(cls, valor: str) -> str:
        valor.encode("utf-8")  # un sustituto suelto no se puede procesar: mejor 422
        return valor


class EntradaCierre(BaseModel):
    model_config = ConfigDict(extra="forbid")

    solucion: str = Field(max_length=SOLUCION_MAXIMA)  # que diga algo lo comprueba el Guardian

    @field_validator("solucion")
    @classmethod
    def _se_puede_guardar(cls, valor: str) -> str:
        valor.encode("utf-8")  # un sustituto suelto no se puede guardar: mejor 422
        return valor


class EntradaFormulario(BaseModel):
    """El formulario manual (SDD 015). Sin prioridad, impacto ni urgencia: un campo de mas es 422."""

    model_config = ConfigDict(extra="forbid")

    id_mensaje: str = Field(pattern=_UUID)
    hilo_origen: str = Field(pattern=_UUID)  # el hilo donde fallo el modelo
    categoria: str = Field(max_length=64)
    subcategoria: str = Field(max_length=64)
    valores: dict[str, str] = Field(max_length=16)  # los topes de cada campo los pone `aplicacion`

    @field_validator("valores")
    @classmethod
    def _se_puede_guardar(cls, valores: dict[str, str]) -> dict[str, str]:
        for clave, valor in valores.items():
            clave.encode("utf-8")
            valor.encode("utf-8")  # un sustituto suelto no se puede guardar: mejor 422
        return valores


class EntradaAprobacion(BaseModel):
    """Lo que TI fija al aprobar un borrador manual. Una aprobacion del chat no lleva cuerpo."""

    model_config = ConfigDict(extra="forbid")

    impacto: str = Field(max_length=16)
    urgencia: str = Field(max_length=16)
    categoria: str | None = Field(default=None, max_length=64)
    subcategoria: str | None = Field(default=None, max_length=64)


def _folio_de_ruta(folio: str) -> str:
    if not re.fullmatch(_FOLIO, folio):
        raise HTTPException(404)
    return folio


Folio = Annotated[str, Depends(_folio_de_ruta)]


def _uuid_de_ruta(id: str) -> str:  # noqa: A002 - es el nombre del parametro de la ruta
    if not re.match(_UUID, id):
        raise HTTPException(404)
    return id.lower()


Id = Annotated[str, Depends(_uuid_de_ruta)]


def _cuenta_de_la_sesion(request: Request) -> Cuenta:
    return request.state.cuenta  # la puso `_puerta`: sin sesion valida la peticion no llega a la ruta


Quien = Annotated[Cuenta, Depends(_cuenta_de_la_sesion)]


def _error(estado: int, codigo: str, cabeceras: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse({"error": codigo}, status_code=estado, headers=cabeceras)


def _es_de_la_api(ruta: str) -> bool:
    return ruta == "/api" or ruta.startswith("/api/")


def _es_de_la_mesa(ruta: str) -> bool:
    return ruta == "/api/mesa" or ruta.startswith("/api/mesa/")


def _es_de_supervision(ruta: str) -> bool:
    return ruta == "/api/supervisor" or ruta.startswith("/api/supervisor/")


_PUBLICAS = {("POST", "/api/sesion"), ("GET", "/api/salud"), ("HEAD", "/api/salud")}


def construir_app(
    ctx: Contexto,
    *,
    acceso: Acceso,
    contacto: str = CONTACTO_SINTETICO,
    agentes: str = "gemini",
    dist: Path | None = None,
    al_cerrar: Callable[[], None] | None = None,
    reloj_de_intentos: Callable[[], float] = time.monotonic,
    anotar: Callable[[str], None] | None = None,
    saltos_de_proxy: int = 0,
) -> FastAPI:
    anotar = anotar or Salida(sys.stderr, {}).escribir
    candados = CandadosPorLlave()
    por_ip = LimiteDeIntentos(**POR_IP, reloj=reloj_de_intentos)
    por_cuenta = LimiteDeIntentos(**POR_CUENTA, reloj=reloj_de_intentos)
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
    app.state.acceso = acceso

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
        """Orden fijo (spec 007 plan): origen -> ruta publica -> sesion (401) -> empresa y rol (403) -> actividad.

        Las paginas del frontend (tambien `/mesa/...`) entregan el indice sin sesion: lo que protege los datos es la API.
        Una ruta desconocida de `/api` sin sesion tambien es 401: no se confirma cual existe.
        """
        ruta, metodo = request.scope["path"], request.method
        if not _es_de_la_api(ruta):
            return None
        if metodo not in ("GET", "HEAD") and not origen_permitido(request.headers):
            return _error(403, "origen_no_permitido")
        if (metodo, ruta) in _PUBLICAS:
            return None
        # Leer la sesion no cuenta como actividad: si no, el aviso de expiracion se renovaria solo.
        sesion = acceso.sesion(request.cookies.get(COOKIE), tocar=(metodo, ruta) != ("GET", "/api/sesion"))
        if sesion is None:
            return _error(401, "sin_sesion")
        request.state.cuenta, request.state.sesion = sesion.cuenta, sesion
        if ruta == "/api/sesion" or ruta.startswith("/api/sesion/"):
            return None
        if sesion.cuenta.empresa_id != ctx.config.empresa_id:  # FR-39, P-24: antes de tocar el grafo o las tablas
            return _error(403, "sin_acceso")
        if _es_de_la_mesa(ruta) and sesion.cuenta.rol != "ti":
            return _error(403, "sin_acceso")
        if _es_de_supervision(ruta) and sesion.cuenta.rol != "supervisor":
            return _error(403, "sin_acceso")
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

    # --- La sesion

    def _vista_de_sesion(sesion: SesionActiva) -> dict[str, str]:
        cuenta = sesion.cuenta  # nunca el hash ni el id interno
        zona = ctx.reloj.ahora().tzinfo
        return {
            "nombre": cuenta.nombre, "correo": cuenta.correo, "rol": cuenta.rol,
            "expiraEn": sesion.expira_en.astimezone(zona).isoformat(),
        }

    def _con_cookie(respuesta: Response, request: Request, token: str | None) -> Response:
        atributos = {"path": "/", "httponly": True, "samesite": "strict", "secure": request.url.scheme == "https"}
        if token is None:
            respuesta.delete_cookie(COOKIE, **atributos)
        else:  # sin `max_age`: el vencimiento lo manda el servidor, no el navegador
            respuesta.set_cookie(COOKIE, token, **atributos)
        return respuesta

    @app.post("/api/sesion")
    def entrar(cuerpo: EntradaSesion, request: Request):
        # Detras de un proxy, uvicorn pone en `client` la PRIMERA entrada de `X-Forwarded-For`, que escribe el cliente:
        # la IP se cuenta desde la derecha (`ip_del_cliente`).
        ip = ip_del_cliente(
            request.headers.getlist("x-forwarded-for"), request.client.host if request.client else "", saltos_de_proxy
        )
        llave = cuerpo.correo.strip().lower()  # tambien si no existe: asi el bloqueo no delata quien tiene cuenta
        espera = max(por_ip.espera(ip), por_cuenta.espera(llave))
        if espera:
            return _error(429, "demasiados_intentos", {"Retry-After": str(espera)})
        resultado = acceso.iniciar_sesion(cuerpo.correo, cuerpo.clave)
        if resultado is None:  # clave mala y correo inexistente: la misma respuesta
            por_ip.fallo(ip)
            por_cuenta.fallo(llave)
            return _error(401, "credenciales_invalidas")
        por_cuenta.acierto(llave)
        token, sesion = resultado
        return _con_cookie(JSONResponse(_vista_de_sesion(sesion)), request, token)

    @app.get("/api/sesion")
    def sesion_actual(request: Request):
        return _vista_de_sesion(request.state.sesion)

    @app.post("/api/sesion/renovar")
    def renovar(request: Request):
        sesion = acceso.renovar(request.cookies.get(COOKIE))
        if sesion is None:
            return _error(401, "sin_sesion")
        return _vista_de_sesion(sesion)

    @app.delete("/api/sesion")
    def salir(request: Request):
        acceso.cerrar(request.cookies.get(COOKIE))
        return _con_cookie(Response(status_code=204), request, None)

    # --- Chat y mis solicitudes (cada cuenta ve solo lo suyo)

    def _no_es_suyo(cuenta: Cuenta, id_hilo: str) -> bool:
        """Ajeno, o anterior a este cambio (sin dueno pero con historia): nadie lo lee por la web (spec 007 §4)."""
        dueno = acceso.dueno(ctx.config.empresa_id, id_hilo)
        if dueno is not None:
            return dueno != cuenta.id
        estado = ctx.grafo.get_state(configuracion_de_hilo(id_hilo))
        return bool(estado.values) or bool(ctx.registro.conversacion(ctx.config.empresa_id, id_hilo))

    @app.post("/api/hilos/{id}/mensajes")
    def mandar(id_hilo: Id, cuerpo: EntradaMensaje, cuenta: Quien):
        if _no_es_suyo(cuenta, id_hilo):
            return _error(404, "no_existe")  # igual que un hilo que nunca existio: no se revela cual es
        id_mensaje = cuerpo.id_mensaje.lower()
        empresa_id = ctx.config.empresa_id
        # El candado del mensaje evita que el mismo id corra a la vez en dos hilos (BR-7).
        with candados.tomar(f"mensaje:{id_mensaje}"):
            previo = ctx.registro.buscar_mensaje(empresa_id, id_mensaje)
            if previo is not None and previo["id_hilo"] != id_hilo:
                return _error(409, "id_mensaje_en_otro_hilo")
            # El dueno nace con el primer mensaje, de forma atomica y ANTES de correr el grafo: si dos cuentas llegan a
            # la vez con el mismo UUID nuevo, una gana y a la otra no se le procesa nada.
            if not acceso.reclamar_hilo(empresa_id, id_hilo, cuenta.id, ctx.reloj.ahora()):
                return _error(404, "no_existe")
            with candado_de_hilo(id_hilo):
                try:
                    enviar_mensaje(
                        ctx, empresa_id=empresa_id, id_hilo=id_hilo, id_mensaje=id_mensaje,
                        canal=CANAL, texto=cuerpo.texto, contacto=contacto,
                    )
                except HiloInterrumpido:
                    return _error(409, "hilo_interrumpido")
                acceso.actualizar_hilo(empresa_id, id_hilo, ctx.reloj.ahora())
                return ver_hilo(ctx, id_hilo=id_hilo)

    @app.get("/api/hilos/{id}")
    def leer_hilo(id_hilo: Id, cuenta: Quien):
        if _no_es_suyo(cuenta, id_hilo):
            return _error(404, "no_existe")
        ficha = ctx.registro.ficha_de_aprobacion(ctx.config.empresa_id, id_hilo)
        if ficha and ficha["estado"] == "pendiente" and _vencida(ficha):
            expirar()  # antes de tomar el candado: la expiracion toma el suyo
        with candado_de_hilo(id_hilo):
            return ver_hilo(ctx, id_hilo=id_hilo)

    def _vencida(ficha: dict[str, Any]) -> bool:
        return ctx.reloj.ahora() >= datetime.fromisoformat(ficha["vence_en"])

    @app.get("/api/hilos")
    def mis_solicitudes(cuenta: Quien):
        """Las solicitudes de la cuenta, la mas reciente primero. Nunca el texto de los mensajes ni el contacto."""
        expirar()
        empresa_id = ctx.config.empresa_id
        zona = ctx.reloj.ahora().tzinfo
        salida = []
        for fila in acceso.mis_hilos(empresa_id, cuenta.id, LISTA_MAXIMA):
            id_hilo = fila["id_hilo"]
            with candado_de_hilo(id_hilo):
                hilo = ver_hilo(ctx, id_hilo=id_hilo)
                ficha = ctx.registro.ficha_de_aprobacion(empresa_id, id_hilo)
            item: dict[str, Any] = {"id": id_hilo, "estado": hilo["estado"]}
            for clave in ("referencia", "folio"):  # el folio solo existe tras aprobar (BR-11)
                if hilo["datos"].get(clave):
                    item[clave] = hilo["datos"][clave]
            item["resumen"] = ficha["resumen"] if ficha else None  # el del borrador, ya enmascarado
            if item.get("folio"):
                item |= tickets.cierre_de(ctx, item["folio"])  # spec 008: `cerradoEn` y `solucion`, si ya se cerro
            item["actualizadoEn"] = fila["actualizado_en"].astimezone(zona).isoformat()
            salida.append(item)
        return salida

    # --- Formulario manual de respaldo (SDD 015): solo cuando el modelo fallo

    @app.get("/api/catalogo")
    def catalogo():
        return catalogo_del_formulario(ctx)

    def _invalido(error: FormularioInvalido) -> JSONResponse:
        estado = 409 if error.codigo == "hilo_en_uso" else 422
        return JSONResponse({"error": error.codigo, "campos": list(error.campos)}, status_code=estado)

    @app.post("/api/hilos/{id}/formulario")
    def llenar_formulario(id_hilo: Id, cuerpo: EntradaFormulario, cuenta: Quien):
        empresa_id = ctx.config.empresa_id
        origen, id_mensaje = cuerpo.hilo_origen.lower(), cuerpo.id_mensaje.lower()
        if _no_es_suyo(cuenta, id_hilo) or acceso.dueno(empresa_id, origen) != cuenta.id:
            return _error(404, "no_existe")
        with candados.tomar(f"mensaje:{id_mensaje}"):
            # un envio por conversacion fallida: nadie mas puede usar el mismo origen mientras este entra
            with candados.tomar(f"formulario:{origen}"):
                previo = ctx.registro.buscar_mensaje(empresa_id, id_mensaje)
                if previo is not None and previo["id_hilo"] != id_hilo:
                    return _error(409, "id_mensaje_en_otro_hilo")
                if previo is None:  # un reenvio ya paso estas dos puertas
                    with candado_de_hilo(origen):
                        if not formulario_disponible(ctx, origen, destino=id_hilo):
                            return _error(409, "formulario_no_disponible")
                    try:  # antes de reclamar el hilo: un formulario malo no deja una solicitud vacia en la lista
                        validar_formulario(ctx, cuerpo.categoria, cuerpo.subcategoria, cuerpo.valores)
                    except FormularioInvalido as error:
                        return _invalido(error)
                if not acceso.reclamar_hilo(empresa_id, id_hilo, cuenta.id, ctx.reloj.ahora()):
                    return _error(404, "no_existe")
                with candado_de_hilo(id_hilo):
                    try:
                        enviar_formulario(
                            ctx, empresa_id=empresa_id, id_hilo=id_hilo, id_mensaje=id_mensaje,
                            categoria=cuerpo.categoria, subcategoria=cuerpo.subcategoria, valores=cuerpo.valores,
                            contacto=contacto, hilo_origen=origen,
                        )
                    except FormularioInvalido as error:
                        return _invalido(error)
                    acceso.actualizar_hilo(empresa_id, id_hilo, ctx.reloj.ahora())
                    return ver_hilo(ctx, id_hilo=id_hilo)

    # --- La mesa (solo TI: lo decide `_puerta`)

    @app.get("/api/mesa/solicitudes")
    def listar():
        expirar()
        return mesa.listar_solicitudes(ctx)

    def _con_solicitud(id_solicitud: str, hacer: Callable[[dict[str, Any]], Any]) -> Any:
        """Busca la solicitud y corre `hacer(ficha)` con el candado de su hilo."""
        ficha = mesa.buscar_solicitud(ctx, id_solicitud)
        if ficha is None:
            return _error(404, "no_existe")
        with candado_de_hilo(ficha["id_hilo"]):
            try:
                return hacer(ficha)
            except HiloInterrumpido:
                return _error(409, "hilo_interrumpido")
            except mesa.NoEsperaAprobacion:
                return _error(409, "no_espera_aprobacion")
            except mesa.AjusteInvalido as error:  # el texto es un codigo nuestro; la solicitud sigue pendiente
                return _error(422, str(error))

    def _decidir(
        id_solicitud: str, decision: bool, cuenta: Cuenta, ajuste: dict[str, str] | None = None
    ) -> Any:
        def hacer(ficha: dict[str, Any]) -> dict[str, Any]:
            # Con el candado del hilo ya tomado: solo la decision que de verdad se aplica queda atribuida (D-52, O-3).
            ctx.registro.anotar_aprobador(ctx.config.empresa_id, ficha["id_hilo"], cuenta.id)
            try:
                return mesa.decidir_solicitud(ctx, id_solicitud, decision, ajuste)
            finally:
                ctx.registro.soltar_aprobador(ctx.config.empresa_id, ficha["id_hilo"])  # llego tarde o se interrumpio

        return _con_solicitud(id_solicitud, hacer)

    @app.get("/api/mesa/solicitudes/{id}")
    def borrador(id_solicitud: Id):
        return _con_solicitud(
            id_solicitud, lambda _: mesa.leer_borrador(ctx, id_solicitud) or _error(404, "no_existe")
        )

    @app.get("/api/mesa/solicitudes/{id}/resultado")
    def resultado(id_solicitud: Id):
        return _con_solicitud(
            id_solicitud, lambda _: mesa.leer_resultado(ctx, id_solicitud) or _error(404, "sin_decision")
        )

    @app.post("/api/mesa/solicitudes/{id}/aprobar")
    def aprobar(id_solicitud: Id, cuenta: Quien, cuerpo: EntradaAprobacion | None = None):
        return _decidir(id_solicitud, True, cuenta, cuerpo.model_dump(exclude_none=True) if cuerpo else None)

    @app.post("/api/mesa/solicitudes/{id}/rechazar")
    def rechazar(id_solicitud: Id, cuenta: Quien):
        return _decidir(id_solicitud, False, cuenta)

    # --- Cifras agregadas (solo supervisor: lo decide `_puerta`; SDD 016, FR-55)

    @app.get("/api/supervisor/metricas")
    def ver_metricas():
        return metricas.resumen(ctx)

    # --- Tickets registrados (solo TI: lo decide `_puerta`; spec 008)

    @app.get("/api/mesa/tickets")
    def listar_tickets():
        return tickets.listar(ctx)

    @app.get("/api/mesa/tickets/{folio}")
    def ver_ticket(folio: Folio):
        return tickets.leer(ctx, folio) or _error(404, "no_existe")

    @app.post("/api/mesa/tickets/{folio}/cerrar")
    def cerrar_ticket(folio: Folio, cuerpo: EntradaCierre, cuenta: Quien):
        # Sin candado propio: el cierre es un solo UPDATE condicionado y no toca el grafo.
        try:
            return tickets.cerrar(ctx, folio, cuerpo.solucion, cuenta_id=cuenta.id)
        except tickets.SolucionVacia:
            return _error(422, "entrada_invalida")
        except tickets.TicketNoExiste:
            return _error(404, "no_existe")
        except tickets.TicketYaCerrado:
            return _error(409, "ya_cerrado")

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
