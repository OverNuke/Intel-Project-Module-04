"""Entradas y salidas de los cuatro agentes (FR-8, FR-9, FR-13, FR-18, NFR-36).

El contrato valida solo la FORMA. El significado (area, categoria, escala, tipo de
escalamiento) lo valida el codigo del grafo. Todas las salidas usan `extra="ignore"`:
un campo inventado por el modelo (por ejemplo `prioridad`) se descarta y nada lo lee (P-1).
Este modulo no importa nada del proyecto: solo pydantic y la biblioteca estandar.
"""

import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class ErrorDeModelo(Exception):
    """La salida de un modelo no cumple el contrato. Cuenta como un intento fallido."""


class FallaDeModelo(Exception):
    """Se agotaron los reintentos y el respaldo (P-19). El grafo transfiere."""


class ServicioNoDisponible(Exception):
    """El modelo no se puede usar y reintentar no ayuda: un 4xx (credencial, modelo inexistente...) o una caida de red.

    NO pasa por el grafo: sale de `invoke` y `enviar_mensaje` la convierte en una respuesta estandar. `codigo` es el
    estado HTTP, o None si fue una caida de red.
    """

    def __init__(self, codigo: int | None = None) -> None:
        super().__init__(f"servicio no disponible (codigo {codigo})")
        self.codigo = codigo


class _Base(BaseModel):
    model_config = ConfigDict(extra="ignore")


# --- Piezas compartidas


class Area(_Base):
    codigo: str
    nombre: str
    palabras_clave: list[str] = Field(default_factory=list)


class CategoriaCatalogo(_Base):
    categoria: str
    subcategoria: str
    campos_obligatorios: list[str] = Field(default_factory=list)


# --- Enrutador


class EntradaEnrutador(_Base):
    """Solo texto enmascarado y areas con palabras clave: sin catalogos ni contactos (NFR-36)."""

    texto: str
    areas: list[Area]


class Escalamiento(_Base):
    tipo: str  # libre: lo valida `dominio.riesgo.validar_senal` (FR-47)
    criterio: str | None = None
    evidencia: str = ""


class SalidaEnrutador(_Base):
    ruta: Literal["incidente", "solicitud", "falta_informacion", "fuera_de_alcance"]
    area: str | None = None
    escalamiento: Escalamiento | None = None


# --- Validador


class EntradaValidador(_Base):
    mensajes: list[str]
    catalogo: list[CategoriaCatalogo]


class SalidaValidador(_Base):
    categoria_candidata: str | None = None
    campos: dict[str, str | None] = Field(default_factory=dict)
    faltantes: list[str] = Field(default_factory=list)
    pregunta: str | None = None


# --- Clasificador


class EntradaClasificador(_Base):
    mensajes: list[str]
    campos: dict[str, str | None]
    catalogo: list[CategoriaCatalogo]


class SalidaClasificador(_Base):
    categoria: str
    subcategoria: str
    impacto: str | None = None
    urgencia: str | None = None


# --- Redactor


class EntradaRedactor(_Base):
    categoria: str
    subcategoria: str
    impacto: str | None
    urgencia: str | None
    campos: dict[str, str | None]
    mensajes: list[str]


class SalidaRedactor(_Base):
    # El largo del resumen y las cinco lineas NO son del contrato: los revisa `verificar_formato`.
    resumen: str
    descripcion: str


# --- Interpretar la respuesta cruda de un modelo


def interpretar[M: BaseModel](modelo: type[M], dato: object) -> M:
    """Convierte lo que devolvio un agente (dict, JSON en texto o el propio modelo)."""
    if isinstance(dato, modelo):
        return dato
    try:
        if isinstance(dato, str | bytes):
            dato = json.loads(dato)
        return modelo.model_validate(dato)
    except (ValueError, ValidationError) as causa:  # JSONDecodeError y ValidationError son ValueError
        raise ErrorDeModelo(f"salida invalida para {modelo.__name__}: {causa}") from causa
