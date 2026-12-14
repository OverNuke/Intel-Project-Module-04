// Contenido del borrador (A2): lo comparten la ventana de la mesa y la vista de solo lectura del usuario.
// Muestra lo que fija FR-20, en este orden: Categoría, Subcategoría, Impacto, Urgencia, Prioridad, Fecha límite,
// Resumen y Descripción. Prioridad y fecha límite son de solo lectura: las calculan reglas, no el modelo (BR-3).
// Los datos personales aparecen como marcas. Lo que el borrador no trae se muestra «No indicado».
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { Borrador, CampoDescripcion } from "../domain/index.ts";
import { formatearFechaLimite } from "../domain/fechas.ts";
import { campoLectura, grupoLectura } from "./campo.ts";
import { filasDatos } from "./fila-datos.ts";
import { fragmentos } from "./mensaje.ts";
import { pastillaPrioridad } from "./pastilla.ts";

const NO_INDICADO = "No indicado";
const calculada = html`<span class="t-meta bloque">Calculada por reglas</span>`;

/** Las cinco líneas de la descripción (SRS 7.4). Las comparten el borrador y el ticket. */
export function lineasDeDescripcion(descripcion: readonly CampoDescripcion[]): Seguro {
  return html`${descripcion.map(
    (c) => html`<div class="kv"><span class="t-label">${c.etiqueta}</span><span>${c.valor ? fragmentos(c.valor) : NO_INDICADO}</span></div>`,
  )}`;
}

export function cuerpoBorrador(b: Borrador, rotuloPrioridad: "Prioridad" | "Prioridad estimada"): Seguro {
  const datos = filasDatos(
    [
      { icono: "layout-grid", etiqueta: "Categoría", valor: b.categoria },
      { icono: "tag", etiqueta: "Subcategoría", valor: b.subcategoria ?? NO_INDICADO },
      { icono: "users", etiqueta: "Impacto", valor: b.impacto ?? NO_INDICADO },
      { icono: "signal-high", etiqueta: "Urgencia", valor: b.urgencia ?? NO_INDICADO },
      { icono: "gauge", etiqueta: rotuloPrioridad, valor: html`${pastillaPrioridad(b.prioridad)}${b.prioridad ? calculada : ""}` },
      {
        icono: "calendar-clock",
        etiqueta: "Fecha límite",
        valor: b.fechaLimite ? html`${formatearFechaLimite(b.fechaLimite, "tarjeta")}${calculada}` : NO_INDICADO,
      },
    ],
    "datos",
  );
  const descripcion = lineasDeDescripcion(b.descripcion);
  const nota = html`<p class="note sin-margen">${icono("eye-off", "16")}Los datos personales aparecen como marcas: [NOMBRE], [TEL], [EXT]… El borrador nunca los lleva.</p>`;
  // A manually filled draft was not written by the assistant, so it does not carry its label.
  const delAsistente = !b.manual;
  return html`${datos}${campoLectura({ id: "campo-resumen", etiqueta: "Resumen", valor: b.resumen, delAsistente })}${grupoLectura({
    id: "campo-descripcion", etiqueta: "Descripción", delAsistente, contenido: descripcion, nota,
  })}`;
}
