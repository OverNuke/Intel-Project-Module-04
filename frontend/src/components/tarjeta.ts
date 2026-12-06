// Tarjeta del sistema (`card`). Estados: único. Una sola tarjeta invertida por vista (no se usa aquí).
import type { Seguro } from "../core/html.ts";
import { clases, html } from "../core/html.ts";

export function tarjeta(contenido: Seguro | string, clase?: string): Seguro {
  return html`<div class="${clases("card", clase)}">${contenido}</div>`;
}
