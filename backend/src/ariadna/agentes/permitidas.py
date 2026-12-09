"""Lista permitida de herramientas del modelo (spec 004 C14; documento de gobernanza, seccion 5, fuera del repo).

Cada agente con modelo recibe SOLO las herramientas de esta lista. Hoy ninguna esta enlazada a un modelo:
`consultar_catalogo` se enlaza en la etapa 3 y solo la lleva el Clasificador. Las herramientas de escritura
(las que lista `grafo/herramientas.py`) las llama el codigo tras la aprobacion y NUNCA aparecen aqui.
Este modulo no importa `grafo/`: el lado del modelo no puede referirse a los esquemas de escritura.
"""

HERRAMIENTAS_PERMITIDAS: dict[str, tuple[str, ...]] = {
    "enrutador": (),
    "validador": (),
    "clasificador": ("consultar_catalogo",),
    "redactor": (),
}
