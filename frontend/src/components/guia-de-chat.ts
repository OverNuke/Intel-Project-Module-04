// Lo que ve quien abre un chat nuevo (textos Q-46 y Q-47, aprobados por Keff): qué puede pedir, cómo sigue y qué no
// escribir; y el estado mientras carga la conversación. Usa `alert tone-info` con `role="note"`: informa, no interrumpe.
// No promete aprobación: la mesa de TI decide (BR-11) y la prioridad crítica pasa a una persona (SRS §1.1).
import type { Seguro } from "../core/html.ts";
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";

export function guiaDeChatNuevo(): Seguro {
  return html`<div class="alert tone-info guia-chat" role="note">${icono("info")}<div class="guia-chat__texto"><p class="t-strong">Cuéntame qué necesitas de TI, con tus palabras. Por ejemplo: "No puedo conectarme a la VPN" o "Necesito instalar un programa".</p><p>Te haré preguntas cortas, una a la vez. Cuando tu solicitud esté completa, la mesa de TI decide si se registra, en un máximo de 24 h. Si es de prioridad crítica, la paso de inmediato a una persona.</p><p>No escribas contraseñas.</p></div></div>`;
}

export function cargandoConversacion(): Seguro {
  return html`<p class="note sin-margen" role="status"><span class="girando">${icono("rotate-cw", "16")}</span>Cargando la conversación…</p>`;
}
