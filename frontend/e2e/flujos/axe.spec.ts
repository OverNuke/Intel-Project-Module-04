import { expect, test, type Page } from "@playwright/test";
import { resolve } from "node:path";

// axe-core en cada pantalla y estado, en claro y en oscuro. Falla con cualquier violación seria o crítica.
interface Violacion { id: string; impact: string | null; help: string; nodes: Array<{ target: unknown[] }> }
type ResultadoAxe = { violations: Violacion[] };
type ConAxe = { axe: { run(contexto?: unknown, opciones?: unknown): Promise<ResultadoAxe> } };

async function auditar(page: Page): Promise<string[]> {
  await page.addScriptTag({ path: resolve("node_modules/axe-core/axe.min.js") });
  const r = await page.evaluate(() => (window as unknown as ConAxe).axe.run(document, { resultTypes: ["violations"] }));
  return r.violations
    .filter((v) => v.impact === "serious" || v.impact === "critical")
    .map((v) => `${v.id} (${v.impact}): ${v.help} → ${v.nodes.map((n) => n.target.join(" ")).join(" | ")}`);
}

const PANTALLAS: Array<{ nombre: string; ruta: string; listo: string; antes?: (p: Page) => Promise<void> }> = [
  { nombre: "A1 con datos", ruta: "/mesa/solicitudes", listo: "tbody tr" },
  { nombre: "A1 vacía", ruta: "/mesa/solicitudes?escenario=vacia", listo: "text=No hay solicitudes por aprobar." },
  { nombre: "A1 error", ruta: "/mesa/solicitudes?escenario=error", listo: "role=alert" },
  { nombre: "A1 cargando", ruta: "/mesa/solicitudes?escenario=lento", listo: "role=status" },
  { nombre: "A2 borrador", ruta: "/mesa/solicitudes/PROV-0039", listo: "role=dialog" },
  { nombre: "A2 borrador parcial", ruta: "/mesa/solicitudes/PROV-0048", listo: "role=dialog" },
  {
    nombre: "A2 confirmar rechazo", ruta: "/mesa/solicitudes/PROV-0039", listo: "role=dialog",
    antes: async (p) => { await p.getByRole("button", { name: "Rechazar", exact: true }).click(); await p.getByRole("group", { name: "¿Rechazar esta solicitud?" }).waitFor(); },
  },
  {
    nombre: "A3 aprobada", ruta: "/mesa/solicitudes/PROV-0039", listo: "role=dialog",
    antes: async (p) => { await p.getByRole("button", { name: "Aprobar" }).click(); await p.getByRole("heading", { name: "Solicitud aprobada" }).waitFor(); },
  },
  {
    nombre: "A3 rechazada", ruta: "/mesa/solicitudes/PROV-0039", listo: "role=dialog",
    antes: async (p) => { await p.getByRole("button", { name: "Rechazar", exact: true }).click(); await p.getByRole("button", { name: "Rechazar solicitud" }).click(); await p.getByRole("heading", { name: "Solicitud rechazada" }).waitFor(); },
  },
  {
    nombre: "A3 llegó tarde", ruta: "/mesa/solicitudes/PROV-0039?escenario=tarde", listo: "role=dialog",
    antes: async (p) => { await p.getByRole("button", { name: "Aprobar" }).click(); await p.getByText("Tu decisión llegó tarde").waitFor(); },
  },
  {
    nombre: "A3 ya decidida", ruta: "/mesa/solicitudes/PROV-0039?escenario=ya-decidida", listo: "role=dialog",
    antes: async (p) => { await p.getByRole("button", { name: "Aprobar" }).click(); await p.getByText("Esta solicitud ya tiene una decisión").waitFor(); },
  },
  ...["seguimiento", "procesando", "en-revision", "aprobada", "rechazada", "sin-respuesta-24h", "emergencia", "escalamiento", "prioridad-critica", "preguntas-agotadas", "pidio-persona", "confidencial", "falla-modelo", "area-distinta", "fuera-de-alcance", "bloqueado", "hilo-cerrado"].map((hilo) => ({
    nombre: `Chat ${hilo}`, ruta: `/chat/${hilo}`, listo: "textarea",
  })),
  {
    nombre: "Chat A2-Usuario (borrador abierto)", ruta: "/chat/borrador", listo: "textarea",
    antes: async (p) => { await p.getByRole("button", { name: "Abrir borrador" }).click(); await p.getByRole("dialog").waitFor(); },
  },
  // ODD frontend-prototipo-completo: armazón, acceso, pantallas del Usuario, «Fuera de V1» y 404.
  { nombre: "Landing", ruta: "/?rol=ninguno", listo: "h1" },
  { nombre: "Cómo medimos", ruta: "/como-medimos?rol=ninguno", listo: "h1" },
  { nombre: "Inicia sesión", ruta: "/acceso?rol=ninguno", listo: "h1" },
  {
    nombre: "Inicia sesión con errores", ruta: "/acceso?rol=ninguno", listo: "h1",
    antes: async (p) => { await p.getByRole("button", { name: "Iniciar sesión" }).click(); await p.getByRole("alert").waitFor(); },
  },
  { nombre: "Sesión cerrada", ruta: "/sesion-cerrada?rol=ninguno", listo: "h1" },
  { nombre: "Sin acceso (rol)", ruta: "/mesa/solicitudes?rol=usuario", listo: "h1" },
  { nombre: "Aviso de sesión", ruta: "/inicio?rol=usuario&vida=121", listo: "role=dialog" },
  { nombre: "Inicio con datos", ruta: "/inicio?rol=usuario", listo: "article" },
  { nombre: "Inicio vacío", ruta: "/inicio?rol=usuario&escenario=vacia", listo: ".empty" },
  { nombre: "Inicio con error", ruta: "/inicio?rol=usuario&escenario=error", listo: "role=alert" },
  { nombre: "Inicio cargando", ruta: "/inicio?rol=usuario&escenario=lento", listo: "role=status" },
  { nombre: "Mis tickets", ruta: "/tickets?rol=usuario", listo: "article" },
  { nombre: "Mis tickets con error", ruta: "/tickets?rol=usuario&escenario=error", listo: "role=alert" },
  { nombre: "Detalle del ticket", ruta: "/tickets/aprobada?rol=usuario", listo: "h1" },
  { nombre: "¿Qué necesitas?", ruta: "/necesitas?rol=usuario", listo: "article" },
  { nombre: "Mi equipo", ruta: "/equipo?rol=usuario", listo: "article" },
  { nombre: "TI · Seguimiento", ruta: "/ti?rol=ti", listo: "table" },
  { nombre: "Supervisor · Seguimiento del agente", ruta: "/supervisor?rol=supervisor", listo: ".cifras article" },
  { nombre: "404", ruta: "/no-existe?rol=usuario", listo: "h1" },
  // Spec 008: la ventana del ticket, su confirmación y lo que ve el solicitante.
  { nombre: "TI vacía", ruta: "/ti?rol=ti&escenario=vacia", listo: ".empty" },
  { nombre: "TI con error", ruta: "/ti?rol=ti&escenario=error", listo: "role=alert" },
  { nombre: "TI · ticket nuevo", ruta: "/ti/ALFA-TI-2026-000118?rol=ti", listo: "role=dialog" },
  { nombre: "TI · ticket cerrado", ruta: "/ti/ALFA-TI-2026-000115?rol=ti", listo: "role=dialog" },
  {
    nombre: "TI · solución vacía", ruta: "/ti/ALFA-TI-2026-000118?rol=ti", listo: "role=dialog",
    antes: async (p) => { await p.getByRole("button", { name: "Cerrar ticket", exact: true }).click(); await p.getByRole("alert").waitFor(); },
  },
  {
    nombre: "TI · confirmar cierre", ruta: "/ti/ALFA-TI-2026-000118?rol=ti", listo: "role=dialog",
    antes: async (p) => { await p.getByRole("textbox", { name: "Solución" }).fill("Se reinició el servicio."); await p.getByRole("button", { name: "Cerrar ticket", exact: true }).click(); await p.getByRole("button", { name: "Confirmar cierre" }).waitFor(); },
  },
  {
    nombre: "TI · recién cerrado", ruta: "/ti/ALFA-TI-2026-000118?rol=ti", listo: "role=dialog",
    antes: async (p) => { await p.getByRole("textbox", { name: "Solución" }).fill("Se reinició el servicio."); await p.getByRole("button", { name: "Cerrar ticket", exact: true }).click(); await p.getByRole("button", { name: "Confirmar cierre" }).click(); await p.getByText("ALFA-TI-2026-000118 cerrado.").waitFor(); },
  },
  { nombre: "Mis tickets con uno cerrado", ruta: "/tickets?rol=usuario&escenario=ticket-cerrado", listo: "article" },
  { nombre: "Detalle de un ticket cerrado", ruta: "/tickets/aprobada?rol=usuario&escenario=ticket-cerrado", listo: "h1" },
];

for (const modo of ["claro", "oscuro"] as const) {
  test.describe(`axe · ${modo}`, () => {
    for (const pantalla of PANTALLAS) {
      test(pantalla.nombre, async ({ page }) => {
        await page.goto(`${pantalla.ruta}${pantalla.ruta.includes("?") ? "&" : "?"}modo=${modo}`);
        await page.locator(pantalla.listo).first().waitFor();
        await pantalla.antes?.(page);
        expect(await auditar(page)).toEqual([]);
      });
    }
  });
}
