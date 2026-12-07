// Tarjeta de estado del chat: «Referencia provisional» (en revisión, rechazada, sin respuesta en 24 h) o
// «Folio» (aprobada). El folio nace solo al aprobar (BR-11); antes se muestra la referencia provisional.
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";
import { formatearFechaLimite } from "../domain/fechas.ts";
import type { TarjetaVista } from "../domain/index.ts";
import { filasDatos } from "./fila-datos.ts";
import { pastilla, pastillaPrioridad } from "./pastilla.ts";

export function tarjetaEstado(t: TarjetaVista): Seguro {
  if (t.tipo === "provisional") {
    return html`<div class="card tarjeta-estado">${filasDatos([
      { icono: "ticket", etiqueta: "Referencia provisional", valor: html`<span class="t-id">${t.referencia}</span>` },
      { icono: "clock", etiqueta: "Estado", valor: pastilla({ tono: t.estado.tono, icono: t.estado.icono, texto: t.estado.texto }) },
    ])}<p class="note sin-margen">${t.nota}</p></div>`;
  }
  return html`<div class="card tarjeta-estado">${filasDatos([
    { icono: "ticket", etiqueta: "Folio", valor: html`<span class="t-id">${t.folio}</span>` },
    { icono: "gauge", etiqueta: "Prioridad", valor: pastillaPrioridad(t.prioridad) },
    { icono: "calendar-clock", etiqueta: "Fecha límite de atención", valor: formatearFechaLimite(t.fechaLimite, "tarjeta") },
    { icono: "circle-check", etiqueta: "Estado", valor: pastilla({ tono: t.estado.tono, icono: t.estado.icono, texto: t.estado.texto }) },
  ])}</div>`;
}
