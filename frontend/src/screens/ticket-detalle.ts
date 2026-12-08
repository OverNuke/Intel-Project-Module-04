// Detalle de un ticket propio. Sale de `GET /api/hilos` (la lista de la cuenta): un id que no está ahí, ajeno o
// inexistente, es 404 (ODD, mapa de pantallas). Límite: la lista trae las 50 más recientes.
import type { Api, SolicitudPropia } from "../api/api.ts";
import { cargadorDeTickets, cuerpoDeCarga, type CargaDeTickets, type TextosDeCarga } from "../components/carga-de-tickets.ts";
import { filasDatos } from "../components/fila-datos.ts";
import { pastillaDe, situacionDe, SIN_REFERENCIA, tituloDe } from "../components/ticket.ts";
import { html, type Seguro } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import { mostrarNoEncontrada, type PantallaMontada, type Parametros } from "../core/router.ts";
import { formatearFechaLimite } from "../domain/fechas.ts";

const TEXTOS: TextosDeCarga = { cargando: "Cargando el ticket…", error: "No pudimos cargar el ticket.", vacio: "" };

function cuerpo(s: SolicitudPropia): Seguro {
  const filas = [
    { icono: "tag", etiqueta: "Referencia", valor: s.referencia ?? SIN_REFERENCIA },
    ...(s.folio ? [{ icono: "ticket", etiqueta: "Folio", valor: s.folio }] : []),
    { icono: "calendar-clock", etiqueta: "Última actualización", valor: formatearFechaLimite(s.actualizadoEn, "tarjeta") },
  ];
  return html`<div class="row">${pastillaDe(s.estado)}</div><h1 class="t-title sin-margen" id="detalle-t" tabindex="-1">${tituloDe(s)}</h1><p class="sin-margen">${situacionDe(s.estado).explicacion}</p><div class="card">${filasDatos(filas)}</div><div class="row"><a class="btn btn-primary" href="/chat/${encodeURIComponent(s.id)}">${icono("message-square-text")}Abrir conversación</a></div>`;
}

export function montarDetalle(contenedor: HTMLElement, params: Parametros, api: Api): PantallaMontada {
  contenedor.innerHTML = html`<div class="pagina"><main class="fondo"><div><a class="btn btn-ghost" href="/tickets">${icono("arrow-left")}Mis tickets</a></div><div class="fondo" data-cuerpo></div></main></div>`.valor;
  const cuerpoEl = contenedor.querySelector<HTMLElement>("[data-cuerpo]") as HTMLElement;
  const cargador = cargadorDeTickets(api, (carga: CargaDeTickets) => {
    if (carga.tipo === "ok") {
      const propio = carga.lista.find((s) => s.id === params.id);
      if (!propio) {
        void mostrarNoEncontrada();
        return;
      }
      cuerpoEl.innerHTML = cuerpo(propio).valor;
      cuerpoEl.querySelector<HTMLElement>("#detalle-t")?.focus();
      return;
    }
    cuerpoEl.innerHTML = cuerpoDeCarga(carga, TEXTOS, () => html``).valor;
  });
  contenedor.addEventListener("click", (e) => {
    if ((e.target as HTMLElement).closest('[data-accion="reintentar"]')) void cargador.cargar();
  });
  void cargador.cargar();
  return { desmontar: () => cargador.apagar() };
}
