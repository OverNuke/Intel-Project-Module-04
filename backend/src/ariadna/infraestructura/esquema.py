"""Esquema de mesa.db (negocio). El checkpointer vive aparte, en estado.db (decision 1 del plan).

Fechas como texto ISO con zona. Solo datos sinteticos (BR-12).
"""

# Columnas de `registro_solicitudes.csv` (FR-30); `medicion` las guarda tal cual.
COLUMNAS_MEDICION = (
    "empresa_id", "id_mensaje", "id_hilo", "canal", "mesa", "nivel_area", "ruta",
    "categoria_sugerida", "categoria_final", "modo_registro", "decision_aprobacion",
    "motivo_rechazo_o_transferencia", "reasignaciones", "preguntas_seguimiento",
    "escalamiento_criterio", "escalamiento_fuente", "recibido_en", "registrado_en",
)

# Columnas de `tickets` que puede traer el diccionario de `registrar_ticket`.
# `folio` y `contacto_solicitante` NO estan: el folio se toma dentro de la transaccion y
# el contacto se lee de `contactos`, nunca de los parametros (FR-19, D-52).
COLUMNAS_TICKET = (
    "empresa_id", "mesa", "tipo", "resumen", "descripcion", "categoria", "subcategoria",
    "impacto", "urgencia", "prioridad", "sla_horas", "fecha_limite_sla", "nota_sla", "estado",
    "canal", "id_hilo", "id_mensaje", "modo_registro", "politica_aplicada", "aprobador",
    "aprobado_en", "recibido_en", "registrado_en",
)

# Columnas que se agregaron despues (spec 006; `aprobador_cuenta_id` es de la spec 007: la cuenta que decidio, nunca su
# correo; las de `tickets` son del cierre, spec 008). Una base ya creada no se rehace: se le agrega solo lo que falte.
# Las bases nuevas pasan por el mismo camino, asi hay una sola fuente de estas columnas.
COLUMNAS_NUEVAS = {
    "mensajes_recibidos": ("texto_enmascarado", "resultado", "hilo_origen"),  # spec 015: de que falla salio
    "aprobaciones": ("id_solicitud", "referencia", "resumen", "categoria", "prioridad", "aprobador_cuenta_id"),
    "tickets": ("cerrado_en", "cerrado_por_cuenta_id", "solucion"),
    "avisos_enviados": ("entregado",),  # spec 012: '1' si el aviso salio a una persona; NULL = no entregado
}

DDL = """
CREATE TABLE IF NOT EXISTS mensajes_recibidos (
    empresa_id TEXT NOT NULL, id_mensaje TEXT NOT NULL,
    id_hilo TEXT NOT NULL, recibido_en TEXT, respuesta TEXT,
    PRIMARY KEY (empresa_id, id_mensaje)
);
CREATE TABLE IF NOT EXISTS contactos (
    empresa_id TEXT NOT NULL, id_hilo TEXT NOT NULL, contacto TEXT NOT NULL,
    PRIMARY KEY (empresa_id, id_hilo)
);
CREATE TABLE IF NOT EXISTS folios (
    empresa_id TEXT NOT NULL, mesa TEXT NOT NULL, anio INTEGER NOT NULL,
    ultimo_consecutivo INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (empresa_id, mesa, anio)
);
CREATE TABLE IF NOT EXISTS tickets (
    folio TEXT PRIMARY KEY,
    empresa_id TEXT NOT NULL, mesa TEXT NOT NULL,
    tipo TEXT, resumen TEXT, descripcion TEXT, categoria TEXT, subcategoria TEXT,
    impacto TEXT, urgencia TEXT, prioridad TEXT, sla_horas REAL,
    fecha_limite_sla TEXT, nota_sla TEXT, estado TEXT, canal TEXT,
    id_hilo TEXT NOT NULL, id_mensaje TEXT NOT NULL,
    contacto_solicitante TEXT, modo_registro TEXT, politica_aplicada TEXT,
    aprobador TEXT, aprobado_en TEXT, recibido_en TEXT, registrado_en TEXT,
    UNIQUE (empresa_id, id_mensaje)
);
CREATE TABLE IF NOT EXISTS aprobaciones (
    empresa_id TEXT NOT NULL, id_hilo TEXT NOT NULL,
    estado TEXT NOT NULL DEFAULT 'pendiente',
    solicitada_en TEXT, vence_en TEXT, decidida_en TEXT, aprobador_rol TEXT,
    PRIMARY KEY (empresa_id, id_hilo)
);
CREATE TABLE IF NOT EXISTS avisos_enviados (
    empresa_id TEXT NOT NULL, id_hilo TEXT NOT NULL, tipo TEXT NOT NULL,
    PRIMARY KEY (empresa_id, id_hilo, tipo)
);
CREATE TABLE IF NOT EXISTS correos_simulados (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tipo TEXT, empresa_id TEXT, id_hilo TEXT, destinatario TEXT,
    asunto TEXT, cuerpo TEXT, enviado_en TEXT
);
CREATE TABLE IF NOT EXISTS activaciones (
    empresa_id TEXT NOT NULL, id_hilo TEXT NOT NULL,
    criterio_id TEXT NOT NULL DEFAULT '', fuente TEXT NOT NULL,
    tipo TEXT NOT NULL, evidencia TEXT NOT NULL,
    PRIMARY KEY (empresa_id, id_hilo, criterio_id, fuente)
);
CREATE TABLE IF NOT EXISTS medicion (
    empresa_id TEXT NOT NULL, id_mensaje TEXT, id_hilo TEXT NOT NULL,
    canal TEXT, mesa TEXT, nivel_area TEXT, ruta TEXT, categoria_sugerida TEXT,
    categoria_final TEXT, modo_registro TEXT, decision_aprobacion TEXT,
    motivo_rechazo_o_transferencia TEXT, reasignaciones TEXT,
    preguntas_seguimiento INTEGER, escalamiento_criterio TEXT, escalamiento_fuente TEXT,
    recibido_en TEXT, registrado_en TEXT,
    PRIMARY KEY (empresa_id, id_hilo)
);
CREATE TABLE IF NOT EXISTS auditoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    empresa_id TEXT, id_hilo TEXT, veredicto TEXT NOT NULL, motivo TEXT, hora TEXT
);
CREATE TABLE IF NOT EXISTS referencias (
    empresa_id TEXT PRIMARY KEY, ultimo INTEGER NOT NULL
);
"""
