// Vigila cuánto le queda a la sesión. Dos minutos antes de `expiraEn` pide mostrar el aviso; al llegar a
// `expiraEn` pide comprobar con la API (la autoridad es el servidor, no este reloj). Se reprograma cada vez que la
// sesión cambia (inicio, renovación, cierre). Solo guarda temporizadores en memoria.
import type { Sesion } from "../api/api.ts";
import { alCambiarLaSesion, sesionActual } from "./sesion.ts";
import type { Reloj } from "./reloj.ts";

/** El aviso sale 2 minutos antes de que termine la sesión (SDD 007). */
export const AVISO_ANTES_MS = 2 * 60_000;

export interface OpcionesVigilancia {
  reloj: Reloj;
  /** Faltan `AVISO_ANTES_MS` o menos para el fin de la sesión. */
  alAvisar(sesion: Sesion): void;
  /** Llegó la hora de vencimiento: hay que preguntarle al servidor. */
  alVencer(): void;
  /** La sesión cambió o terminó: el aviso que estuviera abierto ya no vale. */
  alCambiar(): void;
}

/** `setTimeout` guarda su espera en 32 bits con signo: más allá de ~24,8 días da la vuelta y dispara antes de tiempo. */
export const ESPERA_MAXIMA_MS = 2 ** 31 - 1;

/** Devuelve cómo apagarla. */
export function iniciarVigilancia(o: OpcionesVigilancia): () => void {
  let temporizadores: ReturnType<typeof setTimeout>[] = [];

  /** Llama a `accion` cuando llegue `cuando` (ms del reloj); si falta más que el tope, espera por tramos. */
  const avisarEn = (cuando: number, accion: () => void): void => {
    const falta = cuando - o.reloj.ahora();
    if (falta > ESPERA_MAXIMA_MS) temporizadores.push(setTimeout(() => avisarEn(cuando, accion), ESPERA_MAXIMA_MS));
    else temporizadores.push(setTimeout(accion, Math.max(0, falta)));
  };

  const programar = (sesion: Sesion | null): void => {
    temporizadores.forEach(clearTimeout);
    temporizadores = [];
    o.alCambiar();
    if (!sesion) return;
    const vence = Date.parse(sesion.expiraEn);
    if (Number.isNaN(vence)) return;
    avisarEn(vence - AVISO_ANTES_MS, () => o.alAvisar(sesion));
    avisarEn(vence, () => o.alVencer());
  };

  const dejarDeEscuchar = alCambiarLaSesion(programar);
  programar(sesionActual());
  return () => {
    dejarDeEscuchar();
    temporizadores.forEach(clearTimeout);
  };
}
