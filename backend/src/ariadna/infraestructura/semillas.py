"""Lee `backend/datos/*.csv` y arma la `Configuracion` de UNA empresa (BR-16, FR-40)."""

import csv
from pathlib import Path

from ariadna.agentes.contratos import Area
from ariadna.dominio.completitud import MAX_PREGUNTAS_MINIMO, MAX_PREGUNTAS_TECHO
from ariadna.dominio.riesgo import TipoRiesgo, criterio_desde_fila, validar_criterios
from ariadna.dominio.sla import calendario_desde_fila
from ariadna.grafo.puertos import Configuracion

DATOS = Path(__file__).resolve().parents[3] / "datos"
_MESA = "TI"
_TIPOS_CON_CONTACTO = (TipoRiesgo.PERDIDA, TipoRiesgo.LABORAL, TipoRiesgo.LEGAL)


def _leer(datos: Path, nombre: str) -> list[dict[str, str]]:
    with (datos / nombre).open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo))


def _de_la_empresa(filas: list[dict[str, str]], empresa_id: str) -> list[dict[str, str]]:
    return [f for f in filas if f["empresa_id"] == empresa_id]


def _max_preguntas(empresa_id: str, texto: str | None) -> int:
    """BR-14(b): siempre hay un tope. Un valor ausente, no entero o fuera del rango es un error de datos."""
    try:
        valor = int(texto)  # type: ignore[arg-type]  # None y "" caen en el except
    except (TypeError, ValueError):
        valor = None
    if valor is None or not MAX_PREGUNTAS_MINIMO <= valor <= MAX_PREGUNTAS_TECHO:
        raise ValueError(
            f"max_preguntas de la empresa {empresa_id!r} debe ser un entero de "
            f"{MAX_PREGUNTAS_MINIMO} a {MAX_PREGUNTAS_TECHO}, no {texto!r}"
        )
    return valor


def cargar_configuracion(empresa_id: str, *, datos: Path = DATOS) -> Configuracion:
    empresa = next((f for f in _leer(datos, "empresas.csv") if f["empresa_id"] == empresa_id), None)
    if empresa is None:
        raise ValueError(f"empresa desconocida: {empresa_id!r}")

    def filas(nombre: str) -> list[dict[str, str]]:
        return _de_la_empresa(_leer(datos, nombre), empresa_id)

    criterios = tuple(criterio_desde_fila(f) for f in filas("politica_escalamiento.csv"))
    validar_criterios(criterios)

    mesas = filas("mesas.csv")
    mesa_ti = next((m for m in mesas if m["mesa_codigo"] == _MESA), None)
    calendario = next((f for f in filas("calendarios.csv") if f["mesa"] == _MESA), None)
    if mesa_ti is None or calendario is None:
        raise ValueError(f"la empresa {empresa_id!r} no tiene mesa o calendario de {_MESA}")

    # Un contacto por tipo, el primero que aparezca con valor. Emergencia no tiene: usa el de TI.
    contactos: dict[TipoRiesgo, str] = {}
    for criterio in criterios:
        if criterio.tipo in _TIPOS_CON_CONTACTO and criterio.contacto_destino:
            contactos.setdefault(criterio.tipo, criterio.contacto_destino)

    return Configuracion(
        empresa_id=empresa_id,
        mesa=_MESA,
        criterios=criterios,
        catalogo_ti=tuple(f for f in filas("catalogo_servicios.csv") if f["mesa"] == _MESA),
        matriz=tuple(filas("matriz_prioridad.csv")),
        calendario=calendario_desde_fila(calendario),
        politica=tuple(filas("politica_autonomia_v1.csv")),
        contacto_ti=mesa_ti["contacto"],
        contactos_por_tipo=contactos,
        numero_emergencias=empresa["numero_emergencias"],
        numero_interno=empresa["numero_interno"],
        aprobador_rol=f"agente_mesa_{_MESA.lower()}",
        max_preguntas=_max_preguntas(empresa_id, empresa.get("max_preguntas")),
        areas=tuple(
            Area(
                codigo=m["mesa_codigo"],
                nombre=m["nombre"],
                palabras_clave=[p for p in m["palabras_clave"].split("|") if p],
            )
            for m in mesas
        ),
    )
