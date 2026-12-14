// Hilo del chat y su máquina de estados.
//
// IMPORTANTE (preguntas abiertas del frontend, Q-21; fuera del repo): el canvas muestra 17 situaciones pero no las transiciones. Las que
// están aquí son las que necesita el frontend para pintar cada situación; no son la lógica de Ariadna.
// Qué mensaje es una emergencia, un escalamiento o una prioridad crítica lo decide el backend
// (BR-5, BR-13, BR-15, BR-18); el frontend solo recibe el resultado.
import type { Fragmento } from "./borrador.ts";
import type { Mensaje } from "./mensaje.ts";
import type { Prioridad } from "./solicitud.ts";
import { ESTADO_DE_TARJETA, NOTA, textoEmergencia, textoEscalamiento } from "./textos.ts";

export const ESTADOS_DE_HILO = [
  "procesando",
  "seguimiento",
  "en_revision",
  "aprobada",
  "rechazada",
  "sin_respuesta_24h",
  "emergencia",
  "escalamiento",
  "prioridad_critica",
  "preguntas_agotadas",
  "pidio_persona",
  "confidencial",
  "falla_modelo",
  "area_distinta",
  "fuera_de_alcance",
  "bloqueado",
  "hilo_cerrado",
] as const;
export type EstadoDeHilo = (typeof ESTADOS_DE_HILO)[number];

export type AvisoFijoTipo = "emergencia" | "escalamiento";

/** Datos que el backend aporta para completar los textos fijos. */
export interface DatosDeHilo {
  /** `{numero_interno}` del aviso de emergencia. */
  extensionEmergencias: string;
  /** `{tipo}` y `{contacto}` del aviso de escalamiento. */
  escalamiento?: { tipo: string; contacto: string };
  /** De la solicitud en revisión o registrada. */
  referencia?: string;
  folio?: string;
  prioridad?: Prioridad;
  fechaLimite?: string;
  /** A2-Usuario: el chat muestra la tarjeta «Borrador de tu solicitud» con «Abrir borrador». */
  borradorEnChat?: boolean;
  /** SDD 015: the model failed, so the request can be filled in by hand. */
  formularioDisponible?: boolean;
  /** Con aviso fijo: `false` si el aviso a la persona NO se pudo enviar (D-17, P-8). */
  avisado?: boolean;
}

export interface Hilo {
  id: string;
  estado: EstadoDeHilo;
  /** Estado previo a «procesando», para poder detener. */
  anterior?: EstadoDeHilo;
  mensajes: Mensaje[];
  /** Opciones de respuesta (pastillas) de la pregunta de seguimiento. */
  opciones: string[];
  /** Aviso fijo: una vez que aparece, no se quita (BR-15). */
  avisoFijo?: AvisoFijoTipo;
  datos: DatosDeHilo;
}

export const DATOS_POR_OMISION: DatosDeHilo = { extensionEmergencias: "5100" };

export function hiloVacio(id: string, datos: DatosDeHilo = DATOS_POR_OMISION): Hilo {
  return { id, estado: "seguimiento", mensajes: [], opciones: [], datos };
}

export type EventoHilo =
  | { tipo: "mensaje_enviado" }
  | { tipo: "resultado"; estado: EstadoDeHilo }
  | { tipo: "respuesta"; hilo: Hilo }
  | { tipo: "detenido" };

function avisoDe(estado: EstadoDeHilo): AvisoFijoTipo | undefined {
  return estado === "emergencia" || estado === "escalamiento" ? estado : undefined;
}

/** Transición pura. Invariantes: un hilo cerrado no se reabre; un aviso fijo no se quita (BR-15). */
export function aplicarEvento(hilo: Hilo, evento: EventoHilo): Hilo {
  if (hilo.estado === "hilo_cerrado" && evento.tipo !== "respuesta") return hilo;
  switch (evento.tipo) {
    case "mensaje_enviado":
      return hilo.estado === "procesando" ? hilo : { ...hilo, anterior: hilo.estado, estado: "procesando" };
    case "resultado":
      return { ...hilo, estado: evento.estado, avisoFijo: avisoDe(evento.estado) ?? hilo.avisoFijo };
    case "respuesta":
      return { ...evento.hilo, avisoFijo: evento.hilo.avisoFijo ?? avisoDe(evento.hilo.estado) ?? hilo.avisoFijo };
    case "detenido":
      return hilo.estado === "procesando" ? { ...hilo, estado: hilo.anterior ?? "seguimiento", anterior: undefined } : hilo;
  }
}

// ---- Vista: lo que la pantalla pinta para un hilo -------------------------------------------------

export interface EstadoVisual {
  tono: "info" | "neutral" | "warning" | "success";
  icono: string;
  texto: string;
}

export type TarjetaVista =
  | { tipo: "provisional"; referencia: string; estado: EstadoVisual; nota: string }
  | { tipo: "folio"; folio: string; prioridad: Prioridad; fechaLimite: string; estado: EstadoVisual };

