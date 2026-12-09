// Color y texto del SLA («Vence en»). Regla del encargo (§7):
// error si queda menos de 1 h o ya venció; advertencia si queda menos de 4 h; neutro en el resto.
// El tablero usa la clase `tone-muted` para «el resto» (preguntas abiertas del frontend, Q-19; fuera del repo).
// Es solo presentación: el plazo lo calcula el backend, el frontend no lo decide.

export const MINUTO_MS = 60_000;
export const HORA_MS = 60 * MINUTO_MS;

export type TonoSla = "error" | "warning" | "muted";

export interface EstadoSla {
  tono: TonoSla;
  /** Texto visible, p. ej. «Vence en 2 h 10 min». */
  texto: string;
  /** Texto solo para lector de pantalla: «(urgente)», «(atención)» o vacío. */
  aviso: string;
}

/** «52 min», «2 h 10 min», «17 h». Redondea hacia arriba para no bajar un minuto a los pocos segundos. */
export function textoRestante(restanteMs: number): string {
  const minutos = Math.max(0, Math.ceil(restanteMs / MINUTO_MS));
  const horas = Math.floor(minutos / 60);
  const resto = minutos % 60;
  if (horas === 0) return `${resto} min`;
  if (resto === 0) return `${horas} h`;
  return `${horas} h ${resto} min`;
}

export function estadoSla(restanteMs: number): EstadoSla {
  if (restanteMs <= 0) return { tono: "error", texto: "Venció", aviso: " (urgente)" };
  const texto = `Vence en ${textoRestante(restanteMs)}`;
  if (restanteMs < HORA_MS) return { tono: "error", texto, aviso: " (urgente)" };
  if (restanteMs < 4 * HORA_MS) return { tono: "warning", texto, aviso: " (atención)" };
  return { tono: "muted", texto, aviso: "" };
}
