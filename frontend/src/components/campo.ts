// Campo con etiqueta, de solo lectura (Resumen del borrador). Estados: readonly, con etiqueta de origen.
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";
import { etiquetaAsistente } from "./etiqueta-asistente.ts";

export function campoLectura(o: { id: string; etiqueta: string; valor: string; delAsistente?: boolean }): Seguro {
  return html`<div class="campo"><div class="field-head"><label class="field-label" for="${o.id}">${o.etiqueta}</label>${o.delAsistente ? etiquetaAsistente() : ""}</div><input id="${o.id}" class="input" readonly value="${o.valor}"></div>`;
}

/** Campo de varias líneas de solo lectura (Descripción): un grupo con etiqueta, no un input. */
export function grupoLectura(o: { id: string; etiqueta: string; delAsistente?: boolean; contenido: Seguro; nota?: Seguro }): Seguro {
  return html`<div class="campo"><div class="field-head"><span class="field-label" id="${o.id}">${o.etiqueta}</span>${o.delAsistente ? etiquetaAsistente() : ""}</div><div role="group" aria-labelledby="${o.id}" class="descripcion">${o.contenido}</div>${o.nota ?? ""}</div>`;
}