export interface AvisoVista {
  tipo: AvisoFijoTipo;
  /** Emergencia: error. Escalamiento: advertencia (tableros B-Emergencia y B-Escalamiento). */
  tono: "error" | "warning";
  titulo: string;
  icono: string;
  contenido: Fragmento[];
}

export interface VistaHilo {
  aviso?: AvisoVista;
  /** Referencia del borrador que el usuario puede abrir en solo lectura. */
  borrador?: { referencia: string };
  mensajes: Mensaje[];
  tarjeta?: TarjetaVista;
  opciones: string[];
  trabajando: boolean;
  cerrado: boolean;
}

function conEtiqueta(mensajes: Mensaje[], autor: Mensaje["autor"], etiqueta: NonNullable<Mensaje["etiqueta"]>): Mensaje[] {
  const copia = mensajes.map((m) => ({ ...m }));
  for (let i = copia.length - 1; i >= 0; i--) {
    const m = copia[i];
    if (m && m.autor === autor) {
      m.etiqueta = etiqueta;
      break;
    }
  }
  return copia;
}

function tarjetaDe(hilo: Hilo): TarjetaVista | undefined {
  const { datos } = hilo;
  switch (hilo.estado) {
    case "en_revision":
      return datos.referencia
        ? { tipo: "provisional", referencia: datos.referencia, estado: { tono: "info", icono: "clock", texto: ESTADO_DE_TARJETA.enRevision }, nota: NOTA.enRevision }
        : undefined;
    case "rechazada":
      return datos.referencia
        ? { tipo: "provisional", referencia: datos.referencia, estado: { tono: "neutral", icono: "circle-x", texto: ESTADO_DE_TARJETA.rechazada }, nota: NOTA.rechazada }
        : undefined;
    case "sin_respuesta_24h":
      return datos.referencia
        ? { tipo: "provisional", referencia: datos.referencia, estado: { tono: "warning", icono: "clock-alert", texto: ESTADO_DE_TARJETA.sinRespuesta24h }, nota: NOTA.sinRespuesta24h }
        : undefined;
    case "aprobada":
      return datos.folio && datos.prioridad && datos.fechaLimite
        ? { tipo: "folio", folio: datos.folio, prioridad: datos.prioridad, fechaLimite: datos.fechaLimite, estado: { tono: "success", icono: "circle-check", texto: ESTADO_DE_TARJETA.aprobada } }
        : undefined;
    default:
      return undefined;
  }
}

function avisoVista(hilo: Hilo): AvisoVista | undefined {
  const avisado = hilo.datos.avisado !== false;
  if (hilo.avisoFijo === "emergencia") {
    return { tipo: "emergencia", tono: "error", titulo: "Emergencia", icono: "octagon-alert", contenido: textoEmergencia(hilo.datos.extensionEmergencias, avisado) };
  }
  if (hilo.avisoFijo === "escalamiento" && hilo.datos.escalamiento) {
    const { tipo, contacto } = hilo.datos.escalamiento;
    return { tipo: "escalamiento", tono: "warning", titulo: "Escalamiento", icono: "triangle-alert", contenido: [textoEscalamiento(tipo, contacto, avisado)] };
  }
  return undefined;
}

export function vistaDeHilo(hilo: Hilo): VistaHilo {
  let mensajes = hilo.mensajes;
  if (hilo.estado === "falla_modelo") mensajes = conEtiqueta(mensajes, "ariadna", { tono: "warning", icono: "triangle-alert", texto: "Problema técnico" });
  if (hilo.estado === "bloqueado") mensajes = conEtiqueta(mensajes, "usuario", { tono: "neutral", icono: "triangle-alert", texto: "No se procesó" });
  return {
    aviso: avisoVista(hilo),
    borrador: hilo.datos.borradorEnChat && hilo.datos.referencia ? { referencia: hilo.datos.referencia } : undefined,
    mensajes,
    tarjeta: hilo.datos.borradorEnChat ? undefined : tarjetaDe(hilo),
    opciones: hilo.estado === "seguimiento" ? hilo.opciones : [],
    trabajando: hilo.estado === "procesando",
    cerrado: hilo.estado === "hilo_cerrado",
  };
}


/** `GET /api/catalogo`: what the manual form asks for. Names and limits come from the server. */
export interface CatalogoDeFormulario {
  categorias: Array<{ categoria: string; subcategoria: string; campos: Array<{ nombre: string; etiqueta: string }>; requeridos: string[] }>;
  generales: Array<{ nombre: string; etiqueta: string; largo: number }>;
  largoDeCampo: number;
}

/** What the person fills in. No priority, impact or urgency: TI sets them when deciding. */
export interface DatosDeFormulario {
  categoria: string;
  subcategoria: string;
  valores: Record<string, string>;
}
