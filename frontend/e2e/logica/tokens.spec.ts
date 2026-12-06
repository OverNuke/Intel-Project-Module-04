import { expect, test } from "@playwright/test";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

// Búsqueda automática de valores de estilo fuera de los tokens (criterio de aceptación del encargo).
// Se revisa lo que escribe el proyecto: styles/app.css y el HTML de los componentes y pantallas.
// ds/ticketguia/ es copia exacta del sistema de diseño y no se toca.
const RAIZ = "src";

function archivos(dir: string, ext: string): string[] {
  return readdirSync(dir).flatMap((n) => {
    const ruta = join(dir, n);
    if (ruta.includes(join(RAIZ, "ds")) || ruta.includes(join(RAIZ, "icons"))) return [];
    return statSync(ruta).isDirectory() ? archivos(ruta, ext) : ruta.endsWith(ext) ? [ruta] : [];
  });
}
const sinComentarios = (css: string) => css.replace(/\/\*[\s\S]*?\*\//g, "");
// Los puntos de corte de @media no son valores de estilo y no pueden ser variables CSS.
const sinMedia = (css: string) => css.replace(/@media\s*\([^)]*\)/g, "@media");

test.describe("tokens", () => {
  const css = sinMedia(sinComentarios(["app.css", "galeria.css"].map((n) => readFileSync(join(RAIZ, "styles", n), "utf-8")).join("\n")));

  test("app.css y galeria.css no usan colores literales", () => {
    expect(css.match(/#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(|\boklch\(/g) ?? []).toEqual([]);
  });

  test("app.css y galeria.css no usan longitudes literales (solo tokens, 0, % y fr)", () => {
    expect(css.match(/(?<![\w-])-?\d*\.?\d+(px|rem|em|vh|vw|dvh|ch)\b/g) ?? []).toEqual([]);
  });

  test("app.css y galeria.css no escriben tipografía, sombras ni z-index a mano", () => {
    expect(css.match(/font-family\s*:\s*[^v;]*;|z-index\s*:\s*-?\d+|box-shadow\s*:\s*[^;]*\b\d+px/g) ?? []).toEqual([]);
  });

  test("tokens-ext.css solo declara los dos tamaños pendientes de aprobación", () => {
    const ext = sinComentarios(readFileSync(join(RAIZ, "styles", "tokens-ext.css"), "utf-8"));
    const nombres = [...ext.matchAll(/(--[\w-]+)\s*:/g)].map((m) => m[1]);
    expect(nombres).toEqual(["--size-modal-max", "--size-kv-label"]);
  });

  test("ningún componente ni pantalla escribe estilos en línea, salvo el ancho porcentual del esqueleto", () => {
    const usos = archivos(RAIZ, ".ts").flatMap((ruta) => {
      const fuente = readFileSync(ruta, "utf-8");
      return [...fuente.matchAll(/style="([^"]*)"/g)].map((m) => `${ruta}: ${m[1]}`);
    });
    expect(usos).toEqual([expect.stringMatching(/mesa\.ts: width:\$\{ancho\}$/)]);
  });

  test("los anchos del esqueleto son porcentajes", () => {
    const fuente = readFileSync(join(RAIZ, "screens", "mesa.ts"), "utf-8");
    const anchos = fuente.match(/RENGLONES_DE_ESQUELETO = \[([^\]]*)\]/)?.[1] ?? "";
    expect([...anchos.matchAll(/"([^"]+)"/g)].every((m) => /^\d+%$/.test(m[1] ?? ""))).toBe(true);
  });
});
