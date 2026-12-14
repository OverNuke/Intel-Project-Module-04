// «Cómo medimos» (SDD 016): página pública, se lee con o sin sesión. El texto vive en `domain/textos.ts`.
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { PantallaMontada } from "../core/router.ts";
import { COMO_MEDIMOS } from "../domain/index.ts";

export function montarComoMedimos(contenedor: HTMLElement): PantallaMontada {
  const { titulo, introduccion, apartados } = COMO_MEDIMOS;
  contenedor.innerHTML = html`<div class="state-page"><main class="state-card" aria-labelledby="medimos-t"><span class="wordmark">Ariadna</span><h1 class="t-title sin-margen" id="medimos-t" tabindex="-1">${titulo}</h1><p class="t-body sin-margen">${introduccion}</p>${apartados.map((a) => html`<section><h2 class="t-section sin-margen">${a.titulo}</h2><p class="t-body sin-margen">${a.texto}</p></section>`)}<a class="btn btn-ghost" href="/">${icono("arrow-left")}Volver al inicio</a></main></div>`.valor;
  contenedor.querySelector<HTMLElement>("#medimos-t")?.focus();
  return { desmontar: () => undefined };
}
