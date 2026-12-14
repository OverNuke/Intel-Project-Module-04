// Borrador: lo que la mesa revisa (A2) y lo que el usuario ve en solo lectura (A2-Usuario).
// El borrador nunca lleva datos personales reales: aparecen como marcas (BR-9, BR-10).
import type { Prioridad } from "./solicitud.ts";

export const MARCAS = ["NOMBRE", "CORREO", "TEL", "EXT", "EMPLEADO", "RFC", "CURP", "NSS", "CLABE", "TARJETA", "CLAVE"] as const;
export type MarcaDato = (typeof MARCAS)[number];

/** Texto con marcas intercaladas, p. ej. «El equipo de [NOMBRE] no puede cerrar...». */
export type Fragmento = string | { marca: MarcaDato } | { folio: string } | { telefono: string };

/** Etiqueta legible de cada marca (para el lector de pantalla). Inferencia del encargo: por confirmar (Q-11). */
export const ETIQUETA_DE_MARCA: Readonly<Record<MarcaDato, string>> = {
  NOMBRE: "Nombre enmascarado",
  CORREO: "Correo enmascarado",
  TEL: "Teléfono enmascarado",
  EXT: "Extensión enmascarada",
  EMPLEADO: "Número de empleado enmascarado",
  RFC: "RFC enmascarado",
  CURP: "CURP enmascarada",
  NSS: "NSS enmascarado",
  CLABE: "CLABE enmascarada",
  TARJETA: "Tarjeta enmascarada",
  CLAVE: "Clave enmascarada",
};

export interface CampoDescripcion {
  /** «Qué ocurre», «Dónde», «Desde cuándo», «Impacto», «Ya intentó». */
  etiqueta: string;
  /** `null` = el borrador no trae el dato: se muestra «No indicado». */
  valor: Fragmento[] | null;
}

export interface Borrador {
  referencia: string;
  categoria: string;
  /** Los datos que el canvas no trae para un borrador son `null` y se muestran «No indicado» (Q-22). */
  subcategoria: string | null;
  impacto: string | null;
  urgencia: string | null;
  prioridad: Prioridad | null;
  /** ISO 8601, o `null` si no se conoce. */
  fechaLimite: string | null;
  resumen: string;
  descripcion: CampoDescripcion[];
  venceEn: string;
  /** SDD 015: filled by hand because the model was down. Only then come `opciones` and `categorias`. */
  manual?: boolean;
  /** Every impact and urgency pair with what the server computes for it. The client never copies the matrix. */
  opciones?: OpcionDeDecision[];
  /** Categories whose required fields are already filled (BR-2). */
  categorias?: Array<{ categoria: string; subcategoria: string }>;
}

export interface OpcionDeDecision {
  impacto: string;
  urgencia: string;
  prioridad: Prioridad;
  /** Critical or sensitive: not registered, no folio (D-05). */
  transfiere: boolean;
}
