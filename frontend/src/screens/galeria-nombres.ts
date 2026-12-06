// Nombres de las secciones de la galería de componentes (`/dev/galeria`, solo en desarrollo).
// Viven aparte para que las pruebas generen un caso de axe por componente sin cargar la pantalla.
export const NOMBRES_DE_COMPONENTES = [
  "tooltip", "boton", "pastilla", "sla", "chip", "etiqueta-asistente", "tarjeta", "fila-datos", "campo", "mensaje",
  "aviso-fijo", "opciones-respuesta", "tarjeta-estado", "estado-vacio", "alerta", "banda-tareas", "campo-de-mensaje",
  "ventana-modal", "borrador", "tabla-solicitudes", "resultado-de-la-decision", "iconos",
] as const;
