// SLA («Vence en ...»). Estados: error (< 1 h o vencido), warning (< 4 h), muted (resto). Siempre icono + texto,
// y «(urgente)» / «(atención)» para el lector de pantalla.
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";
import { estadoSla } from "../domain/sla.ts";
import { pastilla } from "./pastilla.ts";

export function pastillaSla(restanteMs: number): Seguro {
  const e = estadoSla(restanteMs);
  return pastilla({ tono: e.tono, icono: "clock", texto: e.texto, aviso: e.aviso, clase: "sla" });
}

/** Pastilla que se refresca sola: lleva el momento de vencimiento en `data-vence`. */
export function slaVivo(venceEnIso: string, ahora: number): Seguro {
  return html`<span data-vence="${venceEnIso}">${pastillaSla(Date.parse(venceEnIso) - ahora)}</span>`;
}

/** Actualiza el texto y el color de todas las pastillas `data-vence` dentro de `raiz`. */
export function refrescarSla(raiz: ParentNode, ahora: number): void {
  raiz.querySelectorAll<HTMLElement>("[data-vence]").forEach((el) => {
    el.innerHTML = pastillaSla(Date.parse(el.dataset.vence ?? "") - ahora).valor;
  });
}
