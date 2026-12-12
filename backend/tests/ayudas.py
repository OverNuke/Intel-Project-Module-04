"""Ayudas compartidas por las pruebas de la etapa 2 (no son pruebas)."""

from dataclasses import dataclass, field
from types import SimpleNamespace

PRIMITIVOS = {str, int, float, bool, type(None), list, dict}


def tipos_no_primitivos(valor: object, ruta: str = "estado") -> list[str]:
    """Recorre el valor y lista todo lo que NO sea un tipo exacto primitivo.

    `type(x) in PRIMITIVOS` y no `isinstance`: un `StrEnum` es instancia de `str`
    y pasaria una comprobacion con isinstance.
    """
    if type(valor) not in PRIMITIVOS:
        return [f"{ruta}: {type(valor).__name__}"]
    problemas: list[str] = []
    if isinstance(valor, dict):
        for clave, contenido in valor.items():
            if type(clave) is not str:
                problemas.append(f"{ruta}: clave {type(clave).__name__}")
            problemas += tipos_no_primitivos(contenido, f"{ruta}.{clave}")
    elif isinstance(valor, list):
        for i, contenido in enumerate(valor):
            problemas += tipos_no_primitivos(contenido, f"{ruta}[{i}]")
    return problemas


# --- Grafo falso: solo `invoke` y `get_state`, como los usa `aplicacion/`


def estado_vacio():
    return SimpleNamespace(next=(), values={}, tasks=())


def estado_terminado(**values):
    return SimpleNamespace(next=(), values=values, tasks=())


def estado_pausado(tipo: str, texto: str, nodo: str | None = None, **values):
    interrupcion = SimpleNamespace(value={"tipo": tipo, "texto": texto})
    nodo = nodo or ("preguntar" if tipo == "pregunta" else "esperar_aprobacion")
    tarea = SimpleNamespace(name=nodo, interrupts=(interrupcion,))
    return SimpleNamespace(next=(nodo,), values=values, tasks=(tarea,))


def estado_roto(nodo: str = "clasificar", **values):
    """Un nodo que lanzo una excepcion: sigue en `next` pero SIN interrupciones."""
    tarea = SimpleNamespace(name=nodo, interrupts=())
    return SimpleNamespace(next=(nodo,), values=values, tasks=(tarea,))


@dataclass
class GrafoFalso:
    antes: object
    despues: object = None
    invocaciones: list = field(default_factory=list)
    consultas: list = field(default_factory=list)

    def get_state(self, config):
        self.consultas.append(config)
        invocado = bool(self.invocaciones)
        return self.despues if invocado and self.despues is not None else self.antes

    def invoke(self, entrada, config):
        self.invocaciones.append((entrada, config))
        return {}


# --- Banco de pruebas completo: grafo real, SQLite real en tmp_path y agentes simulados


@dataclass
class Armado:
    ctx: object
    db: object
    notificador: object
    festivos: object
    principal: dict
    respaldo: dict
    dormidas: list
    saver: object
    ruta_estado: object
    ruta_mesa: object
    reloj: object
    deps: dict

    def cerrar(self):
        from ariadna.infraestructura.checkpointer import cerrar_checkpointer

        cerrar_checkpointer(self.saver)
        self.db.cerrar()

    def llamadas(self, nombre: str) -> tuple[int, int]:
        return self.principal[nombre].llamadas, self.respaldo[nombre].llamadas

    def total_llamadas(self) -> int:
        return sum(a.llamadas for a in (*self.principal.values(), *self.respaldo.values()))

    def consulta(self, sql: str, *parametros):
        return self.db.conexion.execute(sql, parametros).fetchall()

    def tickets(self):
        return self.consulta("SELECT folio, aprobador, contacto_solicitante FROM tickets")

    def correos(self):
        return self.db.correos_simulados()


AGENTES = ("enrutador", "validador", "clasificador", "redactor")


def armar_contexto(
    ruta, *, guiones=None, respaldos=None, festivos=None, esperas=(0, 0, 0), reloj=None,
    empresa_id="ALFA", fallos_de_envio=0, config=None, sustitutos=None, envolver=None, finge_entrega=True,
):
    """Arma el grafo real. Los agentes sin guion fallan si se les llama (GuionAgotado).

    `envolver(agente)` se aplica a los ocho agentes antes de entregarlos al grafo (p. ej. el traductor
    de errores de modelo). `Armado.principal` y `Armado.respaldo` guardan los simulados SIN envolver,
    para poder contar llamadas.

    `finge_entrega` (spec 012): el notificador simulado dice que sus correos salen a una persona. Es verdadero por
    omision para que las pruebas del grafo que no hablan de entrega sigan viendo «ya avise»; las que si hablan
    de ella lo ponen en falso, que es lo que hace el servicio de verdad.
    """
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from ariadna.agentes.simulados import AgenteSimulado
    from ariadna.aplicacion.contexto import Contexto
    from ariadna.grafo.construir import construir_grafo
    from ariadna.grafo.puertos import Agentes, ConjuntoAgentes
    from ariadna.infraestructura.checkpointer import abrir_checkpointer
    from ariadna.infraestructura.festivos_simulados import FestivosSimulados
    from ariadna.infraestructura.mesa_db import MesaDB
    from ariadna.infraestructura.notificador_simulado import NotificadorSimulado
    from ariadna.infraestructura.reloj import RelojFijo
    from ariadna.infraestructura.semillas import cargar_configuracion

    reloj = reloj or RelojFijo(datetime(2026, 12, 2, 10, 0, tzinfo=ZoneInfo("America/Mexico_City")))
    config = config or cargar_configuracion(empresa_id)
    db = MesaDB(ruta / "mesa.db", reloj=reloj)
    saver = abrir_checkpointer(ruta / "estado.db")
    notificador = NotificadorSimulado(db, reloj, finge_entrega=finge_entrega)
    notificador.fallar_siguientes(fallos_de_envio)
    festivos = festivos or FestivosSimulados([])
    guiones, respaldos = guiones or {}, respaldos or {}
    principal = {n: AgenteSimulado(f"{n}-principal", guiones.get(n, [])) for n in AGENTES}
    principal.update(sustitutos or {})  # p. ej. un AgenteObediente en lugar del simulado
    respaldo = {n: AgenteSimulado(f"{n}-respaldo", respaldos.get(n, [])) for n in AGENTES}
    dormidas: list = []
    envolver = envolver or (lambda agente: agente)
    entregados = (
        Agentes(**{n: envolver(a) for n, a in principal.items()}),
        Agentes(**{n: envolver(a) for n, a in respaldo.items()}),
    )
    deps = {
        "agentes": ConjuntoAgentes(*entregados),
        "notificador": notificador, "festivos": festivos, "registro": db, "config": config,
        "reloj": reloj, "esperas": esperas, "dormir": dormidas.append,
    }
    grafo = construir_grafo(checkpointer=saver, **deps)
    ctx = Contexto(grafo=grafo, registro=db, config=config, reloj=reloj)
    return Armado(ctx, db, notificador, festivos, principal, respaldo, dormidas, saver,
                  ruta / "estado.db", ruta / "mesa.db", reloj, deps)


