// Iconos: sprite SVG en línea (<use href="#i-nombre">), Lucide en contorno.
// Los 50 iconos del sistema vienen de `icons/simbolos-sistema.ts`; los 12 que usa el canvas y el sistema
// aún no tiene (PENDIENTES DE APROBACIÓN, preguntas abiertas del frontend, Q-07; fuera del repo) de `icons/simbolos-pendientes.ts`.
import { SIMBOLOS_SISTEMA } from "../icons/simbolos-sistema.ts";
import { SIMBOLOS_PENDIENTES } from "../icons/simbolos-pendientes.ts";
import { crudo, Seguro } from "./html.ts";

export const ICONOS_PENDIENTES_DE_APROBACION: readonly string[] = Object.keys(SIMBOLOS_PENDIENTES);

export function spriteSvg(): string {
  const simbolos = { ...SIMBOLOS_SISTEMA, ...SIMBOLOS_PENDIENTES };
  const cuerpo = Object.entries(simbolos)
    .map(([nombre, geometria]) => `<symbol id="i-${nombre}" viewBox="0 0 24 24">${geometria}</symbol>`)
    .join("");
  return `<svg xmlns="http://www.w3.org/2000/svg" class="sprite" aria-hidden="true" focusable="false">${cuerpo}</svg>`;
}

export function instalarSprite(): void {
  if (document.getElementById("sprite-iconos")) return;
  const contenedor = document.createElement("div");
  contenedor.id = "sprite-iconos";
  contenedor.innerHTML = spriteSvg();
  document.body.prepend(contenedor);
}

export type TamanoIcono = "md" | "16" | "24";

/** Icono decorativo: el significado siempre va en el texto que lo acompaña. */
export function icono(nombre: string, tamano: TamanoIcono = "md"): Seguro {
  const clase = tamano === "md" ? "icon" : `icon icon-${tamano}`;
  return crudo(`<svg class="${clase}" aria-hidden="true" focusable="false"><use href="#i-${nombre}"></use></svg>`);
}
