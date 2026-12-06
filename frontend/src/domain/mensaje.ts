import type { Fragmento } from "./borrador.ts";

export type Autor = "usuario" | "ariadna";

export interface EtiquetaMensaje {
  tono: "warning" | "neutral";
  icono: string;
  texto: string;
}

/** Un mensaje del hilo. Los de Ariadna tienen máximo 80 palabras y una sola pregunta (FR-24). */
export interface Mensaje {
  id: string;
  autor: Autor;
  contenido: Fragmento[];
  etiqueta?: EtiquetaMensaje;
}
