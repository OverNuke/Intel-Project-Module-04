// Plantillas de HTML con escape automático. El texto del usuario es un dato, nunca marcado ni instrucción
// (BR-10): todo valor interpolado se escapa salvo que sea un `Seguro` producido por un componente.

export class Seguro {
  constructor(readonly valor: string) {}
  toString(): string {
    return this.valor;
  }
}

const ESCAPES: Record<string, string> = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
export const escapar = (texto: string): string => texto.replace(/[&<>"']/g, (c) => ESCAPES[c] ?? c);

/** Marca un texto como HTML ya seguro (solo para HTML construido por los componentes). */
export const crudo = (valor: string): Seguro => new Seguro(valor);

function unir(valor: unknown): string {
  if (valor === null || valor === undefined || valor === false) return "";
  if (valor instanceof Seguro) return valor.valor;
  if (Array.isArray(valor)) return valor.map(unir).join("");
  return escapar(String(valor));
}

export function html(cadenas: TemplateStringsArray, ...valores: unknown[]): Seguro {
  let resultado = cadenas[0] ?? "";
  valores.forEach((v, i) => {
    resultado += unir(v) + (cadenas[i + 1] ?? "");
  });
  return new Seguro(resultado);
}

type ValorAtributo = string | number | boolean | undefined | null;

/** Atributos HTML: `true` escribe solo el nombre; `false`, `undefined` y `null` no escriben nada. */
export function atributos(attrs: Record<string, ValorAtributo>): Seguro {
  const partes: string[] = [];
  for (const [nombre, valor] of Object.entries(attrs)) {
    if (valor === undefined || valor === null || valor === false) continue;
    partes.push(valor === true ? nombre : `${nombre}="${escapar(String(valor))}"`);
  }
  return new Seguro(partes.length ? ` ${partes.join(" ")}` : "");
}

export const clases = (...nombres: (string | false | undefined | null)[]): string => nombres.filter(Boolean).join(" ");
