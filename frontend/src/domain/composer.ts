// Reglas del campo de mensaje (encargo §7). Funciones puras: la pantalla solo las aplica.

export const MOTIVO_VACIO = "Escribe un mensaje para enviar";
export const MOTIVO_CERRADO = "Hilo cerrado";
export const MOTIVO_ADJUNTO = "PNG o JPG · hasta 5 MB";
// Textos que NO están en el canvas: aprobados por Keff (preguntas abiertas del frontend, Q-31; fuera del repo).
export const MOTIVO_SIN_ADJUNTOS = "Desactivado por privacidad";
export const MOTIVO_SIN_DETENER = "No se puede detener una respuesta en curso";
// Textos nuevos aprobados por Keff el 2026-12-07 (preguntas abiertas del frontend, Q-34; fuera del repo).
export const MAX_MENSAJE = 4000;
export const MOTIVO_LARGO = `Tu mensaje supera los ${MAX_MENSAJE} caracteres. Acórtalo para enviarlo.`;
export const AVISO_INTERRUMPIDO = "Esta conversación se interrumpió. Recarga la página para ver cómo quedó.";
export const MAX_ADJUNTO_BYTES = 5 * 1024 * 1024;
const TIPOS_ADJUNTO = ["image/png", "image/jpeg"];

export type AccionDeTeclado = "enviar" | "nueva_linea" | "detener" | null;

export interface TeclaPulsada {
  key: string;
  shiftKey: boolean;
  isComposing: boolean;
}

/** Enter envía; Mayús + Enter agrega una línea; Esc detiene solo mientras Ariadna trabaja. */
export function accionDeTeclado(tecla: TeclaPulsada, trabajando: boolean): AccionDeTeclado {
  if (tecla.key === "Escape") return trabajando ? "detener" : null;
  if (tecla.key !== "Enter" || tecla.isComposing) return null;
  if (tecla.shiftKey) return "nueva_linea";
  return trabajando ? null : "enviar";
}

/** Motivo por el que «Enviar» está deshabilitado, o `null` si se puede enviar. */
export function motivoEnvioDeshabilitado(estado: { texto: string; cerrado: boolean }): string | null {
  if (estado.cerrado) return MOTIVO_CERRADO;
  const limpio = estado.texto.trim();
  if (limpio === "") return MOTIVO_VACIO;
  // El servidor cuenta caracteres, no unidades UTF-16: un emoji cuenta como uno.
  if ([...limpio].length > MAX_MENSAJE) return MOTIVO_LARGO;
  return null;
}

export type ResultadoAdjunto = { ok: true } | { ok: false; motivo: string };

/** PNG o JPG, hasta 5 MB (5 MB exactos se aceptan). */
export function validarAdjunto(archivo: { name: string; type: string; size: number }): ResultadoAdjunto {
  if (!TIPOS_ADJUNTO.includes(archivo.type) || archivo.size > MAX_ADJUNTO_BYTES) {
    return { ok: false, motivo: MOTIVO_ADJUNTO };
  }
  return { ok: true };
}
