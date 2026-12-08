// «Sesión cerrada» (A4): destino de «Cerrar sesión» en cualquier rol. Una sola salida: volver a entrar.
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { PantallaMontada } from "../core/router.ts";

export function montarSesionCerrada(contenedor: HTMLElement): PantallaMontada {
  contenedor.innerHTML = html`<div class="state-page"><main class="state-card" aria-labelledby="cerrada-t"><span class="wordmark">Ariadna</span><span class="estado-icono tono-exito" aria-hidden="true">${icono("circle-check", "24")}</span><h1 class="t-title sin-margen" id="cerrada-t" tabindex="-1">Cerraste sesión</h1><p class="sin-margen">Para volver, inicia sesión de nuevo. Si usas una computadora compartida, cierra también el navegador.</p><a class="btn btn-primary" href="/acceso">${icono("log-in")}Volver a entrar</a><p class="t-meta sin-margen">Proyecto académico. Solo datos sintéticos.</p></main></div>`.valor;
  contenedor.querySelector<HTMLElement>("#cerrada-t")?.focus();
  return { desmontar: () => undefined };
}
