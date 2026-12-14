// Cifras agregadas de «Seguimiento del agente» (SDD 016). Las calcula el backend según `diseno/metricas.md`.
// `porcentaje`, `promedio` y `medianaSegundos` llegan en null con menos de 10 casos.

export type MotivoDeTransferencia =
  | "emergencia"
  | "escalamiento"
  | "preguntas_agotadas"
  | "categoria_sensible"
  | "prioridad_critica"
  | "falla_modelo"
  | "formato_invalido";

export type ResultadoDeAprobacion = "registradas" | "rechazadas" | "vencidas";

export type FuenteDeEscalamiento = "lista" | "enrutador";

export interface Cuota {
  casos: number;
  porcentaje: number | null;
}

export interface Metricas {
  /** Primer mensaje recibido que entra en las cifras; null si todavía no hay ninguno. */
  desde: string | null;
  terminadas: number;
  transferidas: Cuota;
  motivos: Array<Cuota & { motivo: MotivoDeTransferencia }>;
  aprobacion: { casos: number; resultados: Array<Cuota & { resultado: ResultadoDeAprobacion }> };
  preguntas: { casos: number; promedio: number | null };
  escalamientos: Array<{ fuente: FuenteDeEscalamiento; casos: number }>;
  tiempoHastaRegistro: { casos: number; medianaSegundos: number | null };
}

export function formatearDuracion(segundos: number): string {
  if (segundos < 60) return `${segundos} s`;
  const minutos = Math.round(segundos / 60);
  return minutos < 60 ? `${minutos} min` : `${Math.floor(minutos / 60)} h ${minutos % 60} min`;
}
