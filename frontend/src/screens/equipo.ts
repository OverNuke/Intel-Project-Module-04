// Mi equipo: los equipos asignados a la persona y sus tickets relacionados. Fuera de V1: datos de ejemplo.
import { rotuloFueraDeV1 } from "../components/rotulo-fuera-de-v1.ts";
import { pastilla } from "../components/pastilla.ts";
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { PantallaMontada } from "../core/router.ts";
import { nuevoUuid } from "../core/uuid.ts";
import { EQUIPOS, type EquipoDeEjemplo } from "../ejemplos/fuera-de-v1.ts";

function tarjeta(e: EquipoDeEjemplo, indice: number) {
  const id = `equipo-${indice}`;
  const tickets = e.tickets.length
    ? html`<ul class="sin-lista">${e.tickets.map((t) => html`<li>${t.titulo}${"\u00a0"}<span class="t-meta">·${"\u00a0"}${t.estado}</span></li>`)}</ul>`
    : html`<p class="t-meta sin-margen">Sin tickets relacionados.</p>`;
  return html`<article class="card rcard" aria-labelledby="${id}"><div class="row">${icono(e.icono, "24")}<div><h2 class="t-section sin-margen" id="${id}">${e.nombre}</h2><span class="t-id">${e.inventario}</span></div>${pastilla({ tono: "neutral", icono: "circle-check", texto: e.estado })}</div><dl class="rail-rows">${e.datos.map(([k, v]) => html`<div class="rail-row"><dt>${k}</dt><dd class="sin-margen">${v}</dd></div>`)}</dl><h3 class="t-label sin-margen">Tickets relacionados</h3>${tickets}</article>`;
}

export function montarEquipo(contenedor: HTMLElement): PantallaMontada {
  contenedor.innerHTML = html`<div class="pagina"><main class="fondo"><div class="greet"><div class="greet-text"><h1 class="t-title sin-margen" id="equipo-t" tabindex="-1">Mi equipo</h1><p class="t-meta sin-margen">Los equipos que tienes asignados. Si algo falla, crea un ticket.</p></div><div class="row">${rotuloFueraDeV1()}<a class="btn btn-primary" href="/chat/${nuevoUuid()}">${icono("plus")}Nuevo ticket</a></div></div><div class="grid-3 rejilla-registros">${EQUIPOS.map(tarjeta)}</div></main></div>`.valor;
  contenedor.querySelector<HTMLElement>("#equipo-t")?.focus();
  return { desmontar: () => undefined };
}
