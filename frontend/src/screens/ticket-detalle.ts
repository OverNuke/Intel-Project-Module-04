// Detalle de un ticket propio. Sale de `GET /api/hilos` (la lista de la cuenta): un id que no está ahí, ajeno o
// inexistente, es 404 (ODD, mapa de pantallas). Límite: la lista trae las 50 más recientes.
import type { Api, SolicitudPropia } from "../api/api.ts";
import { cargadorDeTickets, cuerpoDeCarga, type CargaDeTickets, type TextosDeCarga } from "../components/carga-de-tickets.ts";
import { filasDatos } from "../components/fila-datos.ts";
import { fragmentos } from "../components/mensaje.ts";
import { pastillaDe, situacionDeSolicitud, SIN_REFERENCIA, tituloDe } from "../components/ticket.ts";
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
    ...(s.cerradoEn ? [{ icono: "circle-check", etiqueta: "Cerrado el", valor: formatearFechaLimite(s.cerradoEn, "tarjeta") }] : []),
  ];
  const solucion = s.solucion
    ? html`<div class="card rcard"><h2 class="t-section sin-margen">Solución</h2><p class="sin-margen">${fragmentos(s.solucion)}</p></div>`
    : "";
  return html`<div class="row">${pastillaDe(s)}</div><h1 class="t-title sin-margen" id="detalle-t" tabindex="-1">${tituloDe(s)}</h1><p class="sin-margen">${situacionDeSolicitud(s).explicacion}</p><div class="card">${filasDatos(filas, "datos-tarjeta")}</div>${solucion}<div class="row"><a class="btn btn-primary" href="/chat/${encodeURIComponent(s.id)}">${icono("message-square-text")}Abrir conversación</a></div>`;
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
    // Cargando o con error también hay título: da nombre a la pantalla y recibe el foco (también tras «Reintentar»).
    cuerpoEl.innerHTML = html`<h1 class="t-title sin-margen" id="detalle-t" tabindex="-1">Detalle del ticket</h1>${cuerpoDeCarga(carga, TEXTOS, () => html``)}`.valor;
    cuerpoEl.querySelector<HTMLElement>("#detalle-t")?.focus();
  });
  contenedor.addEventListener("click", (e) => {
    if ((e.target as HTMLElement).closest('[data-accion="reintentar"]')) void cargador.cargar();
  });
  void cargador.cargar();
  return { desmontar: () => cargador.apagar() };
}
