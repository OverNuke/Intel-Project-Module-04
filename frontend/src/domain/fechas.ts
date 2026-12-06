// Fechas límite en hora de la Ciudad de México (sin horario de verano desde 2022).
// Los tableros escriben la misma fecha de dos maneras:
//   tarjeta:  «Dom 6 dic 2026 · 10:00»
//   mensaje:  «dom 6 dic 2026, 10:00»

const DIAS = ["dom", "lun", "mar", "mié", "jue", "vie", "sáb"] as const;
const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"] as const;
const DIA_EN: Record<string, number> = { Sun: 0, Mon: 1, Tue: 2, Wed: 3, Thu: 4, Fri: 5, Sat: 6 };

export type EstiloFecha = "tarjeta" | "mensaje";

function partes(fecha: Date): Record<string, string> {
  const formato = new Intl.DateTimeFormat("en-US", {
    timeZone: "America/Mexico_City",
    weekday: "short",
    year: "numeric",
    month: "numeric",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  });
  const resultado: Record<string, string> = {};
  for (const p of formato.formatToParts(fecha)) resultado[p.type] = p.value;
  return resultado;
}

export function formatearFechaLimite(iso: string, estilo: EstiloFecha): string {
  const p = partes(new Date(iso));
  const dia = DIAS[DIA_EN[p.weekday ?? ""] ?? 0] ?? "";
  const mes = MESES[Number(p.month) - 1] ?? "";
  const hora = `${p.hour}:${p.minute}`;
  if (estilo === "tarjeta") {
    return `${dia.charAt(0).toUpperCase()}${dia.slice(1)} ${Number(p.day)} ${mes} ${p.year} · ${hora}`;
  }
  return `${dia} ${Number(p.day)} ${mes} ${p.year}, ${hora}`;
}

/** «10:42» en hora de la Ciudad de México. */
export function horaDeLaCiudad(ms: number): string {
  const p = partes(new Date(ms));
  return `${p.hour}:${p.minute}`;
}
