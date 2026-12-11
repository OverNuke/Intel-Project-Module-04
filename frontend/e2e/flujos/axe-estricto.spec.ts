import { expect, test, type Page } from "@playwright/test";
import { resolve } from "node:path";

// axe estricto en los dos recorridos principales: falla con CUALQUIER gravedad y evalúa WCAG 2.2 AA (incluye 2.5.8,
// tamaño de objetivos). `axe.spec.ts` solo falla con violaciones serias o críticas y no se toca.
// Recorrido (a): acceso → ¿Qué necesitas? → chat → Mis tickets. Recorrido (b): acceso TI → mesa → aprobar y rechazar → cerrar ticket.
interface Violacion { id: string; impact: string | null; help: string; nodes: Array<{ target: unknown[] }> }
type ConAxe = { axe: { run(contexto?: unknown, opciones?: unknown): Promise<{ violations: Violacion[] }> } };

async function auditar(page: Page): Promise<string[]> {
  await page.addScriptTag({ path: resolve("node_modules/axe-core/axe.min.js") });
  const r = await page.evaluate(() =>
    (window as unknown as ConAxe).axe.run(document, {
      runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"] },
      resultTypes: ["violations"],
    }),
  );
  return r.violations.map((v) => `${v.id} (${v.impact}): ${v.help} → ${v.nodes.map((n) => n.target.join(" ")).join(" | ")}`);
}

const UUID = "3f0e8a52-7c1d-4b9e-8a46-2d5f6c9b1e07";
const ESTADOS: Array<{ nombre: string; ruta: string; listo: string; antes?: (p: Page) => Promise<void> }> = [
  { nombre: "portada", ruta: "/?rol=ninguno", listo: "h1" },
  { nombre: "acceso", ruta: "/acceso?rol=ninguno", listo: "h1" },
  {
    nombre: "acceso con errores", ruta: "/acceso?rol=ninguno", listo: "h1",
    antes: async (p) => { await p.getByRole("button", { name: "Iniciar sesión" }).click(); await p.getByRole("alert").waitFor(); },
  },
  { nombre: "sesión vencida", ruta: "/mesa/solicitudes?rol=ti&escenario=sin-sesion", listo: "h1" },
  { nombre: "inicio", ruta: "/inicio?rol=usuario", listo: "h1" },
  { nombre: "¿Qué necesitas?", ruta: "/necesitas?rol=usuario", listo: "h1" },
  { nombre: "chat nuevo", ruta: `/chat/${UUID}?rol=usuario`, listo: "textarea" },
  { nombre: "chat con respuestas", ruta: "/chat/seguimiento?rol=usuario", listo: "textarea" },
  { nombre: "chat con emergencia", ruta: "/chat/emergencia?rol=usuario", listo: "textarea" },
  { nombre: "chat cerrado", ruta: "/chat/hilo-cerrado?rol=usuario", listo: "textarea" },
  { nombre: "Mis tickets", ruta: "/tickets?rol=usuario", listo: "h1" },
  { nombre: "Mis tickets con error", ruta: "/tickets?rol=usuario&escenario=error", listo: "role=alert" },
  { nombre: "mesa", ruta: "/mesa/solicitudes?rol=ti", listo: "text=Por aprobar (6)" },
  { nombre: "borrador", ruta: "/mesa/solicitudes/PROV-0039?rol=ti", listo: "role=dialog" },
  {
    nombre: "confirmar rechazo", ruta: "/mesa/solicitudes/PROV-0039?rol=ti", listo: "role=dialog",
    antes: async (p) => { await p.getByRole("button", { name: "Rechazar", exact: true }).click(); await p.getByRole("group", { name: "¿Rechazar esta solicitud?" }).waitFor(); },
  },
  {
    nombre: "resultado aprobada", ruta: "/mesa/solicitudes/PROV-0039?rol=ti", listo: "role=dialog",
    antes: async (p) => { await p.getByRole("button", { name: "Aprobar", exact: true }).click(); await p.getByRole("heading", { name: "Solicitud aprobada" }).waitFor(); },
  },
  { nombre: "TI seguimiento", ruta: "/ti?rol=ti", listo: "h1" },
  { nombre: "TI ticket", ruta: "/ti/ALFA-TI-2026-000118?rol=ti", listo: "role=dialog" },
  {
    nombre: "TI confirmar cierre", ruta: "/ti/ALFA-TI-2026-000118?rol=ti", listo: "role=dialog",
    antes: async (p) => {
      await p.getByRole("textbox", { name: "Solución" }).fill("Se reinició el servicio.");
      await p.getByRole("button", { name: "Cerrar ticket", exact: true }).click();
      await p.getByRole("button", { name: "Confirmar cierre" }).waitFor();
    },
  },
];

for (const modo of ["claro", "oscuro"] as const) {
  for (const ancho of [1280, 320] as const) {
    for (const e of ESTADOS) {
      test(`${e.nombre} · ${modo} · ${ancho}px`, async ({ page }) => {
        await page.setViewportSize({ width: ancho, height: ancho === 320 ? 640 : 800 });
        const sep = e.ruta.includes("?") ? "&" : "?";
        await page.goto(modo === "oscuro" ? `${e.ruta}${sep}modo=oscuro` : e.ruta);
        await page.locator(e.listo).first().waitFor();
        await e.antes?.(page);
        expect(await auditar(page)).toEqual([]);
      });
    }
  }
}
