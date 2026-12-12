// Mis tickets: todas las solicitudes de la cuenta, la más reciente primero (`GET /api/hilos`, hasta 50).
import type { Api } from "../api/api.ts";
import { cargadorDeTickets, cuerpoDeCarga, TEXTOS_DE_LISTA, type CargaDeTickets } from "../components/carga-de-tickets.ts";
import { tarjetaDeTicket } from "../components/ticket.ts";
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { PantallaMontada } from "../core/router.ts";
import { nuevoUuid } from "../core/uuid.ts";

export function montarTickets(contenedor: HTMLElement, api: Api): PantallaMontada {
  contenedor.innerHTML = html`<div class="pagina"><main class="fondo"><div class="greet"><div class="greet-text"><h1 class="t-title sin-margen" id="tickets-t" tabindex="-1">Mis tickets</h1><p class="t-meta sin-margen" data-conteo></p></div><a class="btn btn-primary" href="/chat/${nuevoUuid()}">${icono("plus")}Nuevo ticket</a></div><div data-lista></div></main></div>`.valor;
  const conteoEl = contenedor.querySelector<HTMLElement>("[data-conteo]") as HTMLElement;
  const listaEl = contenedor.querySelector<HTMLElement>("[data-lista]") as HTMLElement;

  const cargador = cargadorDeTickets(api, (carga: CargaDeTickets) => {
    conteoEl.textContent = carga.tipo === "ok" && carga.lista.length > 0 ? `${carga.lista.length} ${carga.lista.length === 1 ? "solicitud" : "solicitudes"}` : "";
    listaEl.innerHTML = cuerpoDeCarga(carga, TEXTOS_DE_LISTA, (lista) => html`<div class="grid-3 rejilla-registros">${lista.map((s) => tarjetaDeTicket(s, 2))}</div>`).valor;
  });
  contenedor.addEventListener("click", (e) => {
    if (!(e.target as HTMLElement).closest('[data-accion="reintentar"]')) return;
    contenedor.querySelector<HTMLElement>("#tickets-t")?.focus();
    void cargador.cargar();
  });
  contenedor.querySelector<HTMLElement>("#tickets-t")?.focus();
  void cargador.cargar();
  return { desmontar: () => cargador.apagar() };
}
