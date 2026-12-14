// Pastilla de estado con tono: el estado nunca va solo en color, siempre icono + texto.
// Tonos: error, warning, info, success, neutral, muted (muted = sin relleno; el SLA lo usa para «el resto»).
import type { Seguro } from "../core/html.ts";
import { clases, html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { Prioridad } from "../domain/index.ts";

export type TonoPastilla = "error" | "warning" | "info" | "success" | "neutral" | "muted";

export interface OpcionesPastilla {
  tono: TonoPastilla;
  icono: string;
  texto: string;
  /** Texto solo para lector de pantalla, p. ej. « (urgente)». */
  aviso?: string;
  clase?: string;
}

export function pastilla(o: OpcionesPastilla): Seguro {
  return html`<span class="${clases("pill", `tone-${o.tono}`, o.clase)}">${icono(o.icono, "16")}${o.texto}${o.aviso ? html`<span class="sr">${o.aviso}</span>` : ""}</span>`;
}

const DE_PRIORIDAD: Record<Prioridad, { tono: TonoPastilla; icono: string }> = {
  Crítica: { tono: "error", icono: "octagon-alert" },
  Alta: { tono: "warning", icono: "chevrons-up" },
  Media: { tono: "info", icono: "chevron-up" },
  Baja: { tono: "neutral", icono: "chevron-down" },
};

/** Estados: Crítica, Alta, Media, Baja. */
export function pastillaPrioridad(prioridad: Prioridad | null): Seguro {
  if (!prioridad) return pastilla({ tono: "muted", icono: "clock", texto: "Sin prioridad" });
  const { tono, icono: nombre } = DE_PRIORIDAD[prioridad];
  return pastilla({ tono, icono: nombre, texto: prioridad });
}

/** «Por aprobar» de la lista y del encabezado del borrador. */
export function pastillaPorAprobar(): Seguro {
  return pastilla({ tono: "info", icono: "file-text", texto: "Por aprobar" });
}

/** Valor de «Prioridad» ordenable por urgencia: Crítica primero. */
export const ORDEN_DE_PRIORIDAD: Record<Prioridad, number> = { Crítica: 0, Alta: 1, Media: 2, Baja: 3 };
