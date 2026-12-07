// Fila de datos (`rail-rows`): icono, etiqueta y valor. Estados: único.
import type { Seguro } from "../core/html.ts";
import { clases, html } from "../core/html.ts";
import { icono } from "../core/icono.ts";

export interface FilaDato {
  icono: string;
  etiqueta: string;
  valor: Seguro | string;
}

export function filasDatos(filas: readonly FilaDato[], clase?: string): Seguro {
  return html`<dl class="${clases("rail-rows", clase)}">${filas.map(
    (f) => html`<div class="rail-row">${icono(f.icono)}<dt>${f.etiqueta}</dt><dd class="sin-margen">${f.valor}</dd></div>`,
  )}</dl>`;
}
