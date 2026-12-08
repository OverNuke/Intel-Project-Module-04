// Ticket ya registrado (spec 008). El folio, la prioridad y el estado vienen del backend; el frontend no los calcula.
// Solo hay dos estados: nuevo y cerrado. El cierre es definitivo.
import type { CampoDescripcion, Fragmento } from "./borrador.ts";
import type { Prioridad } from "./solicitud.ts";

export type EstadoDeTicket = "nuevo" | "cerrado";

export interface TicketResumen {
  folio: string;
  resumen: string;
  categoria: string;
  prioridad: Prioridad;
  estado: EstadoDeTicket;
  registradoEn: string;
}

export interface TicketDetalle extends TicketResumen {
  descripcion: CampoDescripcion[];
  fechaLimite: string | null;
  /** Solo en un ticket cerrado. */
  cerradoEn?: string;
  /** Ya enmascarada por el backend (BR-9). */
  solucion?: Fragmento[];
}

export type ResultadoDeCierre = { tipo: "cerrado"; ticket: TicketDetalle } | { tipo: "ya_cerrado" } | { tipo: "solucion_invalida" };

/** Largo máximo de la solución (el mismo que valida la API). */
export const SOLUCION_MAXIMA = 1000;

/** Que diga algo: al menos tres letras, la misma regla que aplica el filtro del backend. */
export const solucionDiceAlgo = (texto: string): boolean => (texto.match(/\p{L}/gu)?.length ?? 0) >= 3;
