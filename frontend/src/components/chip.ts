// Chip: etiqueta que no actúa. `marcaDeDato` es el chip de un dato personal enmascarado
// ([NOMBRE], [EXT], [CLAVE]...). El borrador nunca lleva los datos reales (BR-9).
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { MarcaDato } from "../domain/index.ts";
import { ETIQUETA_DE_MARCA } from "../domain/index.ts";

export function chip(texto: string): Seguro {
  return html`<span class="chip">${texto}</span>`;
}

export function marcaDeDato(marca: MarcaDato): Seguro {
  return html`<span class="chip marca" aria-label="${ETIQUETA_DE_MARCA[marca]}">${icono("eye-off", "16")}[${marca}]</span>`;
}
