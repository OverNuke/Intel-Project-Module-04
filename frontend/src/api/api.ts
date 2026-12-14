// Contrato del frontend con el backend (ver docs/api-contract.md). Lo implementan `http-api.ts` (el cliente real,
// el único en producción) y `mock-api.ts` (doble de prueba, solo en desarrollo).
import type { Ajuste, Borrador, CatalogoDeFormulario, DatosDeFormulario, EstadoDeHilo, Fragmento, Hilo, Metricas, Resultado, ResultadoDeCierre, Solicitud, TicketDetalle, TicketResumen } from "../domain/index.ts";

export type Rol = "usuario" | "ti" | "supervisor";

/** La sesión que devuelve la API (SDD 007): nunca trae la clave ni el id interno. `expiraEn` es una fecha con zona. */
export interface Sesion {
  nombre: string;
  correo: string;
  rol: Rol;
  expiraEn: string;
}

/** Una solicitud propia de `GET /api/hilos`: sin texto de mensajes ni datos de contacto. */
export interface SolicitudPropia {
  id: string;
  estado: EstadoDeHilo;
  /** Referencia provisional (PROV-…) mientras no hay folio. */
  referencia?: string;
  /** El folio solo existe después de aprobar (BR-11). */
  folio?: string;
  /** Resumen del borrador, ya enmascarado; `null` si todavía no hay borrador. */
  resumen: string | null;
  actualizadoEn: string;
  /** Solo si TI ya cerró el ticket (spec 008). */
  cerradoEn?: string;
  solucion?: Fragmento[];
}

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

export interface Capacidades {
  detener: boolean;
  adjuntar: boolean;
  /** El id del hilo debe ser un UUID: una URL con otra cosa abre un hilo nuevo. */
  hiloConUuid: boolean;
}

export interface Api {
  /** Lo que este cliente puede hacer: la pantalla desactiva el resto. */
  readonly capacidades: Capacidades;
  /** Borradores que esperan decisión, el que vence antes primero. */
  listarPorAprobar(): Promise<Solicitud[]>;
  /** `null` si el borrador no existe. */
  leerBorrador(id: string): Promise<Borrador | null>;
  /** Una sola decisión por borrador: la segunda devuelve `ya_decidida`. */
  /** `ajuste` only for a manually filled draft: the server rejects it on any other one. */
  aprobar(id: string, ajuste?: Ajuste): Promise<Resultado>;
  rechazar(id: string): Promise<Resultado>;
  /** Resultado ya registrado para el borrador, o `null` si todavía no se decide. */
  leerResultado(id: string): Promise<Resultado | null>;
  leerHilo(hilo: string): Promise<Hilo>;
  enviarMensaje(hilo: string, texto: string, opciones?: OpcionesDeEnvio): Promise<Hilo>;
  detener(hilo: string): Promise<Hilo>;
  adjuntar(hilo: string, archivo: ArchivoAdjunto): Promise<{ nombre: string }>;
  /** Categories and fields of the manual form (SDD 015). */
  leerCatalogo(): Promise<CatalogoDeFormulario>;
  /** Files the request in a new thread and returns it. Throws `ErrorDeFormulario` when the server rejects it. */
  enviarFormulario(hiloOrigen: string, datos: DatosDeFormulario): Promise<Hilo>;
  /** Cuenta y sesión (SDD 007). Lanza `ErrorDeAcceso` con `credenciales_invalidas` o `demasiados_intentos`. */
  iniciarSesion(correo: string, clave: string): Promise<Sesion>;
  /** `null` si no hay sesión. No cuenta como actividad: no alarga la sesión. */
  sesionActual(): Promise<Sesion | null>;
  /** Cuenta como actividad: alarga la sesión hasta el tope de 8 h. */
  renovarSesion(): Promise<Sesion>;
  cerrarSesion(): Promise<void>;
  /** Las solicitudes de la cuenta, la más reciente primero. */
  listarMisSolicitudes(): Promise<SolicitudPropia[]>;
  /** Tickets registrados, el más reciente primero (solo TI, spec 008). */
  listarTickets(): Promise<TicketResumen[]>;
  /** Cifras agregadas del agente; solo para el rol supervisor (SDD 016). */
  leerMetricas(): Promise<Metricas>;
  /** `null` si el folio no existe. */
  leerTicket(folio: string): Promise<TicketDetalle | null>;
  /** Definitivo: un segundo cierre devuelve `ya_cerrado` y no cambia nada. */
  cerrarTicket(folio: string, solucion: string): Promise<ResultadoDeCierre>;
}

export class ErrorDeApi extends Error {
  /** Código `error` del cuerpo de la respuesta (spec 006 §4), si el servidor lo mandó. */
  readonly codigoServidor: string | undefined;
  constructor(mensaje: string, codigo?: string) {
    super(mensaje);
    this.name = "ErrorDeApi";
    this.codigoServidor = codigo;
  }
}

/** A rejected manual form: `campos` are the field names the server wants fixed. */
export class ErrorDeFormulario extends ErrorDeApi {
  constructor(
    codigo: string | undefined,
    readonly campos: readonly string[],
  ) {
    super("La API rechazó el formulario", codigo);
    this.name = "ErrorDeFormulario";
  }
}

export type CodigoDeAcceso = "credenciales_invalidas" | "sin_sesion" | "sin_acceso" | "demasiados_intentos";

/** Errores de identidad de la API (401, 403, 429). Siguen siendo `ErrorDeApi`: lo que ya los atrapa sigue sirviendo. */
export class ErrorDeAcceso extends ErrorDeApi {
  constructor(
    mensaje: string,
    readonly codigo: CodigoDeAcceso,
    /** Segundos que pide esperar `Retry-After` (solo con `demasiados_intentos`). */
    readonly esperaSegundos?: number,
  ) {
    super(mensaje);
    this.name = "ErrorDeAcceso";
  }
}
