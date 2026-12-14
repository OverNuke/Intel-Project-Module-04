// Aviso informativo al abrir el chat (una vez al día, `core/aviso-datos.ts`). NO es el aviso fijo de emergencia
// (`aviso-fijo.ts`, BR-15): este se puede cerrar con «Entendido» y no lleva `role="alert"`.
// Las dos frases ya existían: la del login y la del SRS (§ escalamiento); no se escribe texto nuevo (Q-44).
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";
import { COMO_MEDIMOS, ENTORNO_DE_PRACTICA, NO_COMPARTIR } from "../domain/textos.ts";
import { alerta } from "./alerta.ts";
import { boton } from "./boton.ts";

export function avisoDeDatos(): Seguro {
  return html`<section class="aviso-datos" aria-label="Antes de escribir">${alerta({
    tono: "info",
    icono: "info",
    titulo: ENTORNO_DE_PRACTICA,
    detalle: NO_COMPARTIR,
    accion: boton({ variante: "secondary", texto: "Entendido", extra: { "data-accion": "entender-aviso" } }),
  })}<a class="link" href="/como-medimos" target="_blank" rel="noopener">${COMO_MEDIMOS.titulo}</a></section>`;
}
