// Tabla ordenable de «Solicitudes por aprobar» (A1) y su versión compacta en tarjetas (≤ 1100 px).
// Columnas: Referencia, Resumen, Categoría (se oculta a ≤ 1100), Prioridad (ordenable), Vence en (ordenable).
// Estados de la columna ordenable: sin orden (`aria-sort="none"`), ascendente, descendente.
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { Solicitud } from "../domain/index.ts";
import { pastilla, pastillaPorAprobar, pastillaPrioridad } from "./pastilla.ts";
import { slaVivo } from "./sla.ts";

export type ColumnaOrden = "prioridad" | "vence";
export type SentidoOrden = "ascendente" | "descendente";
export interface Orden {
  columna: ColumnaOrden;
  sentido: SentidoOrden;
}

const ICONO_ORDEN = { ninguno: "arrow-up-down", ascendente: "arrow-up", descendente: "arrow-down" } as const;

function encabezadoOrdenable(rotulo: string, columna: ColumnaOrden, orden: Orden): Seguro {
  const activo = orden.columna === columna;
  // aria-sort solo admite valores en inglés: none | ascending | descending.
  const sort = activo ? (orden.sentido === "ascendente" ? "ascending" : "descending") : "none";
  return html`<th scope="col" aria-sort="${sort}"><button type="button" class="th-sort" data-orden="${columna}">${rotulo}${icono(ICONO_ORDEN[activo ? orden.sentido : "ninguno"], "16")}</button></th>`;
}

function enlaceResumen(s: Solicitud, clase = "id-link enlace-resumen"): Seguro {
  return html`<button type="button" class="${clase}" data-abrir="${s.id}" title="${s.resumen}">${s.resumen}<span class="sr">, borrador ${s.referencia}</span></button>`;
}

export function tablaSolicitudes(lista: readonly Solicitud[], ahora: number, orden: Orden, activa?: string): Seguro {
  return html`<div class="tabla-scroll"><table class="table" aria-labelledby="lista-t"><caption class="sr">Solicitudes por aprobar, ordenadas por quién vence antes</caption><thead><tr><th scope="col">Referencia</th><th scope="col">Resumen</th><th scope="col" class="col-cat">Categoría</th>${encabezadoOrdenable("Prioridad", "prioridad", orden)}${encabezadoOrdenable("Vence en", "vence", orden)}<th scope="col">Estado</th><th scope="col"><span class="sr">Abrir</span></th></tr></thead><tbody>${lista.map(
    (s) => html`<tr class="fila-abrible${activa === s.id ? " fila-activa" : ""}" data-ref="${s.id}"><td><span class="t-id">${s.referencia}</span></td><td class="td-fill">${enlaceResumen(s)}</td><td class="col-cat">${s.categoria}</td><td>${pastillaPrioridad(s.prioridad)}</td><td>${slaVivo(s.venceEn, ahora)}</td><td>${pastillaPorAprobar()}</td><td class="td-actions"><span class="icono-fin" aria-hidden="true">${icono("chevron-right")}</span></td></tr>`,
  )}</tbody></table></div>`;
}

export function tarjetasSolicitudes(lista: readonly Solicitud[], ahora: number): Seguro {
  return html`<ul class="vista-tarjetas vista-tarjetas--mesa">${lista.map(
    (s) => html`<li class="card tarjeta-borrador" data-ref="${s.id}"><div class="row-between"><span class="t-id texto-apagado">${s.referencia}</span>${slaVivo(s.venceEn, ahora)}</div>${enlaceResumen(s, "id-link enlace-resumen")}<div class="row">${pastillaPrioridad(s.prioridad)}${pastillaPorAprobar()}</div></li>`,
  )}</ul>`;
}

export { pastilla };