def enviar(armado, texto, *, id_mensaje="m1", id_hilo="h1", empresa_id="ALFA",
           contacto="persona@alfa.example", canal="chat"):
    from ariadna.aplicacion.enviar_mensaje import enviar_mensaje

    return enviar_mensaje(
        armado.ctx, empresa_id=empresa_id, id_hilo=id_hilo, id_mensaje=id_mensaje,
        canal=canal, texto=texto, contacto=contacto,
    )


# --- Guiones de la VPN completa (T-01), compartidos por las pruebas del grafo

CAMPOS_VPN = {
    "sistema_operativo": "Windows 11",
    "tipo_conexion": "VPN",
    "mensaje_error": "tiempo de espera agotado",
    "desde_cuando": "desde esta mañana",
}
DESCRIPCION_VPN = (
    "Qué ocurre: no conecta a la VPN\nDónde: desde casa\nDesde cuándo: desde esta mañana\n"
    "Impacto: no puede trabajar\nYa intentó: reiniciar el equipo"
)


def guion_vpn(*, campos=None, impacto="Medio", urgencia="Media", faltantes=(), pregunta=None):
    """Salidas de los cuatro agentes para una solicitud de VPN. Una sola llamada a cada uno."""
    return {
        "enrutador": [{"ruta": "incidente", "area": "TI"}],
        "validador": [{
            "categoria_candidata": "Red y VPN",
            "campos": CAMPOS_VPN if campos is None else campos,
            "faltantes": list(faltantes), "pregunta": pregunta,
        }],
        "clasificador": [{
            "categoria": "Red y VPN", "subcategoria": "VPN", "impacto": impacto, "urgencia": urgencia,
        }],
        "redactor": [{
            "resumen": "[Red y VPN] No conecta a la VPN — desde casa", "descripcion": DESCRIPCION_VPN,
        }],
    }


# --- Escaner de marcadores (P-16, criterio 20)


def escanear_base(ruta, marcador: str) -> list[str]:
    """Donde aparece `marcador` en una base SQLite: sus bytes (con -wal y -shm) y cada celda."""
    import sqlite3
    from pathlib import Path

    sitios: list[str] = []
    for sufijo in ("", "-wal", "-shm"):
        archivo = Path(str(ruta) + sufijo)
        if archivo.exists() and marcador.encode("utf-8") in archivo.read_bytes():
            sitios.append(f"bytes:{archivo.name}")
    conexion = sqlite3.connect(ruta)
    try:
        tablas = [f[0] for f in conexion.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
        for tabla in tablas:
            for fila in conexion.execute(f'SELECT * FROM "{tabla}"'):
                celdas = [c.decode("utf-8", "ignore") if isinstance(c, bytes) else str(c) for c in fila]
                if any(marcador in c for c in celdas):
                    sitios.append(f"celda:{Path(ruta).name}:{tabla}")
                    break
    finally:
        conexion.close()
    return sitios


def buscar_marcador(armado, marcador: str) -> list[str]:
    """Todos los lugares donde sobrevive `marcador` tras un recorrido. Vacio = no quedo en ninguno."""
    import sqlite3

    sitios = escanear_base(armado.ruta_estado, marcador) + escanear_base(armado.ruta_mesa, marcador)
    conexion = sqlite3.connect(armado.ruta_estado)
    try:
        hilos = [f[0] for f in conexion.execute("SELECT DISTINCT thread_id FROM checkpoints")]
    finally:
        conexion.close()
    for hilo in hilos:
        cfg = {"configurable": {"thread_id": hilo}}
        if marcador in str(armado.ctx.grafo.get_state(cfg).values):
            sitios.append(f"estado:{hilo}")
        for instantanea in armado.ctx.grafo.get_state_history(cfg):
            if marcador in str(instantanea.values):
                sitios.append(f"historial:{hilo}")
                break
    for rol, grupo in (("principal", armado.principal), ("respaldo", armado.respaldo)):
        for nombre, agente in grupo.items():
            if any(marcador in e for e in agente.entradas):
                sitios.append(f"entradas:{rol}:{nombre}")
    return sitios
