import type { Fragmento, MarcaDato } from "./borrador.ts";
import { MARCAS } from "./borrador.ts";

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

/** Convierte «[CLAVE]» en una marca, solo para las marcas conocidas: el backend ya enmascaró el dato (BR-9). */
export function fragmentosDeTexto(texto: string): Fragmento[] {
  const resultado: Fragmento[] = [];
  const re = new RegExp(String.raw`\[(${MARCAS.join("|")})\]`, "g");
  let desde = 0;
  for (const m of texto.matchAll(re)) {
    if (m.index > desde) resultado.push(texto.slice(desde, m.index));
    resultado.push({ marca: m[1] as MarcaDato });
    desde = m.index + m[0].length;
  }
  if (desde < texto.length) resultado.push(texto.slice(desde));
  return resultado.length ? resultado : [texto];
}

let contador = 0;
/** Mensaje creado en el cliente (el del usuario, antes de que el backend responda). */
export function crearMensaje(autor: Autor, contenido: Fragmento[]): Mensaje {
  return { id: `local-${++contador}`, autor, contenido };
}
