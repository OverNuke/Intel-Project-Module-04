"""Puertos del grafo (P-20): lo que `grafo/` necesita del mundo exterior.

`grafo/` nunca importa `infraestructura/`: `construir_grafo` recibe estas piezas ya hechas.
Un `Protocol` es una interfaz estructural: una clase lo cumple si tiene los metodos,
sin declarar `implements`.
"""

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol

from ariadna.agentes.contratos import Area
from ariadna.dominio.riesgo import Activacion, Criterio, TipoRiesgo
from ariadna.dominio.sla import Calendario

Agente = Callable[[object], object]


class ErrorDeEnvio(Exception):
    """El notificador no pudo entregar el correo. El envio NO cuenta como hecho (P-8)."""


@dataclass(frozen=True)
class Agentes:
    enrutador: Agente
    validador: Agente
    clasificador: Agente
    redactor: Agente


@dataclass(frozen=True)
class ConjuntoAgentes:
    """FR-27: primero el modelo principal; si agota los reintentos, el respaldo."""

    principal: Agentes
    respaldo: Agentes


@dataclass(frozen=True)
class Correo:
    tipo: str
    empresa_id: str
    id_hilo: str
    destinatario: str
    asunto: str
    cuerpo: str


@dataclass(frozen=True)
class ResultadoRegistro:
    folio: str
    creado: bool  # False: el mismo id_mensaje ya tenia ticket (BR-7)


@dataclass(frozen=True)
class Configuracion:
    """Datos de UNA empresa (BR-16). Inmutable; el contacto del solicitante no esta aqui."""

    empresa_id: str
    mesa: str
    criterios: tuple[Criterio, ...]
    catalogo_ti: tuple[Mapping[str, str], ...]
    matriz: tuple[Mapping[str, str], ...]
    calendario: Calendario
    politica: tuple[Mapping[str, str], ...]  # politica_autonomia_v1
    contacto_ti: str
    contactos_por_tipo: Mapping[TipoRiesgo, str]
    numero_emergencias: str
    numero_interno: str
    aprobador_rol: str  # D-52: un rol, nunca una direccion
    areas: tuple[Area, ...]
    max_preguntas: int  # BR-14(b): tope de preguntas de seguimiento de esta empresa (1 a 15; spec 005)


class Notificador(Protocol):
    def enviar(self, correo: Correo) -> None:
        """Lanza `ErrorDeEnvio` si no pudo entregarlo."""

    def entrega_a_personas(self, correo: Correo) -> bool:
        """`True` solo si este correo sale a una persona fuera del sistema (spec 012). Registrarlo no es entregarlo."""


class Festivos(Protocol):
    def consultar(self, anio: int) -> Collection[date]:
        """Lanza una excepcion si falla: el grafo anota "SLA calculado sin festivos" (FR-16)."""


class Reloj(Protocol):
    def ahora(self) -> datetime:
        """Siempre con zona horaria."""


class Registro(Protocol):
    def registrar_ticket(self, ticket: Mapping[str, object]) -> ResultadoRegistro: ...
    def aviso_enviado(self, empresa_id: str, id_hilo: str, tipo: str) -> bool: ...
    def marcar_aviso(self, empresa_id: str, id_hilo: str, tipo: str, entregado: bool = False) -> None: ...
    def aviso_entregado(self, empresa_id: str, id_hilo: str, tipo: str) -> bool: ...
    def leer_contacto(self, empresa_id: str, id_hilo: str) -> str: ...
    def guardar_activaciones(
        self, empresa_id: str, id_hilo: str, activaciones: Sequence[Activacion]
    ) -> None: ...
    def abrir_aprobacion(
        self, empresa_id: str, id_hilo: str, solicitada_en: str, vence_en: str
    ) -> str:
        """Abre la aprobacion (repetirla es inocua) y devuelve el `vence_en` GUARDADO (spec 004 N-1)."""
        ...
    def describir_aprobacion(
        self, empresa_id: str, id_hilo: str, *, resumen: str, categoria: str, prioridad: str | None
    ) -> None:
        """Lo que la mesa ve en su lista (spec 006). Sale del estado, ya enmascarado (BR-9)."""
        ...
    def cerrar_aprobacion(
        self, empresa_id: str, id_hilo: str, estado: str, decidida_en: str, aprobador_rol: str | None
    ) -> None: ...
    def medir(self, fila: Mapping[str, object], *, conservar_solicitud: bool = False) -> None: ...
    def auditar(
        self, empresa_id: str, id_hilo: str, veredicto: str, motivo: str, hora: str
    ) -> None: ...
