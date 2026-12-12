// Inicio: saludo, resumen por situación y las tres solicitudes más recientes de la cuenta (`GET /api/hilos`).
import type { Api, SolicitudPropia } from "../api/api.ts";
import { cargadorDeTickets, cuerpoDeCarga, TEXTOS_DE_LISTA, type CargaDeTickets } from "../components/carga-de-tickets.ts";
import { situacionDe, tarjetaDeTicket, type GrupoDeTicket } from "../components/ticket.ts";
import { html, type Seguro } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { PantallaMontada } from "../core/router.ts";
import { sesionActual } from "../core/sesion.ts";
import { nuevoUuid } from "../core/uuid.ts";

const RECIENTES = 3;
const LOSETAS: ReadonlyArray<{ grupo: GrupoDeTicket; etiqueta: string; icono: string }> = [
  { grupo: "conversacion", etiqueta: "En conversación", icono: "message-square-text" },
  { grupo: "revision", etiqueta: "En revisión", icono: "clock" },
  { grupo: "registrada", etiqueta: "Registrados", icono: "circle-check" },
  { grupo: "no_registrada", etiqueta: "No registrados", icono: "circle-x" },
];

function resumen(lista: readonly SolicitudPropia[]): Seguro {
  const cuenta = (g: GrupoDeTicket): number => lista.filter((s) => situacionDe(s.estado).grupo === g).length;
  return html`<section class="section" aria-label="Resumen de tus tickets"><div class="grid-4">${LOSETAS.map(
    (l) => html`<div class="card tile"><span class="tile-label">${l.etiqueta}</span>${icono(l.icono)}<span class="t-metric">${cuenta(l.grupo)}</span></div>`,
  )}</div></section>`;
}

export function montarInicio(contenedor: HTMLElement, api: Api): PantallaMontada {
  const nombre = (sesionActual()?.nombre ?? "").trim().split(/\s+/)[0] ?? "";
  contenedor.innerHTML = html`<div class="pagina"><main class="fondo"><div class="greet"><div class="greet-text"><h1 class="t-greeting" id="inicio-t" tabindex="-1">${nombre ? `Hola, ${nombre}` : "Hola"}</h1><p class="t-meta sin-margen">Estos son tus tickets y lo que puedes pedir hoy.</p></div><a class="btn btn-primary" href="/chat/${nuevoUuid()}">${icono("plus")}Nuevo ticket</a></div><div data-resumen></div><section class="section" aria-labelledby="inicio-mis"><div class="sec-head"><h2 class="t-section sin-margen" id="inicio-mis">Mis tickets</h2><span data-ver-todos></span></div><div data-lista></div></section></main></div>`.valor;
  const resumenEl = contenedor.querySelector<HTMLElement>("[data-resumen]") as HTMLElement;
  const verTodosEl = contenedor.querySelector<HTMLElement>("[data-ver-todos]") as HTMLElement;
  const listaEl = contenedor.querySelector<HTMLElement>("[data-lista]") as HTMLElement;

  const cargador = cargadorDeTickets(api, (carga: CargaDeTickets) => {
    const hay = carga.tipo === "ok" && carga.lista.length > 0;
    resumenEl.innerHTML = hay ? resumen(carga.lista).valor : "";
    verTodosEl.innerHTML = hay ? html`<a class="link" href="/tickets">Ver todos (${carga.lista.length})</a>`.valor : "";
    listaEl.innerHTML = cuerpoDeCarga(carga, TEXTOS_DE_LISTA, (lista) => html`<div class="grid-3 rejilla-registros">${lista.slice(0, RECIENTES).map((s) => tarjetaDeTicket(s, 3))}</div>`).valor;
  });
  contenedor.addEventListener("click", (e) => {
    if (!(e.target as HTMLElement).closest('[data-accion="reintentar"]')) return;
    contenedor.querySelector<HTMLElement>("#inicio-t")?.focus();
    void cargador.cargar();
  });
  contenedor.querySelector<HTMLElement>("#inicio-t")?.focus();
  void cargador.cargar();
  return { desmontar: () => cargador.apagar() };
}
