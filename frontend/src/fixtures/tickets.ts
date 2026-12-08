// Tickets sintéticos del cliente simulado (BR-12): ninguno es de una persona ni de un caso real.
import type { Prioridad, TicketDetalle } from "../domain/index.ts";

const HORA_MS = 3_600_000;

export function ticketsDeEjemplo(ahoraMs: number): TicketDetalle[] {
  const hace = (horas: number) => new Date(ahoraMs - horas * HORA_MS).toISOString();
  const base = (folio: string, resumen: string, categoria: string, prioridad: Prioridad, horas: number): TicketDetalle => ({
    folio, resumen, categoria, prioridad, estado: "nuevo", registradoEn: hace(horas), fechaLimite: hace(horas - 24),
    descripcion: [
      { etiqueta: "Qué ocurre", valor: [resumen] },
      { etiqueta: "Dónde", valor: null },
      { etiqueta: "Desde cuándo", valor: ["Hoy en la mañana"] },
      { etiqueta: "Impacto", valor: ["Afecta a ", { marca: "NOMBRE" }] },
      { etiqueta: "Ya intentó", valor: null },
    ],
  });
  return [
    base("ALFA-TI-2026-000118", "No puedo conectarme a la VPN desde casa", "Red e internet", "Alta", 3),
    base("ALFA-TI-2026-000117", "La impresora del piso 2 no imprime", "Impresión", "Media", 8),
    {
      ...base("ALFA-TI-2026-000115", "El monitor parpadea al encender", "Equipo de cómputo", "Baja", 50),
      estado: "cerrado", cerradoEn: hace(20), solucion: ["Se cambió el cable de video."],
    },
  ];
}
