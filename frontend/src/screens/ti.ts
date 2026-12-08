// TI · Seguimiento de tickets. Fuera de V1: la tabla es de ejemplo. Cerrar tickets y avisar por correo son
// registros y envíos externos (SDD), así que aquí no hay ninguna acción de ese tipo. La mesa real es «Por aprobar».
import { pastilla } from "../components/pastilla.ts";
import { rotuloFueraDeV1 } from "../components/rotulo-fuera-de-v1.ts";
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { PantallaMontada } from "../core/router.ts";
import { sesionActual } from "../core/sesion.ts";
import { PASTILLA_DE_ESTADO, TICKETS_DE_TI } from "../ejemplos/fuera-de-v1.ts";

export function montarTi(contenedor: HTMLElement): PantallaMontada {
  const nombre = (sesionActual()?.nombre ?? "").trim().split(/\s+/)[0] ?? "";
  const filas = TICKETS_DE_TI.map((t) => {
    const p = PASTILLA_DE_ESTADO[t.estado];
    return html`<tr><th scope="row" class="t-id">${t.folio}</th><td>${t.resumen}</td><td>${pastilla({ tono: p.tono, icono: p.icono, texto: t.estado })}</td><td>${t.grupo}</td><td>${t.actualizado}</td></tr>`;
  });
  contenedor.innerHTML = html`<div class="pagina"><main class="fondo"><div class="greet"><div class="greet-text"><h1 class="t-greeting" id="ti-t" tabindex="-1">${nombre ? `Hola, ${nombre}` : "Hola"}</h1><p class="t-meta sin-margen">Seguimiento de tickets de la mesa de ayuda.</p></div><div class="row">${rotuloFueraDeV1()}<a class="btn btn-primary" href="/mesa/solicitudes">${icono("inbox")}Ir a Por aprobar</a></div></div><section class="section" aria-labelledby="ti-seg"><div class="sec-head"><h2 class="t-section sin-margen" id="ti-seg">Seguimiento de tickets</h2></div><div class="table-wrap"><table class="data-table" aria-labelledby="ti-seg-tabla"><caption class="t-label" id="ti-seg-tabla">Tickets de ejemplo</caption><thead><tr><th scope="col">Folio</th><th scope="col">Resumen</th><th scope="col">Estado</th><th scope="col">Grupo</th><th scope="col">Actualizado</th></tr></thead><tbody>${filas}</tbody></table></div></section></main></div>`.valor;
  contenedor.querySelector<HTMLElement>("#ti-t")?.focus();
  return { desmontar: () => undefined };
}
