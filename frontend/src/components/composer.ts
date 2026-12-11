// Campo de mensaje (composer). Plano: sin sombra. Enter envía, Mayús + Enter agrega una línea, sin pista de teclado.
// Estados: en reposo, con texto y adjunto, Ariadna trabajando («Detener», Esc), listo, hilo cerrado, chat oculto.
// «Enviar» deshabilitado lleva su motivo en un tooltip visible y para el lector de pantalla.
// A ≤ 767 px los botones pasan a solo icono con tooltip.
import type { Seguro } from "../core/html.ts";
import { atributos, html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import { MOTIVO_ADJUNTO, MOTIVO_CERRADO, MOTIVO_LARGO, MOTIVO_SIN_ADJUNTOS, MOTIVO_SIN_DETENER, motivoEnvioDeshabilitado } from "../domain/composer.ts";
import { TEXTO } from "../domain/index.ts";
import { NO_COMPARTIR } from "../domain/textos.ts";
import { botonIcono } from "./boton.ts";

let contadorDeMotivos = 0;

export interface EstadoCompositor {
  texto: string;
  cerrado: boolean;
  trabajando: boolean;
  chatOculto: boolean;
  /** Nombre de la captura adjunta, si hay. */
  adjunto?: string;
  /** `false` si el cliente de datos no lo permite: el control queda desactivado con su motivo. */
  puedeAdjuntar?: boolean;
  puedeDetener?: boolean;
}

/** Botón de pastilla del campo de mensaje: icono + texto (el texto se oculta a ≤ 767 px). */
function botonPastilla(o: { accion: string; etiqueta: string; icono: string; tooltip: string; ancla?: string; deshabilitado?: boolean; controla?: string; descripcion?: string }): Seguro {
  const idMotivo = o.descripcion ? `${o.descripcion}-${++contadorDeMotivos}` : undefined;
  return html`<button type="button"${atributos({
    class: "btn btn-secondary boton-compositor",
    "data-accion": o.accion,
    "aria-controls": o.controla,
    "aria-label": o.etiqueta,
    "aria-disabled": o.deshabilitado ? "true" : undefined,
    "aria-describedby": o.deshabilitado ? idMotivo : undefined,
    "data-tooltip": o.tooltip,
    "data-tip": o.ancla,
  })}>${icono(o.icono)}<span class="solo-escritorio">${o.etiqueta}</span>${o.deshabilitado && idMotivo ? html`<span class="sr" id="${idMotivo}">${o.tooltip}</span>` : ""}</button>`;
}

export function adjuntosCompositor(e: EstadoCompositor): Seguro {
  if (!e.adjunto) return html``;
  return html`<div role="group" aria-label="Archivos adjuntos" class="compositor__adjuntos"><span class="chip">${e.adjunto}${botonIcono({ etiqueta: `Quitar ${e.adjunto}`, icono: "x", tam: "16", tooltip: "Quitar", extra: { "data-accion": "quitar-adjunto" } })}</span></div>`;
}

export function barraCompositor(e: EstadoCompositor): Seguro {
  const motivo = motivoEnvioDeshabilitado({ texto: e.texto, cerrado: e.cerrado });
  const idMotivoEnviar = `motivo-enviar-${++contadorDeMotivos}`;
  const sinDetener = e.puedeDetener === false;
  const sinAdjuntar = e.puedeAdjuntar === false;
  const enviar = e.trabajando
    ? html`<button type="button"${atributos({
        class: "btn btn-secondary boton-enviar",
        "data-accion": "detener",
        "aria-label": "Detener",
        "aria-disabled": sinDetener ? "true" : undefined,
        "aria-describedby": sinDetener ? idMotivoEnviar : undefined,
        "data-tooltip": sinDetener ? MOTIVO_SIN_DETENER : "Detener (Esc)",
        "data-tip": "end",
      })}>${icono("square")}${sinDetener ? html`<span class="sr" id="${idMotivoEnviar}">${MOTIVO_SIN_DETENER}</span>` : ""}</button>`
    : html`<button type="button"${atributos({
        class: "btn btn-primary boton-enviar",
        "data-accion": "enviar",
        "aria-label": "Enviar",
        "aria-disabled": motivo ? "true" : undefined,
        "aria-describedby": motivo ? idMotivoEnviar : undefined,
        "data-tooltip": motivo ?? undefined,
        "data-tip": motivo ? "end" : undefined,
      })}>${icono("arrow-up")}${motivo ? html`<span class="sr" id="${idMotivoEnviar}">${motivo}</span>` : ""}</button>`;
  const nota = motivo === MOTIVO_LARGO ? html`<p class="note sin-margen" role="status">${icono("octagon-alert", "16")}${MOTIVO_LARGO}</p>` : "";
  return html`${nota}<div class="compositor__barra"><div class="row compositor__izquierda">${botonPastilla({
    accion: "alternar-chat", etiqueta: e.chatOculto ? "Mostrar chat" : "Ocultar chat", icono: e.chatOculto ? "eye" : "eye-off",
    tooltip: e.chatOculto ? "Mostrar chat" : "Ocultar chat", ancla: "start", controla: "hilo",
  })}${botonPastilla({
    accion: "adjuntar", etiqueta: "Adjuntar captura", icono: "paperclip", tooltip: e.cerrado ? MOTIVO_CERRADO : sinAdjuntar ? MOTIVO_SIN_ADJUNTOS : MOTIVO_ADJUNTO,
    ancla: sinAdjuntar ? "start" : undefined, deshabilitado: e.cerrado || sinAdjuntar, descripcion: "motivo-adjuntar",
  })}</div>${enviar}</div>`;
}

export function compositor(e: EstadoCompositor, idTexto = "mensaje"): Seguro {
  const cerrada = e.cerrado ? html`<p class="t-meta aviso-hilo-cerrado">${icono("lock", "16")}${TEXTO.hiloCerradoCampo}</p>` : "";
  return html`<div class="compositor-bloque">${cerrada}<div class="compositor"><div data-region="adjuntos">${adjuntosCompositor(e)}</div><label class="sr" for="${idTexto}">Mensaje</label><textarea${atributos({
    id: idTexto, class: "compositor__texto", rows: 2, placeholder: "Escribe tu mensaje", disabled: e.cerrado,
  })}>${e.texto}</textarea><div data-region="barra">${barraCompositor(e)}</div></div><output class="sr" aria-live="polite"></output><p class="t-meta compositor__aviso">${NO_COMPARTIR}</p></div>`;
}
