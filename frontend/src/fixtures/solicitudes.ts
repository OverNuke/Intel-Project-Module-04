// Datos de ejemplo del canvas (tableros A1, A2). Son sintéticos (BR-12).
// Q-02: PROV-0039 es «Crítica» como en el canvas aunque el SRS dice que una crítica no pasa por aprobación
// (FR-32, D-05). Si Keff decide otro ejemplo, se cambia aquí (impacto, urgencia y prioridad juntos).
import type { Borrador, Prioridad } from "../domain/index.ts";
import { HORA_MS, MINUTO_MS } from "../domain/sla.ts";

export interface SolicitudDeEjemplo {
  referencia: string;
  categoria: string;
  resumen: string;
  prioridad: Prioridad;
  /** Cuánto falta para que venza el plazo, a partir del momento en que se crea la api simulada. */
  restanteMs: number;
}

export const SOLICITUDES_DE_EJEMPLO: readonly SolicitudDeEjemplo[] = [
  { referencia: "PROV-0039", categoria: "Servidores y almacenamiento", resumen: "[Servidores y almacenamiento] Carpeta compartida de Finanzas sin acceso — Edificio B, piso 2", prioridad: "Crítica", restanteMs: 52 * MINUTO_MS },
  { referencia: "PROV-0042", categoria: "Equipo de cómputo", resumen: "[Equipo de cómputo] Laptop no enciende tras actualización — Edificio B, piso 3", prioridad: "Alta", restanteMs: 130 * MINUTO_MS },
  { referencia: "PROV-0044", categoria: "Correo y colaboración", resumen: "[Correo y colaboración] Buzón lleno, no recibe correos — Dirección Jurídica", prioridad: "Alta", restanteMs: 220 * MINUTO_MS },
  { referencia: "PROV-0045", categoria: "Impresión y periféricos", resumen: "[Impresión y periféricos] Impresora no imprime — Piso 2, Contabilidad", prioridad: "Media", restanteMs: 555 * MINUTO_MS },
  { referencia: "PROV-0047", categoria: "Software estándar", resumen: "[Software estándar] Instalar PDF del catálogo — Recursos Humanos", prioridad: "Media", restanteMs: 17 * HORA_MS },
  { referencia: "PROV-0048", categoria: "Telefonía", resumen: "[Telefonía] Diadema sin audio en videollamadas — Atención a usuarios", prioridad: "Baja", restanteMs: 22 * HORA_MS },
];

export const FECHA_LIMITE_DE_EJEMPLO = "2026-12-06T10:00:00-06:00";

/** El canvas solo trae el detalle de PROV-0039. */
export function detalleDePROV0039(venceEn: string): Borrador {
  return {
    referencia: "PROV-0039",
    categoria: "Servidores y almacenamiento",
    subcategoria: "Carpeta compartida",
    impacto: "Alto",
    urgencia: "Alta",
    prioridad: "Crítica",
    fechaLimite: FECHA_LIMITE_DE_EJEMPLO,
    resumen: "[Servidores y almacenamiento] Carpeta compartida de Finanzas sin acceso — Edificio B, piso 2",
    descripcion: [
      { etiqueta: "Qué ocurre", valor: ["Nadie del área puede abrir la carpeta compartida de Finanzas; aparece «acceso denegado»."] },
      { etiqueta: "Dónde", valor: ["Edificio B, piso 2, extensión ", { marca: "EXT" }, "."] },
      { etiqueta: "Desde cuándo", valor: ["Desde hoy a las 8:30."] },
      { etiqueta: "Impacto", valor: ["El equipo de ", { marca: "NOMBRE" }, " no puede cerrar la conciliación del mes."] },
      { etiqueta: "Ya intentó", valor: null },
    ],
    venceEn,
  };
}

/** Los demás borradores: solo lo que muestra la lista; el resto es «No indicado» (preguntas abiertas del frontend, Q-22; fuera del repo). */
export function detalleParcial(s: SolicitudDeEjemplo, venceEn: string): Borrador {
  return {
    referencia: s.referencia,
    categoria: s.categoria,
    subcategoria: null,
    impacto: null,
    urgencia: null,
    prioridad: s.prioridad,
    fechaLimite: null,
    resumen: s.resumen,
    descripcion: ["Qué ocurre", "Dónde", "Desde cuándo", "Impacto", "Ya intentó"].map((etiqueta) => ({ etiqueta, valor: null })),
    venceEn,
  };
}
