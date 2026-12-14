// Sample manually filled draft for the mock API (`?escenario=manual`), with the shape the server returns.
import type { Borrador, OpcionDeDecision, Prioridad } from "../domain/index.ts";

export const ID_MANUAL = "PROV-0050";
export const RESUMEN_MANUAL = "[Red y VPN] No conecta la VPN desde casa";

const PAREJAS: Array<[string, string, Prioridad]> = [
  ["Alto", "Alta", "Crítica"], ["Alto", "Media", "Alta"], ["Alto", "Baja", "Media"],
  ["Medio", "Alta", "Alta"], ["Medio", "Media", "Media"], ["Medio", "Baja", "Baja"],
  ["Bajo", "Alta", "Media"], ["Bajo", "Media", "Baja"], ["Bajo", "Baja", "Baja"],
];
const OPCIONES: OpcionDeDecision[] = PAREJAS.map(([impacto, urgencia, prioridad]) => ({ impacto, urgencia, prioridad, transfiere: prioridad === "Crítica" }));

export function detalleManual(venceEn: string): Borrador {
  return {
    referencia: ID_MANUAL,
    categoria: "Red y VPN",
    subcategoria: "VPN",
    impacto: null,
    urgencia: null,
    prioridad: null,
    fechaLimite: null,
    resumen: RESUMEN_MANUAL,
    descripcion: [{ etiqueta: "Qué ocurre", valor: ["No conecta la VPN desde casa"] }, { etiqueta: "Ya intentó", valor: null }],
    venceEn,
    manual: true,
    opciones: OPCIONES,
    categorias: [{ categoria: "Red y VPN", subcategoria: "VPN" }],
  };
}
