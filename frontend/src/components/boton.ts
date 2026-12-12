// Botón del sistema. Un solo `primary` por vista.
// Estados: normal; deshabilitado (`aria-disabled="true"` + motivo visible en un tooltip y para el lector).
import type { Seguro } from "../core/html.ts";
import { atributos, clases, html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { AnclaTooltip } from "./tooltip.ts";

export type VarianteBoton = "primary" | "secondary" | "ghost";

export interface OpcionesBoton {
  variante: VarianteBoton;
  texto?: string;
  icono?: string;
  /** Si no hay texto visible, la etiqueta accesible va aquí. */
  etiqueta?: string;
  clase?: string;
  /** Un control deshabilitado explica por qué. */
  motivoDeshabilitado?: string;
  anclaTooltip?: AnclaTooltip;
  tooltip?: string;
  extra?: Record<string, string | boolean | undefined>;
}

let contadorDeMotivos = 0;

export function boton(o: OpcionesBoton): Seguro {
  const deshabilitado = o.motivoDeshabilitado !== undefined;
  const idMotivo = deshabilitado ? `motivo-${++contadorDeMotivos}` : undefined;
  return html`<button type="button"${atributos({
    class: clases("btn", `btn-${o.variante}`, o.clase),
    "aria-label": o.etiqueta,
    "aria-disabled": deshabilitado ? "true" : undefined,
    "aria-describedby": idMotivo,
    "data-tooltip": o.motivoDeshabilitado ?? o.tooltip,
    "data-tip": o.motivoDeshabilitado !== undefined || o.tooltip !== undefined ? o.anclaTooltip : undefined,
    ...o.extra,
  })}>${o.icono ? icono(o.icono) : ""}${o.texto ?? ""}${deshabilitado ? html`<span class="sr" id="${idMotivo}">${o.motivoDeshabilitado}</span>` : ""}</button>`;
}

export interface OpcionesBotonIcono {
  etiqueta: string;
  icono: string;
  tooltip?: string;
  anclaTooltip?: AnclaTooltip;
  tam?: "md" | "16";
  extra?: Record<string, string | boolean | undefined>;
}

/** Botón solo de icono (`icon-btn`, 44 px). Estados: normal. Siempre lleva etiqueta y tooltip. */
export function botonIcono(o: OpcionesBotonIcono): Seguro {
  return html`<button type="button"${atributos({
    class: "icon-btn",
    "aria-label": o.etiqueta,
    "data-tooltip": o.tooltip ?? o.etiqueta,
    "data-tip": o.anclaTooltip,
    ...o.extra,
  })}>${icono(o.icono, o.tam ?? "md")}</button>`;
}

/** Marca el botón pulsado como «trabajando» sin quitarle el foco ni cambiar su texto (SDD 014, RC-10). */
export function marcarOcupado(pulsado: HTMLElement): void {
  pulsado.setAttribute("aria-busy", "true");
  pulsado.setAttribute("aria-disabled", "true");
  pulsado.querySelector("svg.icon")?.remove();
  pulsado.insertAdjacentHTML("afterbegin", icono("rotate-cw").valor);
}
