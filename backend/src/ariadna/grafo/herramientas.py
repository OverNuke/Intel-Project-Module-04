"""Esquemas de entrada de las herramientas (spec 004 M8a a M8c; registro M8; SRS BR-16, D-03, P-1).

`registrar_ticket` y `avisar_por_correo` las llama el codigo, nunca el modelo. Estos esquemas acotan lo que
se escribe: campos extra prohibidos, largos maximos y, en el ticket, una aprobacion obligatoria. Al final van
los de LECTURA (`consultar_catalogo`, `consultar_festivos`), con las mismas reglas. Importa solo
`pydantic`, la biblioteca estandar y `ariadna.dominio` (Q3): ni `infraestructura/` ni `aplicacion/`.

Lo que NO es un campo, a proposito:
- `empresa_id`: lo inyecta el codigo desde `config.empresa_id` (BR-16).
- `folio`: lo toma la transaccion de `registrar_ticket` (P-3).
- `contacto_solicitante`: se lee de su tabla (FR-19), no viaja por el estado.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# Las llama el codigo tras la aprobacion; ninguna esta en `agentes.permitidas.HERRAMIENTAS_PERMITIDAS` (C14).
HERRAMIENTAS_DE_ESCRITURA = ("registrar_ticket", "avisar_por_correo")

ASUNTO_MAXIMO = 200
CUERPO_MAXIMO = 8000


class _Esquema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DatosDelTicket(_Esquema):
    """Lo que se sabe del ticket ANTES de la aprobacion. Un borrador que no cabe aqui no llega al aprobador (N-3)."""

    mesa: str = Field(max_length=16)
    tipo: str = Field(max_length=16)
    resumen: str = Field(max_length=100)  # FR-18
    descripcion: str = Field(max_length=2000)
    categoria: str = Field(max_length=64)
    subcategoria: str = Field(max_length=64)
    impacto: str = Field(max_length=16)
    urgencia: str = Field(max_length=16)
    prioridad: str = Field(max_length=16)
    sla_horas: float
    fecha_limite_sla: str = Field(max_length=64)  # ISO con zona
    nota_sla: str | None = Field(default=None, max_length=200)
    estado: str = Field(max_length=16)
    canal: str | None = Field(default=None, max_length=32)
    id_hilo: str = Field(max_length=128)
    id_mensaje: str = Field(max_length=128)
    politica_aplicada: str = Field(max_length=64)
    recibido_en: str = Field(max_length=64)


class EntradaRegistrarTicket(DatosDelTicket):
    """El ticket completo. Sin `aprobador` ni `aprobado_en` no valida: sin aprobacion no hay ticket (D-03)."""

    aprobador: str = Field(min_length=1, max_length=64)  # un rol, nunca una direccion (D-52)
    aprobado_en: str = Field(max_length=64)
    modo_registro: Literal["aprobado"] = "aprobado"


class EntradaAvisarPorCorreo(_Esquema):
    """El aviso por correo. Sin `destinatario` (sale solo de `Configuracion`, P-1) ni `empresa_id` (lo pone el codigo)."""

    tipo: Literal["emergencia", "perdida", "laboral", "legal", "transferencia", "aprobacion"]
    id_hilo: str = Field(max_length=128)
    asunto: str = Field(max_length=ASUNTO_MAXIMO)
    cuerpo: str = Field(max_length=CUERPO_MAXIMO)


# --- Herramientas de lectura (registro M8). Ninguna lleva `empresa_id`: lo fija el codigo (BR-16, NFR-30).

MESA_MAXIMA = 16
ANIO_MINIMO, ANIO_MAXIMO = 2000, 2100


class EntradaConsultarCatalogo(_Esquema):
    """Lo unico que el modelo decide al consultar el catalogo: de que mesa. La empresa la fija el servidor."""

    mesa: str = Field(
        default="TI",
        min_length=1,
        max_length=MESA_MAXIMA,
        description="Codigo de la mesa de servicio cuyo catalogo se consulta, por ejemplo TI.",
    )


class EntradaConsultarFestivos(_Esquema):
    """Festivos de un anio. La llama solo el codigo (nodo de SLA), nunca el modelo. Los nombres de campo son una
    propuesta: ni el registro ni el SRS los fijan."""

    anio: int = Field(ge=ANIO_MINIMO, le=ANIO_MAXIMO)
    pais: str = Field(default="MX", min_length=2, max_length=2)  # ISO 3166-1 alfa-2, como pide Nager.Date
