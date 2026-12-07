// UUID para el hilo y para cada mensaje (spec 006 §2.1). `crypto.randomUUID` solo existe en contextos seguros
// (https o localhost): servido por http en una IP de la red hay que armarlo con `getRandomValues`.
export interface FuenteDeAzar {
  randomUUID?: () => string;
  getRandomValues(bytes: Uint8Array<ArrayBuffer>): Uint8Array<ArrayBuffer>;
}

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export function esUuid(texto: string): boolean {
  return UUID.test(texto);
}

export function nuevoUuid(fuente: FuenteDeAzar = crypto): string {
  if (fuente.randomUUID) return fuente.randomUUID();
  const b = fuente.getRandomValues(new Uint8Array(16));
  b[6] = ((b[6] ?? 0) & 0x0f) | 0x40; // versión 4
  b[8] = ((b[8] ?? 0) & 0x3f) | 0x80; // variante RFC 4122
  const h = Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}
