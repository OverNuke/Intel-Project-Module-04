// Ventana modal. Atrapa el foco, cierra con Esc sin decidir, devuelve el foco y marca el fondo inerte
// (comportamiento en core/modal.ts). Nunca hay dos anidadas: la confirmación de rechazo cambia el pie de la
// misma ventana. Estados: detalle (mesa), confirmación de rechazo, solo lectura (usuario).
// Es de las pocas superposiciones con --shadow-e1 (modal, tooltip, menú).
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";
import { botonIcono } from "./boton.ts";

export interface OpcionesVentana {
  tituloId: string;
  /** Pastillas, título (con id = tituloId) y bajada. */
  encabezado: Seguro;
  cuerpo: Seguro;
  /** Pie completo (`<div class="ventana__pie ...">`). */
  pie: Seguro;
}

export function ventanaModal(o: OpcionesVentana): Seguro {
  return html`<div class="scrim" data-ventana><div role="dialog" aria-modal="true" aria-labelledby="${o.tituloId}" class="ventana"><div class="ventana__cabecera"><div class="ventana__titulos">${o.encabezado}</div>${botonIcono({ etiqueta: "Cerrar sin decidir", icono: "x", anclaTooltip: "end", extra: { "data-accion": "cerrar" } })}</div><div class="ventana__cuerpo">${o.cuerpo}</div>${o.pie}</div></div>`;
}
