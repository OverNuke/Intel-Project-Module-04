// Weekly change of a metric, read from the series itself (SDD 016). «Mejor» says which direction is good, so a
// series that gets worse never reads «mejoró». The words carry the meaning; the tone only supports it (NFR-16).

export type Mejor = "sube" | "baja";

export interface CambioSemanal {
  texto: string;
  tono: "success" | "error" | "muted";
}

export function cambioSemanal(serie: readonly number[], mejor: Mejor): CambioSemanal {
  const actual = serie[serie.length - 1];
  const anterior = serie[serie.length - 2];
  const puntos = actual === undefined || anterior === undefined ? 0 : actual - anterior;
  if (puntos === 0) return { texto: "0 pts · sin cambio", tono: "muted" };

  const signo = puntos > 0 ? "+" : "−";
  const mejoro = puntos > 0 === (mejor === "sube");
  return { texto: `${signo}${Math.abs(puntos)} pts · ${mejoro ? "mejoró" : "empeoró"}`, tono: mejoro ? "success" : "error" };
}
