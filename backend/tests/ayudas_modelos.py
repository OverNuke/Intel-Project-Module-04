"""Modelo de chat falso para probar los agentes reales de Gemini sin red ni llave (no son pruebas).

`ModeloFalso` es un `BaseChatModel` de langchain-core con guion: cada llamada saca el siguiente elemento
(un `AIMessage` o una excepcion que se lanza). Cuenta las llamadas y guarda lo que recibio como texto y las
herramientas y el esquema con que lo enlazaron: asi una prueba puede afirmar "2 llamadas", "este texto no llego".
`GenericFakeChatModel` no sirve para esto: no implementa `bind_tools`.
"""

import json
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.utils.function_calling import convert_to_openai_tool
from pydantic import Field


def respuesta(salida: dict) -> AIMessage:
    """Lo que devolveria Gemini con salida estructurada: el JSON como texto."""
    return AIMessage(content=json.dumps(salida, ensure_ascii=False))


def pide_herramienta(nombre: str, args: dict | None = None, *, id: str = "llamada-1") -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": nombre, "args": args or {}, "id": id, "type": "tool_call"}])


class ModeloFalso(BaseChatModel):
    id_modelo: str = ""
    kwargs_de_construccion: dict = Field(default_factory=dict)
    guion: list = Field(default_factory=list)
    llamadas: int = 0
    recibidos: list = Field(default_factory=list)  # un texto por llamada: todos los mensajes unidos
    herramientas: list = Field(default_factory=list)  # una lista de nombres por llamada
    esquemas: list = Field(default_factory=list)  # el `response_json_schema` de cada llamada (o None)

    @property
    def _llm_type(self) -> str:
        return "modelo-falso"

    def bind_tools(self, tools, **kwargs: Any):  # noqa: ANN001
        nombres = [convert_to_openai_tool(t)["function"]["name"] for t in tools]
        return self.bind(tools=nombres, **kwargs)

    def _generate(self, messages: list[BaseMessage], stop=None, run_manager=None, **kwargs: Any) -> ChatResult:  # noqa: ANN001
        self.llamadas += 1
        self.recibidos.append("\n".join(str(m.content) for m in messages))
        self.herramientas.append(list(kwargs.get("tools") or []))
        self.esquemas.append(kwargs.get("response_json_schema"))
        if self.llamadas > len(self.guion):
            raise AssertionError(f"{self.id_modelo}: llamada {self.llamadas}, el guion tiene {len(self.guion)}")
        elemento = self.guion[self.llamadas - 1]
        if isinstance(elemento, BaseException):
            raise elemento
        return ChatResult(generations=[ChatGeneration(message=elemento)])

    @property
    def todo_lo_recibido(self) -> str:
        return "\n".join(self.recibidos)


class Fabrica:
    """Sustituye a `crear_modelo_gemini`: registra cada modelo que se construye y con que argumentos."""

    def __init__(self) -> None:
        self.creados: list[ModeloFalso] = []

    def __call__(self, id_modelo: str, **kwargs: Any) -> ModeloFalso:
        modelo = ModeloFalso(id_modelo=id_modelo, kwargs_de_construccion=kwargs)
        self.creados.append(modelo)
        return modelo


class CatalogoFalso:
    """El cliente del catalogo (sincrono): cuenta consultas y devuelve lo que se le diga."""

    def __init__(self, filas: list | None = None) -> None:
        self.filas = filas or []
        self.consultas: list[str] = []

    def consultar_catalogo(self, mesa: str = "TI") -> list:
        self.consultas.append(mesa)
        return self.filas
