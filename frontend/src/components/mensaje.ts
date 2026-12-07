// Mensaje de chat. Estados: del usuario («Tú», a la derecha) y de Ariadna; con etiqueta opcional
// («Problema técnico», «No se procesó»). El texto del usuario se escapa siempre (BR-10).
import type { Seguro } from "../core/html.ts";
import { crudo, escapar, html } from "../core/html.ts";
import type { Fragmento, Mensaje } from "../domain/index.ts";
import { pastilla } from "./pastilla.ts";
import { marcaDeDato } from "./chip.ts";

export function fragmentos(contenido: readonly Fragmento[]): Seguro {
  return crudo(
    contenido
      .map((f) => {
        if (typeof f === "string") return escapar(f);
        if ("marca" in f) return marcaDeDato(f.marca).valor;
        if ("folio" in f) return html`<span class="t-id">${f.folio}</span>`.valor;
        return html`<a href="tel:${f.telefono}">${f.telefono}</a>`.valor;
      })
      .join(""),
  );
}

export function mensajeChat(m: Mensaje, esNuevo = false): Seguro {
  const claseMensaje = `msg${m.autor === "usuario" ? " msg--user" : ""}${esNuevo ? " is-new" : ""}`;
  const quien = m.autor === "usuario" ? "Tú" : "Ariadna";
  const etiqueta = m.etiqueta
    ? html`<span class="etiqueta-mensaje">${pastilla({ tono: m.etiqueta.tono, icono: m.etiqueta.icono, texto: m.etiqueta.texto })}</span>`
    : "";
  return html`<div class="${claseMensaje}" data-mensaje="${m.id}"><span class="msg-who">${quien}</span><span class="msg-text">${fragmentos(m.contenido)}</span>${etiqueta}</div>`;
}
