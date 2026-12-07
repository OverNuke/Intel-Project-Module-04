"""H2 (ODD agentes-gemini): ¿Gemini acepta `bind_tools` y `response_json_schema` en la MISMA llamada?

Script de un solo uso. Hace UNA corrida real del Clasificador con una entrada sintética y su catálogo, y gasta
1 llamada del modelo PRINCIPAL (2 si el modelo usa `consultar_catalogo`). No toca `agentes_gemini.py`.

    cd backend && PYTHONUTF8=1 uv run --env-file .env python ../diseno/evidencia/h2_clasificador_herramienta_y_esquema.py

Imprime solo: cuántas llamadas hizo el modelo, si usó la herramienta, la salida (sintética) o, si falla, la clase y el
código HTTP de cada eslabón de la cadena. Nunca imprime texto de excepciones (pueden citar URLs) ni llaves.
"""

import os

from langchain_core.callbacks import BaseCallbackHandler

from ariadna.agentes.contratos import CategoriaCatalogo, EntradaClasificador
from ariadna.infraestructura.agentes_gemini import construir_agentes, crear_modelo_gemini


class ContadorDeLlamadas(BaseCallbackHandler):
    """Cuenta cada llamada que sale hacia el modelo y si la respuesta pidió una herramienta."""

    def __init__(self) -> None:
        self.llamadas = 0
        self.pidio_herramienta: list[bool] = []

    def on_chat_model_start(self, serialized, messages, **kwargs) -> None:  # noqa: ANN001, ANN003
        self.llamadas += 1

    def on_llm_end(self, response, **kwargs) -> None:  # noqa: ANN001, ANN003
        mensaje = response.generations[0][0].message
        self.pidio_herramienta.append(bool(getattr(mensaje, "tool_calls", None)))


class CatalogoSintetico:
    """Catálogo en memoria. Registra cada consulta que hace el Clasificador."""

    def __init__(self, filas: list[CategoriaCatalogo]) -> None:
        self.filas = filas
        self.consultas: list[str] = []

    def consultar_catalogo(self, mesa: str = "TI") -> list[CategoriaCatalogo]:
        self.consultas.append(mesa)
        return self.filas


FILAS = [
    CategoriaCatalogo(categoria="Redes", subcategoria="VPN", campos_obligatorios=["tipo_conexion", "dispositivo"]),
    CategoriaCatalogo(categoria="Correo", subcategoria="Buzon lleno", campos_obligatorios=["cuenta"]),
    CategoriaCatalogo(categoria="Hardware", subcategoria="Impresora", campos_obligatorios=["ubicacion"]),
]

ENTRADA = EntradaClasificador(
    mensajes=["No puedo conectarme a la VPN desde casa desde ayer."],
    campos={"tipo_conexion": "cliente VPN", "dispositivo": "laptop de la empresa"},
    catalogo=FILAS,
)


def _eslabones(exc: BaseException):
    visto: set[int] = set()
    while exc is not None and id(exc) not in visto and len(visto) < 8:
        visto.add(id(exc))
        yield exc
        exc = exc.__cause__ or exc.__context__


def main() -> int:
    contador = ContadorDeLlamadas()

    def crear(id_modelo: str, **kwargs):  # noqa: ANN003, ANN202
        modelo = crear_modelo_gemini(id_modelo, **kwargs)
        modelo.callbacks = [contador]
        return modelo

    catalogo = CatalogoSintetico(FILAS)
    principal = os.environ["ARIADNA_MODELO_PRINCIPAL"]
    conjunto = construir_agentes(
        modelo_principal=principal, modelo_redactor=principal, modelo_respaldo=principal,
        catalogo=catalogo, crear_modelo=crear,
    )
    clasificador = conjunto.principal.clasificador.sin_traducir  # sin traducir: se quiere ver el error crudo
    print(f"modelo principal: {principal}")
    try:
        salida = clasificador(ENTRADA)
    except Exception as exc:  # noqa: BLE001
        print("RESULTADO: FALLO")
        for n, eslabon in enumerate(_eslabones(exc)):
            datos = {k: getattr(eslabon, k) for k in ("code", "status") if isinstance(getattr(eslabon, k, None), (int, str))}
            print(f"  eslabon {n}: {type(eslabon).__module__}.{type(eslabon).__name__} {datos}")
        print(f"llamadas al modelo: {contador.llamadas}; consultas al catalogo: {len(catalogo.consultas)}")
        return 1
    print("RESULTADO: Gemini ACEPTO herramienta y esquema en la misma llamada")
    print(f"llamadas al modelo: {contador.llamadas}")
    print(f"respuesta de cada llamada pidio herramienta: {contador.pidio_herramienta}")
    print(f"consultas a consultar_catalogo: {len(catalogo.consultas)} {catalogo.consultas}")
    print(f"salida: {salida.model_dump()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
