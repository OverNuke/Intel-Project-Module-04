// Rótulo de las pantallas con datos de ejemplo. Va una sola vez por pantalla, junto al título.
import { html, type Seguro } from "../core/html.ts";
import { ROTULO_FUERA_DE_V1 } from "../ejemplos/fuera-de-v1.ts";

export const rotuloFueraDeV1 = (): Seguro => html`<span class="chip">${ROTULO_FUERA_DE_V1}</span>`;
