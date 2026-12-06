// Tooltip del sistema: se escribe con `data-tooltip` (y `data-tip` para anclarlo). Aparece al pasar el cursor
// y con el foco del teclado. Estados: oculto, visible (hover o foco).
import type { Seguro } from "../core/html.ts";
import { atributos } from "../core/html.ts";

export type AnclaTooltip = "start" | "end" | "right";

export function tooltip(texto: string, ancla?: AnclaTooltip): Seguro {
  return atributos({ "data-tooltip": texto, "data-tip": ancla });
}
