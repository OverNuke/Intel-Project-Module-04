// Aviso fijo (sticky) de emergencia y escalamiento. role="alert". El usuario no lo puede ocultar (BR-15):
// no tiene botón de cerrar y vive fuera de `#hilo`, así que «Ocultar chat» tampoco lo esconde.
// Estados: emergencia (tono error, siempre muestra el 911 y la extensión), escalamiento (tono warning).
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { AvisoVista } from "../domain/index.ts";
import { fragmentos } from "./mensaje.ts";

export function avisoFijo(a: AvisoVista): Seguro {
  return html`<section role="alert" aria-labelledby="aviso-titulo-${a.tipo}" class="aviso-fijo tone-${a.tono}"><div class="row aviso-fijo__titulo">${icono(a.icono)}<h2 id="aviso-titulo-${a.tipo}" class="t-section sin-margen">${a.titulo}</h2></div><p class="t-body aviso-fijo__texto">${fragmentos(a.contenido)}</p></section>`;
}
