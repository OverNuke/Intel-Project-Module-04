// Un ticket del Usuario tal como lo cuenta `GET /api/hilos`: situación, título y referencia. No hay prioridad, grupo
// ni plazo porque la API no los trae (supuesto A-1 del ODD); el folio solo existe después de aprobar (BR-11).
import type { SolicitudPropia } from "../api/api.ts";
import { html, type Seguro } from "../core/html.ts";
import { formatearFechaLimite } from "../domain/fechas.ts";
import type { EstadoDeHilo } from "../domain/index.ts";
import { ESTADO_DE_TARJETA } from "../domain/textos.ts";
import { fragmentos } from "./mensaje.ts";
import { pastilla, type TonoPastilla } from "./pastilla.ts";

/** Cómo se cuentan en el resumen de Inicio. */
export type GrupoDeTicket = "conversacion" | "revision" | "registrada" | "no_registrada";

export interface Situacion {
  grupo: GrupoDeTicket;
  etiqueta: string;
  tono: TonoPastilla;
  icono: string;
  /** Una línea para el detalle: qué significa esta situación. */
  explicacion: string;
}

const CONVERSACION: Situacion = { grupo: "conversacion", etiqueta: "En conversación", tono: "info", icono: "message-square-text", explicacion: "Ariadna sigue reuniendo los datos de tu solicitud." };
const REVISION: Situacion = { grupo: "revision", etiqueta: ESTADO_DE_TARJETA.enRevision, tono: "warning", icono: "clock", explicacion: "Una persona de TI revisará el borrador antes de registrarlo." };
const SIGUE_EN_REVISION: Situacion = { ...REVISION, etiqueta: ESTADO_DE_TARJETA.sinRespuesta24h };
const CON_UNA_PERSONA: Situacion = { grupo: "revision", etiqueta: "Atiende una persona", tono: "neutral", icono: "user", explicacion: "Una persona se encargará de este caso." };
const REGISTRADA: Situacion = { grupo: "registrada", etiqueta: ESTADO_DE_TARJETA.aprobada, tono: "success", icono: "circle-check", explicacion: "Tu solicitud quedó registrada. Guarda el folio para darle seguimiento." };
const NO_REGISTRADA: Situacion = { grupo: "no_registrada", etiqueta: ESTADO_DE_TARJETA.rechazada, tono: "error", icono: "circle-x", explicacion: "Esta solicitud no se registró." };
const CERRADA: Situacion = { grupo: "no_registrada", etiqueta: "Cerrada", tono: "neutral", icono: "circle-dashed", explicacion: "Esta conversación ya está cerrada y no generó un ticket." };

// Es un `Record` completo: si el backend agrega un estado, el compilador obliga a decidir su situación aquí.
const DE_ESTADO: Readonly<Record<EstadoDeHilo, Situacion>> = {
  procesando: CONVERSACION,
  seguimiento: CONVERSACION,
  en_revision: REVISION,
  sin_respuesta_24h: SIGUE_EN_REVISION,
  aprobada: REGISTRADA,
  rechazada: NO_REGISTRADA,
  emergencia: CON_UNA_PERSONA,
  escalamiento: CON_UNA_PERSONA,
  prioridad_critica: CON_UNA_PERSONA,
  preguntas_agotadas: CON_UNA_PERSONA,
  pidio_persona: CON_UNA_PERSONA,
  confidencial: CON_UNA_PERSONA,
  falla_modelo: CON_UNA_PERSONA,
  area_distinta: CERRADA,
  fuera_de_alcance: CERRADA,
  bloqueado: CERRADA,
  hilo_cerrado: CERRADA,
};

export const situacionDe = (estado: EstadoDeHilo): Situacion => DE_ESTADO[estado];

// Spec 008: el hilo sigue llegando como «aprobada»; que TI cerró el ticket lo dice `cerradoEn`. No es la situación
// «Cerrada» de arriba, que significa lo contrario (no generó un ticket). Sigue contando como registrada.
const TICKET_CERRADO: Situacion = { grupo: "registrada", etiqueta: "Ticket cerrado", tono: "neutral", icono: "circle-check", explicacion: "TI atendió tu solicitud y cerró el ticket." };
export const situacionDeSolicitud = (s: SolicitudPropia): Situacion => (s.cerradoEn ? TICKET_CERRADO : situacionDe(s.estado));

export const SIN_BORRADOR = "Solicitud en preparación";
export const SIN_REFERENCIA = "Sin referencia todavía";

/** El resumen del borrador (ya enmascarado por el backend); sin borrador, un título que no promete nada. */
export const tituloDe = (s: SolicitudPropia): string => s.resumen ?? SIN_BORRADOR;
/** El folio si ya existe; si no, la referencia provisional. */
export const referenciaDe = (s: SolicitudPropia): string => s.folio ?? s.referencia ?? SIN_REFERENCIA;
export const pastillaDe = (solicitud: SolicitudPropia): Seguro => {
  const s = situacionDeSolicitud(solicitud);
  return pastilla({ tono: s.tono, icono: s.icono, texto: s.etiqueta });
};
export const actualizadoEl = (s: SolicitudPropia): string => `Actualizado ${formatearFechaLimite(s.actualizadoEn, "tarjeta")}`;

/** Tarjeta de la lista. `nivel` es el del título según el encabezado que la precede (h1 → h2 → h3). */
export function tarjetaDeTicket(s: SolicitudPropia, nivel: 2 | 3): Seguro {
  const id = `ticket-${s.id}`;
  const enlace = html`<a class="rcard-title" id="${id}" href="/tickets/${encodeURIComponent(s.id)}">${tituloDe(s)}</a>`;
  const titulo = nivel === 2 ? html`<h2 class="t-body sin-margen">${enlace}</h2>` : html`<h3 class="t-body sin-margen">${enlace}</h3>`;
  const solucion = s.solucion ? html`<p class="t-meta sin-margen recorte-3"><span class="t-label">Solución:</span> ${fragmentos(s.solucion)}</p>` : "";
  return html`<article class="card rcard" aria-labelledby="${id}"><div class="rcard-top"><span class="t-id">${referenciaDe(s)}</span></div>${titulo}${solucion}<div class="rcard-foot">${pastillaDe(s)}<span class="t-meta">${actualizadoEl(s)}</span></div></article>`;
}
