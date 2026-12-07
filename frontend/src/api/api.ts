// Contrato del frontend con el backend (ver docs/api-contract.md). Hoy lo implementa `mock-api.ts`;
// cuando exista el backend, solo cambia la implementación de esta interfaz.
import type { Borrador, Hilo, Resultado, Solicitud } from "../domain/index.ts";

export interface ArchivoAdjunto {
  name: string;
  type: string;
  size: number;
}

export interface OpcionesDeEnvio {
  /** Nombres de los archivos adjuntos (PNG o JPG, hasta 5 MB). */
  adjuntos?: string[];
  /** Permite detener la espera («Detener», Esc). */
  signal?: AbortSignal;
}

export interface Api {
  /** Borradores que esperan decisión, el que vence antes primero. */
  listarPorAprobar(): Promise<Solicitud[]>;
  /** `null` si el borrador no existe. */
  leerBorrador(id: string): Promise<Borrador | null>;
  /** Una sola decisión por borrador: la segunda devuelve `ya_decidida`. */
  aprobar(id: string): Promise<Resultado>;
  rechazar(id: string): Promise<Resultado>;
  /** Resultado ya registrado para el borrador, o `null` si todavía no se decide. */
  leerResultado(id: string): Promise<Resultado | null>;
  leerHilo(hilo: string): Promise<Hilo>;
  enviarMensaje(hilo: string, texto: string, opciones?: OpcionesDeEnvio): Promise<Hilo>;
  detener(hilo: string): Promise<Hilo>;
  adjuntar(hilo: string, archivo: ArchivoAdjunto): Promise<{ nombre: string }>;
}

export class ErrorDeApi extends Error {
  constructor(mensaje: string) {
    super(mensaje);
    this.name = "ErrorDeApi";
  }
}
