// Banda de tareas plegable bajo el campo de mensaje. Muestra qué hace Ariadna mientras trabaja.
// Estados: «evaluando» («Evaluando el riesgo…», paso actual «Armar tu borrador») y «listo» («Listo», todo completado).
// La región `<output aria-live="polite">` del campo de mensaje anuncia el cambio.
import type { Seguro } from "../core/html.ts";
import { atributos, html } from "../core/html.ts";
import { icono } from "../core/icono.ts";

export type FaseBanda = "evaluando" | "listo";

type EstadoPaso = "completado" | "actual" | "por-venir";

const PASOS: ReadonlyArray<{ titulo: string; detalle: string; estado: (f: FaseBanda) => EstadoPaso }> = [
  { titulo: "Evaluar el riesgo", detalle: "Sin riesgo alto", estado: () => "completado" },
  { titulo: "Armar tu borrador", detalle: "Resumen y descripción", estado: (f) => (f === "listo" ? "completado" : "actual") },
  { titulo: "Enviar a aprobación", detalle: "La mesa de TI decide", estado: (f) => (f === "listo" ? "completado" : "por-venir") },
];

const VISUAL: Record<EstadoPaso, { icono: string; tono: string; rotulo: string }> = {
  completado: { icono: "circle-check", tono: "tono-exito", rotulo: "Completado" },
  actual: { icono: "circle-dot", tono: "tono-acento", rotulo: "Paso actual" },
  "por-venir": { icono: "circle", tono: "tono-apagado", rotulo: "Por venir" },
};

export function bandaTareas(o: { fase: FaseBanda; segundos: number; abierta?: boolean }): Seguro {
  const listo = o.fase === "listo";
  return html`<details class="banda"${atributos({ open: o.abierta ?? true })}><summary class="banda__resumen"><span class="banda__estado"><span class="${listo ? "tono-exito" : "tono-acento"}">${icono(listo ? "circle-check" : "circle-dot", "16")}</span><span class="t-label">${listo ? "Listo" : "Evaluando el riesgo…"}</span><span class="t-meta"><span data-segundos>${o.segundos}</span> s</span></span><span class="row banda__contador"><span class="t-meta">3 tareas</span><span class="chev">${icono("chevron-down")}</span></span></summary><div class="banda__cuerpo"><ol class="banda__lista">${PASOS.map((p) => {
    const v = VISUAL[p.estado(o.fase)];
    return html`<li class="banda__paso"><span class="banda__icono ${v.tono}">${icono(v.icono)}</span><div class="banda__texto"><span class="t-strong">${p.titulo}</span><span class="t-meta"><span class="banda__fase ${v.tono}">${v.rotulo}</span> · ${p.detalle}</span></div></li>`;
  })}</ol></div></details>`;
}

/** Texto que anuncia la región `output` mientras Ariadna trabaja. */
export const ANUNCIO_EVALUANDO = "Ariadna está evaluando el riesgo";
export const ANUNCIO_LISTO = "Listo";
