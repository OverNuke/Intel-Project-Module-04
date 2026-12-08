// La sesión del navegador, SOLO en memoria. La cookie HttpOnly la maneja el navegador (el código no la ve) y el
// rol sale siempre de `GET /api/sesion`: nada de esto va a `localStorage` ni a `sessionStorage`. Un rol guardado
// en el cliente podría editarse; las puertas del cliente solo ahorran un viaje, la autoridad es el backend.
import type { Rol, Sesion } from "../api/api.ts";

export const NOMBRE_DE_ROL: Readonly<Record<Rol, string>> = { usuario: "Usuario", ti: "TI", supervisor: "Supervisor" };

let actual: Sesion | null = null;
let destino: string | null = null;
let expirada = false;
const oyentes = new Set<(sesion: Sesion | null) => void>();

export const sesionActual = (): Sesion | null => actual;
export const fijarSesion = (sesion: Sesion | null): void => {
  actual = sesion;
  oyentes.forEach((oyente) => oyente(sesion));
};
/** Avisa cuando la sesión cambia (inicio, renovación, cierre). Devuelve cómo dejar de escuchar. */
export function alCambiarLaSesion(oyente: (sesion: Sesion | null) => void): () => void {
  oyentes.add(oyente);
  return () => oyentes.delete(oyente);
}

/** A dónde volver después de iniciar sesión (solo rutas internas, nunca una URL que venga de fuera). */
export function recordarDestino(ruta: string): void {
  destino = ruta.startsWith("/") && !ruta.startsWith("//") ? ruta : null;
}
export function tomarDestino(): string | null {
  const d = destino;
  destino = null;
  return d;
}

/** La sesión terminó sola (401): «Inicia sesión» lo explica una vez. */
export function marcarExpirada(): void {
  expirada = true;
}
/** Solo mira: si la pantalla se monta dos veces seguidas, las dos deben mostrar la explicación. */
export const hayExpirada = (): boolean => expirada;
export function limpiarExpirada(): void {
  expirada = false;
}

/** Iniciales para el avatar: primera letra de las dos primeras palabras del nombre. */
export function iniciales(nombre: string): string {
  const letras = nombre.trim().split(/\s+/).slice(0, 2).map((p) => p.charAt(0).toUpperCase());
  return letras.join("") || "?";
}
