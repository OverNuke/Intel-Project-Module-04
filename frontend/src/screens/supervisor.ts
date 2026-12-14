// Supervisor · Seguimiento del agente: adopción y calidad del proceso. Fuera de V1: todo es de ejemplo. No muestra
// tickets individuales ni prioridades (la prioridad la decide el backend, BR-3).
import { rotuloFueraDeV1 } from "../components/rotulo-fuera-de-v1.ts";
import { html } from "../core/html.ts";
import type { PantallaMontada } from "../core/router.ts";
import { sesionActual } from "../core/sesion.ts";
import { cambioSemanal } from "../domain/cambio-semanal.ts";
import { ADOPCION, CON_CORRECCION, SATISFACCION, SEMANAS, TIEMPO_AHORRADO } from "../ejemplos/fuera-de-v1.ts";

const ultimo = (v: readonly number[]): number => v[v.length - 1] ?? 0;

export function montarSupervisor(contenedor: HTMLElement): PantallaMontada {
  const nombre = (sesionActual()?.nombre ?? "").trim().split(/\s+/)[0] ?? "";
  const adopcion = cambioSemanal(ADOPCION, "sube");
  const correccion = cambioSemanal(CON_CORRECCION, "baja");
  const cabeceras = SEMANAS.map((s) => html`<th scope="col">${s}</th>`);
  const fila = (rotulo: string, v: readonly number[]) => html`<tr><th scope="row">${rotulo}</th>${v.map((n) => html`<td>${n}</td>`)}</tr>`;
  contenedor.innerHTML = html`<div class="pagina"><main class="fondo"><div class="greet"><div class="greet-text"><h1 class="t-greeting" id="supervisor-t" tabindex="-1">${nombre ? `Hola, ${nombre}` : "Hola"}</h1><p class="t-meta sin-margen">Seguimiento del agente: cómo se usa Ariadna y qué tanto ayuda. Solo tú ves esta sección.</p></div>${rotuloFueraDeV1()}</div>
<section class="section" aria-labelledby="sup-medido"><div class="sec-head"><h2 class="t-section sin-margen" id="sup-medido">Indicadores de ejemplo</h2></div><div class="tracker-grid"><div class="panel"><div class="panel-head"><div><h3 class="tile-label sin-margen">Adopción por semana</h3><span class="t-metric">${ultimo(ADOPCION)} %</span></div><span class="delta tone-${adopcion.tono}">${adopcion.texto}</span></div><div class="table-wrap" role="region" tabindex="0" aria-labelledby="sup-tabla"><table class="data-table" aria-labelledby="sup-tabla"><caption class="t-label" id="sup-tabla">Adopción por semana (datos de ejemplo)</caption><thead><tr><th scope="col">Semana</th>${cabeceras}</tr></thead><tbody>${fila("Adopción (%)", ADOPCION)}${fila("Tickets con corrección (%)", CON_CORRECCION)}</tbody></table></div></div><div class="panel"><div class="panel-head"><div><h3 class="tile-label sin-margen">Calidad del proceso</h3><span class="t-metric">${ultimo(CON_CORRECCION)} %</span><span class="t-meta"> con corrección</span></div><span class="delta tone-${correccion.tono}">${correccion.texto}</span></div><span class="t-meta">Menos es mejor</span></div></div></section>
<section class="section" aria-labelledby="sup-est"><div class="sec-head"><h2 class="t-section sin-margen" id="sup-est">Estimaciones</h2></div><p class="t-meta sin-margen">No son resultados medidos</p><div class="grid-4"><div class="card tile"><span class="tile-label">Tiempo ahorrado (estimado)</span><span class="t-metric">${TIEMPO_AHORRADO}</span></div><div class="card tile"><span class="tile-label">Satisfacción (estimada)</span><span class="t-metric">${SATISFACCION}</span></div></div></section></main></div>`.valor;
  contenedor.querySelector<HTMLElement>("#supervisor-t")?.focus();
  return { desmontar: () => undefined };
}
