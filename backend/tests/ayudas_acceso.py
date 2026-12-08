"""Ayudas de las pruebas de acceso (spec 007). No son pruebas.

Las claves y los correos son sinteticos (BR-12). El costo de `scrypt` es el minimo: aqui no se prueba la dureza
del hash, solo que se use y que se verifique con los parametros guardados.
"""

import threading
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from ariadna.agentes.simulados import AgenteDeDiagnostico
from ariadna.api.app import construir_app
from ariadna.aplicacion.acceso import Acceso, ParametrosScrypt, sembrar_cuentas
from ariadna.infraestructura.acceso_db import AccesoDB
from ariadna.infraestructura.reloj import RelojFijo

from ayudas import AGENTES, armar_contexto, guion_vpn

CLAVES = {
    "usuario": "clave-usuario-sintetica-01",
    "ti": "clave-ti-sintetica-000001",
    "supervisor": "clave-supervisor-sintetica1",
}
CORREOS = {
    "usuario": "ana.ruiz@alfa.example",
    "ti": "luis.herrera@alfa.example",
    "supervisor": "sara.molina@alfa.example",
}
NOMBRES = {"usuario": "Ana Ruiz", "ti": "Luis Herrera", "supervisor": "Sara Molina"}
COSTO_DE_PRUEBA = ParametrosScrypt(n=16, r=1, p=1)
INICIO = datetime(2026, 12, 7, 9, 0, tzinfo=ZoneInfo("America/Mexico_City"))
COOKIE = "ariadna_sesion"
SOLICITUDES = "/api/mesa/solicitudes"


def acceso_de(reloj=None, *, empresa_id="ALFA", ruta=":memory:") -> Acceso:
    """Un `Acceso` con las tres cuentas sinteticas ya sembradas. Su reloj es propio: el del dominio avanza 24 horas
    en varias pruebas y eso no debe vencer la sesion."""
    acceso = Acceso(AccesoDB(ruta), reloj=reloj or RelojFijo(INICIO), costo=COSTO_DE_PRUEBA)
    sembrar_cuentas(acceso, CLAVES, empresa_id=empresa_id)
    return acceso


def credenciales(rol: str, clave: str | None = None) -> dict[str, str]:
    return {"correo": CORREOS[rol], "clave": clave or CLAVES[rol]}


def entrar(cliente, rol: str = "ti", clave: str | None = None):
    return cliente.post("/api/sesion", json=credenciales(rol, clave))


class Montaje:
    """El banco completo (grafo real, agentes con guion) con la API y las cuentas sembradas.

    `cliente(rol)` abre otro cliente sobre la MISMA app, con su propio jar de cookies; con `rol` ya entro.
    """

    def __init__(self, carpeta, *, guiones=None, sustitutos=None, empresa_id="ALFA", reloj_de_acceso=None, **opciones):
        if sustitutos is None and guiones is None:
            guiones = {nombre: guion * 4 for nombre, guion in guion_vpn().items()}
        self.banco = armar_contexto(carpeta, guiones=guiones, sustitutos=sustitutos)
        self.reloj = reloj_de_acceso or RelojFijo(INICIO)  # el de las sesiones; `banco.reloj` es el del dominio
        self.acceso = acceso_de(self.reloj, empresa_id=empresa_id)
        self.app = construir_app(self.banco.ctx, acceso=self.acceso, agentes="simulados", **opciones)
        self._abiertos: list[TestClient] = []

    def cliente(self, rol: str | None = None, *, base_url: str = "http://testserver") -> TestClient:
        cliente = TestClient(self.app, base_url=base_url)
        cliente.__enter__()
        self._abiertos.append(cliente)
        if rol:
            assert entrar(cliente, rol).status_code == 200
        return cliente

    def cuenta_id(self, rol: str) -> str:
        return self.acceso.db.conexion.execute(
            "SELECT id FROM cuentas WHERE correo = ?", (CORREOS[rol],)
        ).fetchone()[0]

    def cerrar(self):
        for cliente in self._abiertos:
            cliente.__exit__(None, None, None)
        self.banco.cerrar()
        self.acceso.db.cerrar()


class Doble:
    """Agente seguro entre hilos que cuenta llamadas y puede esperar antes de responder."""

    def __init__(self, nombre, antes=None):
        self._real = AgenteDeDiagnostico(nombre)
        self._candado = threading.Lock()
        self.antes = antes
        self.llamadas = 0

    def __call__(self, entrada):
        with self._candado:
            self.llamadas += 1
        if self.antes:
            self.antes(entrada)
        return self._real(entrada)


def montaje_con_dobles(carpeta, **opciones) -> Montaje:
    dobles = {nombre: Doble(nombre) for nombre in AGENTES}
    montaje = Montaje(carpeta, sustitutos=dobles, **opciones)
    montaje.dobles = dobles
    return montaje


class Segundos:
    """Reloj de intentos fallidos (segundos monotonicos) que avanza a mano."""

    def __init__(self):
        self.ahora = 1000.0

    def __call__(self):
        return self.ahora

    def avanzar(self, segundos):
        self.ahora += segundos


def esperar(condicion, limite=10.0):
    fin = time.monotonic() + limite
    while not condicion():
        assert time.monotonic() < fin, "no ocurrio a tiempo"
        time.sleep(0.01)
