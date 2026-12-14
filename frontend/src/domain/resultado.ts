// Resultado de la decisión (A3): cuatro situaciones. Nadie decide dos veces.
export type Resultado =
  | { tipo: "aprobada"; folio: string }
  | { tipo: "rechazada" }
  | { tipo: "llego_tarde" }
  | { tipo: "transferida" }
  | {
      tipo: "ya_decidida";
      decision: "aprobada" | "rechazada" | "transferida";
      /** Solo si la decisión previa fue aprobar. */
      folio?: string;
      /** Texto completo del tablero: «Hoy · 10:42, por otra persona de la mesa». */
      cuando: string;
    };
