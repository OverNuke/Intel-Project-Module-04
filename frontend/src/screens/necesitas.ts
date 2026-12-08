// ¿Qué necesitas?: los servicios que atiende TI y qué tener a la mano. Fuera de V1: datos de ejemplo.
import { rotuloFueraDeV1 } from "../components/rotulo-fuera-de-v1.ts";
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { PantallaMontada } from "../core/router.ts";
import { nuevoUuid } from "../core/uuid.ts";
import { SERVICIOS, type ServicioDeEjemplo } from "../ejemplos/fuera-de-v1.ts";

function tarjeta(s: ServicioDeEjemplo, indice: number) {
  const id = `servicio-${indice}`;
  return html`<li><article class="card rcard" aria-labelledby="${id}"><div class="row">${icono(s.icono, "24")}<div><h2 class="t-strong sin-margen" id="${id}">${s.nombre}</h2><span class="t-meta">${s.descripcion}</span></div></div><div><p class="t-label sin-margen">Por ejemplo</p><ul>${s.ejemplos.map((e) => html`<li>${e}</li>`)}</ul></div><div><p class="t-label sin-margen">Ten a la mano</p><p class="sin-margen">${s.teniaALaMano}</p></div><p class="t-meta sin-margen">Lo atiende: ${s.grupo}</p>${s.necesitaAutorizacion ? html`<p class="t-meta sin-margen">Instalar programas necesita la autorización de tu jefe o encargado.</p>` : ""}<a class="btn btn-secondary" href="/chat/${nuevoUuid()}" aria-describedby="${id}">Empezar con Ariadna</a></article></li>`;
}

export function montarNecesitas(contenedor: HTMLElement): PantallaMontada {
  contenedor.innerHTML = html`<div class="pagina"><main class="fondo"><div class="greet"><div class="greet-text"><h1 class="t-title sin-margen" id="necesitas-t" tabindex="-1">¿Qué necesitas?</h1><p class="t-meta sin-margen">Elige un servicio y Ariadna te guía paso a paso. Si no sabes cuál es, elige «Otra cosa».</p></div>${rotuloFueraDeV1()}</div><ul class="grid-3 sin-lista">${SERVICIOS.map(tarjeta)}</ul></main></div>`.valor;
  contenedor.querySelector<HTMLElement>("#necesitas-t")?.focus();
  return { desmontar: () => undefined };
}
