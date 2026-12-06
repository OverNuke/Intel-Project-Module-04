// Opciones de respuesta (pastillas) de la pregunta de seguimiento. Al pulsarlas se envían igual que un
// mensaje escrito (misma ruta de envío). Estados: normal.
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";

export function opcionesRespuesta(opciones: readonly string[]): Seguro {
  if (opciones.length === 0) return html``;
  return html`<div role="group" aria-label="Opciones de respuesta" class="opciones">${opciones.map(
    (o) => html`<button type="button" class="btn btn-secondary" data-opcion="${o}">${o}</button>`,
  )}</div>`;
}
