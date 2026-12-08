// Pantalla 404 (ODD frontend-prototipo-completo, S7): ninguna ruta coincide, o una pantalla con datos descubre que lo
// pedido no es de la cuenta. Va sin armazón: quien llega aquí perdió el contexto. El título recibe el foco.
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import { hayHistorialInterno, navegar, type PantallaMontada } from "../core/router.ts";
import { sesionActual } from "../core/sesion.ts";

export const TITULO_404 = "Perdimos el hilo de esta página.";

export function montarNoEncontrada(contenedor: HTMLElement): PantallaMontada {
  const conSesion = sesionActual() !== null;
  const inicio = conSesion ? "/inicio" : "/";
  const tituloAnterior = document.title;
  document.title = "Página no encontrada · Ariadna";
  contenedor.innerHTML = html`<div class="nf"><div class="nf-barra" aria-hidden="true"></div><main class="nf-centro"><div class="nf-hilo" aria-hidden="true"><span class="nf-punto"></span><span class="nf-linea"></span><span class="nf-anillo"></span></div><p class="t-label sin-margen">Error 404</p><p class="nf-numero" aria-hidden="true">404</p><h1 class="t-title sin-margen" id="nf-t" tabindex="-1">${TITULO_404}</h1><p class="sin-margen">La dirección que buscas ya no existe o cambió de lugar. Vuelve al inicio para seguir con tus solicitudes.</p><div class="nf-acciones"><a class="btn btn-primary" href="${inicio}">${icono("house")}Ir al inicio</a><button type="button" class="btn btn-secondary" data-accion="volver">${icono("arrow-left")}Volver</button></div><div class="alert tone-info" role="note">${icono("info")}<p class="sin-margen">Si llegaste desde un enlace de Ariadna, avisa a la mesa de TI.</p></div></main></div>`.valor;
  contenedor.querySelector<HTMLElement>("#nf-t")?.focus();
  contenedor.querySelector('[data-accion="volver"]')?.addEventListener("click", () => {
    if (hayHistorialInterno()) history.back();
    else navegar(inicio, { reemplazar: true });
  });
  return {
    desmontar: () => {
      document.title = tituloAnterior;
    },
  };
}
