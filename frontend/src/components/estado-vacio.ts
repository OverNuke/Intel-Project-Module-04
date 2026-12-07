// Estado vacío: icono grande y una línea. Estado único.
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";

export function estadoVacio(nombreIcono: string, texto: string): Seguro {
  return html`<div class="card"><div class="empty">${icono(nombreIcono, "24")}<p class="t-body sin-margen">${texto}</p></div></div>`;
}
