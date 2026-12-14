// Decisión de la mesa: Aprobar o Rechazar son las únicas decisiones. No hay motivo de rechazo.
// Cerrar la ventana no decide nada.
export type Decision = "aprobar" | "rechazar";

/** What TI sets when approving a manually filled draft (SDD 015). */
export interface Ajuste {
  impacto: string;
  urgencia: string;
  categoria?: string;
  subcategoria?: string;
}
