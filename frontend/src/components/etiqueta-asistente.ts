// Etiqueta «Lo llenó el asistente»: dice quién llenó un campo. Estado único.
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";

export function etiquetaAsistente(): Seguro {
  return html`<span class="assist-tag">${icono("sparkles", "16")}Lo llenó el asistente</span>`;
}
