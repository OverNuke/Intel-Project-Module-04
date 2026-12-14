// Alerta en línea del sistema (`alert`). Estados: error con acción («Reintentar»), warning (confirmación de rechazo),
// info (aviso de datos personales del chat, con «Entendido»).
import type { Seguro } from "../core/html.ts";
import { clases, html } from "../core/html.ts";
import { icono } from "../core/icono.ts";

export interface OpcionesAlerta {
  tono: "error" | "warning" | "info";
  icono: string;
  titulo: string;
  detalle?: string;
  /** Botón de acción, ya construido. */
  accion?: Seguro;
  role?: "alert";
  id?: string;
}

export function alerta(o: OpcionesAlerta): Seguro {
  const cuerpo = html`${icono(o.icono)}<div><p class="t-strong"${o.id ? html` id="${o.id}"` : ""}>${o.titulo}</p>${o.detalle ? html`<p>${o.detalle}</p>` : ""}</div>`;
  const clase = clases("alert", `tone-${o.tono}`, "alerta", o.accion && "alerta--con-accion");
  const rol = o.role ? html` role="${o.role}"` : "";
  return o.accion
    ? html`<div class="${clase}"${rol}><div class="alerta__contenido">${cuerpo}</div>${o.accion}</div>`
    : html`<div class="${clase}"${rol}>${cuerpo}</div>`;
}
