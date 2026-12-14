// «Una vez al día» del aviso de datos personales del chat (auditoría de seguridad, T2; Q-44).
// Lo ÚNICO que se guarda en el navegador es la fecha del día en que se pulsó «Entendido» (AAAA-MM-DD, hora local):
// ni rol, ni sesión, ni texto del usuario (BR-9, P-2). Si el almacenamiento no se puede leer o escribir, o el valor no
// es la fecha de hoy, el aviso se muestra: es el valor por omisión.
import type { Reloj } from "./reloj.ts";

export const CLAVE_AVISO_DATOS = "ariadna.aviso-datos";

/** La fecha local de un instante, como AAAA-MM-DD. */
export function diaLocal(ms: number): string {
  const d = new Date(ms);
  const dos = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${dos(d.getMonth() + 1)}-${dos(d.getDate())}`;
}

/** `localStorage` puede lanzar al leerse (cookies bloqueadas, modo privado): sin almacén, se muestra el aviso. */
function almacenDelNavegador(): Storage | null {
  try {
    return globalThis.localStorage ?? null;
  } catch {
    return null;
  }
}

/** `true` solo si hoy ya se pulsó «Entendido» en este navegador. Cualquier fallo o duda es `false`. */
export function avisoDeDatosVisto(reloj: Reloj, almacen: Storage | null = almacenDelNavegador()): boolean {
  try {
    return almacen?.getItem(CLAVE_AVISO_DATOS) === diaLocal(reloj.ahora());
  } catch {
    return false;
  }
}

/** Recuerda que hoy ya se vio. Si no se puede guardar, no pasa nada: mañana (o la próxima visita) se muestra igual. */
export function recordarAvisoDeDatos(reloj: Reloj, almacen: Storage | null = almacenDelNavegador()): void {
  try {
    almacen?.setItem(CLAVE_AVISO_DATOS, diaLocal(reloj.ahora()));
  } catch {
    /* sin almacenamiento: se queda en el valor por omisión */
  }
}
