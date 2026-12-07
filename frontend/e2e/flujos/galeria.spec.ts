import { expect, test, type Page } from "@playwright/test";
import { build } from "vite";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, resolve } from "node:path";
import { NOMBRES_DE_COMPONENTES } from "../../src/screens/galeria-nombres.ts";

// Galería de componentes (`/dev/galeria`, solo en desarrollo): un caso de axe por componente y estado,
// en claro; el campo de mensaje además lleva sus celdas en oscuro dentro de la misma sección.
interface Violacion { id: string; impact: string | null; help: string; nodes: Array<{ target: unknown[] }> }
type ConAxe = { axe: { run(contexto?: unknown, opciones?: unknown): Promise<{ violations: Violacion[] }> } };

async function auditarSeccion(page: Page, nombre: string): Promise<string[]> {
  await page.addScriptTag({ path: resolve("node_modules/axe-core/axe.min.js") });
  const r = await page.evaluate(
    (selector) => (window as unknown as ConAxe).axe.run(document.querySelector(selector) as Element, { resultTypes: ["violations"] }),
    `[data-componente="${nombre}"]`,
  );
  return r.violations
    .filter((v) => v.impact === "serious" || v.impact === "critical")
    .map((v) => `${v.id} (${v.impact}): ${v.help} → ${v.nodes.map((n) => n.target.join(" ")).join(" | ")}`);
}

test("la galería muestra exactamente las secciones declaradas, con ids únicos", async ({ page }) => {
  await page.goto("/dev/galeria");
  await page.locator("[data-componente]").first().waitFor();
  const nombres = await page.locator("[data-componente]").evaluateAll((els) => els.map((e) => e.getAttribute("data-componente")));
  expect(nombres).toEqual([...NOMBRES_DE_COMPONENTES]);
  const repetidos = await page.evaluate(() => {
    const vistos = new Set<string>();
    const repetidos: string[] = [];
    document.querySelectorAll("[id]").forEach((e) => (vistos.has(e.id) ? repetidos.push(e.id) : vistos.add(e.id)));
    return repetidos;
  });
  expect(repetidos).toEqual([]);
});

for (const modo of ["claro", "oscuro"] as const) {
  test.describe(`axe por componente · ${modo}`, () => {
    // `campo-de-mensaje` ya trae sus seis estados en oscuro (celdas con data-mode); poner sus celdas claras dentro de una
    // raíz oscura es una combinación que la app no usa.
    for (const nombre of NOMBRES_DE_COMPONENTES.filter((n) => modo === "claro" || n !== "campo-de-mensaje")) {
      test(nombre, async ({ page }) => {
        await page.goto(`/dev/galeria?modo=${modo}`);
        await page.locator(`[data-componente="${nombre}"]`).waitFor();
        expect(await auditarSeccion(page, nombre)).toEqual([]);
      });
    }
  });
}

test("la galería no entra al paquete de producción", async () => {
  // Compilación de producción en proceso (API de Vite, sin lanzar un shell) a una carpeta que git ignora.
  const salida = join("test-results", "paquete-de-produccion");
  await build({ logLevel: "silent", build: { outDir: salida, emptyOutDir: true } });
  const archivos = (dir: string): string[] =>
    readdirSync(dir).flatMap((n) => (statSync(join(dir, n)).isDirectory() ? archivos(join(dir, n)) : [join(dir, n)]));
  const textuales = archivos(salida).filter((r) => /\.(js|html|css)$/.test(r));
  expect(textuales.length).toBeGreaterThan(0);
  const conGaleria = textuales.filter((r) => /galeria|Galería de componentes/i.test(readFileSync(r, "utf-8")));
  expect(conGaleria).toEqual([]);
});
