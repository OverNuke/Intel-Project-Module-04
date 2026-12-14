// What TI sets on a manually filled draft (SDD 015): impact, urgency and, if needed, the category.
// The priority shown is one the server computed for that pair; nothing is calculated here (BR-3).
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";
import type { Borrador, OpcionDeDecision } from "../domain/index.ts";
import { pastillaPrioridad } from "./pastilla.ts";

export interface Eleccion {
  impacto: string;
  urgencia: string;
  /** Index in `categorias`; empty keeps the one the person chose. */
  categoria: string;
}

export const ELECCION_VACIA: Eleccion = { impacto: "", urgencia: "", categoria: "" };

export const opcionElegida = (b: Borrador, e: Eleccion): OpcionDeDecision | undefined =>
  b.opciones?.find((o) => o.impacto === e.impacto && o.urgencia === e.urgencia);

function lista(campo: keyof Eleccion, etiqueta: string, vacia: string, opciones: Array<[string, string]>, elegido: string): Seguro {
  return html`<div class="field"><div class="field-head"><label class="field-label" for="d-${campo}">${etiqueta}</label></div><select class="input" id="d-${campo}" data-eleccion="${campo}"><option value="">${vacia}</option>${opciones.map(
    ([valor, texto]) => html`<option value="${valor}"${valor === elegido ? html` selected` : ""}>${texto}</option>`,
  )}</select></div>`;
}

export function vistaPrevia(b: Borrador, e: Eleccion): Seguro {
  const o = opcionElegida(b, e);
  if (!o) return html`<p class="t-meta sin-margen">Elige impacto y urgencia para ver la prioridad.</p>`;
  return html`<p class="sin-margen">Prioridad calculada: ${pastillaPrioridad(o.prioridad)}</p>${o.transfiere ? html`<p class="t-meta sin-margen">No se registra: por su prioridad o categoría se transfiere a atención inmediata.</p>` : ""}`;
}

export function decisionManual(b: Borrador, e: Eleccion): Seguro {
  const unicos = (valores: string[]): Array<[string, string]> => [...new Set(valores)].map((v) => [v, v]);
  const categorias = (b.categorias ?? [])
    .map((c, i): [string, string] => [String(i), `${c.categoria} · ${c.subcategoria}`]);
  return html`<fieldset class="campo decision-manual"><legend class="t-strong">Para aprobar</legend>${lista("impacto", "Impacto", "Elige el impacto", unicos((b.opciones ?? []).map((o) => o.impacto)), e.impacto)}${lista("urgencia", "Urgencia", "Elige la urgencia", unicos((b.opciones ?? []).map((o) => o.urgencia)), e.urgencia)}${lista("categoria", "Cambiar categoría (opcional)", "Sin cambio", categorias, e.categoria)}<div role="status" data-region="vista-previa">${vistaPrevia(b, e)}</div></fieldset>`;
}
