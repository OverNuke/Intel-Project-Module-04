// Las secciones de Ariadna, quién entra a cada una y cómo se llama (decisión 11 del sistema de diseño v1.5.2:
// todos levantan sus propios tickets; TI gestiona los de otros; solo Supervisor ve el seguimiento del agente).
import type { Rol } from "../api/api.ts";

export interface Seccion {
  clave: string;
  etiqueta: string;
  icono: string;
  ruta: string;
}

/** Las que ve cualquier rol (sus propios tickets y su equipo). */
export const SECCIONES_PROPIAS: readonly Seccion[] = [
  { clave: "inicio", etiqueta: "Inicio", icono: "house", ruta: "/inicio" },
  { clave: "tickets", etiqueta: "Mis tickets", icono: "ticket", ruta: "/tickets" },
  { clave: "necesitas", etiqueta: "¿Qué necesitas?", icono: "layout-grid", ruta: "/necesitas" },
  { clave: "equipo", etiqueta: "Mi equipo", icono: "laptop", ruta: "/equipo" },
];

export const SECCION_TI: Seccion = { clave: "ti", etiqueta: "Seguimiento de tickets", icono: "table-2", ruta: "/ti" };
export const SECCION_MESA: Seccion = { clave: "mesa", etiqueta: "Por aprobar", icono: "inbox", ruta: "/mesa/solicitudes" };
export const SECCION_SUPERVISOR: Seccion = { clave: "supervisor", etiqueta: "Seguimiento del agente", icono: "chart-column", ruta: "/supervisor" };

const DE_GESTION: Readonly<Record<Rol, readonly Seccion[]>> = {
  usuario: [],
  ti: [SECCION_TI, SECCION_MESA],
  supervisor: [SECCION_SUPERVISOR],
};

export const seccionesDe = (rol: Rol): Seccion[] => [...SECCIONES_PROPIAS, ...DE_GESTION[rol]];

/** Nombre con que «Sin acceso» llama a una sección que el rol no tiene. */
export const NOMBRE_PARA_SIN_ACCESO: Readonly<Record<string, string>> = {
  mesa: "Solicitudes por aprobar",
  ti: "Seguimiento de tickets",
  supervisor: "Seguimiento del agente",
};

/** ¿Puede este rol abrir esa ruta? Solo para decidir a dónde volver tras iniciar sesión; la autoridad es el backend. */
export function rutaPermitida(rol: Rol, ruta: string): boolean {
  if (ruta.startsWith("/mesa") || ruta.startsWith("/ti")) return rol === "ti";
  if (ruta.startsWith("/supervisor")) return rol === "supervisor";
  return true;
}
