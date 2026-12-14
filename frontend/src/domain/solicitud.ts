// Solicitud: una fila de «Solicitudes por aprobar» (A1). El frontend nunca calcula ni cambia la
// prioridad ni el plazo: vienen del backend (BR-3, BR-5). Los valores de ejemplo viven en `fixtures/`.

export const PRIORIDADES = ["Crítica", "Alta", "Media", "Baja"] as const;
export type Prioridad = (typeof PRIORIDADES)[number];

export interface Solicitud {
  /** Identificador de la ruta: `/mesa/solicitudes/:id`. Hoy coincide con la referencia provisional. */
  id: string;
  /** Referencia provisional (PROV-0039). No es un folio: el folio nace solo al aprobar (BR-11). */
  referencia: string;
  resumen: string;
  categoria: string;
  /** `null` on a manually filled draft: TI has not set it yet (SDD 015). */
  prioridad: Prioridad | null;
  /** Momento en que vence el plazo de 24 h para decidir (ISO 8601). */
  venceEn: string;
}
