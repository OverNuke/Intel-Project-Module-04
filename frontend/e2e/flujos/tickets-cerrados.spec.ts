import { expect, test, type Page } from "@playwright/test";

// Spec 008, C8: el solicitante ve que TI cerró su ticket y qué se hizo. El estado del hilo sigue llegando como
// «aprobada»: la pastilla sale de `cerradoEn`. El escenario `ticket-cerrado` del cliente simulado cierra la aprobada.
const APROBADA = "No puedo conectarme a la VPN desde casa";
const SOLUCION = "Se renovó tu perfil de VPN y se probó la conexión.";

const tarjeta = (p: Page) => p.getByRole("article", { name: APROBADA });

test.describe("Ticket cerrado, visto por quien lo pidió", () => {
  for (const ruta of ["/tickets", "/inicio"]) {
    test(`${ruta}: pastilla «Ticket cerrado» y la solución, solo en la cerrada`, async ({ page }) => {
      await page.goto(`${ruta}?rol=usuario&escenario=ticket-cerrado`);
      await expect(tarjeta(page)).toContainText("Ticket cerrado");
      await expect(tarjeta(page)).toContainText(SOLUCION);
      await expect(tarjeta(page)).toContainText("ALFA-TI-2026-000123");
      await expect(page.getByText("Ticket cerrado")).toHaveCount(1);
    });
  }

  test("el detalle explica el cierre y conserva el folio y la conversación", async ({ page }) => {
    await page.goto("/tickets/aprobada?rol=usuario&escenario=ticket-cerrado");
    const main = page.getByRole("main");
    await expect(main).toContainText("Ticket cerrado");
    await expect(main).toContainText("TI atendió tu solicitud y cerró el ticket.");
    await expect(main).toContainText(SOLUCION);
    await expect(main).toContainText("ALFA-TI-2026-000123");
    await expect(main).toContainText("Cerrado el");
    await expect(main.getByRole("link", { name: "Abrir conversación" })).toBeVisible();
    await expect(main.getByRole("button", { name: /Reabrir|Cerrar ticket/ })).toHaveCount(0);
  });

  test("la solución del detalle tiene margen interior: el texto no toca el borde de la tarjeta", async ({ page }) => {
    await page.goto("/tickets/aprobada?rol=usuario&escenario=ticket-cerrado");
    const tarjetaDeSolucion = page.locator(".card", { has: page.getByRole("heading", { name: "Solución" }) });
    const margen = await tarjetaDeSolucion.evaluate((el) => parseFloat(getComputedStyle(el).paddingLeft));
    expect(margen).toBeGreaterThan(0);
  });

  test("el resumen de Inicio la sigue contando como registrada", async ({ page }) => {
    await page.goto("/inicio?rol=usuario&escenario=ticket-cerrado");
    const resumen = page.getByRole("region", { name: "Resumen de tus tickets" });
    await expect(resumen.locator(".tile", { hasText: /^\s*Registrados/ })).toContainText("1");
    await expect(resumen.locator(".tile", { hasText: /^\s*No registrados/ })).toContainText("1");
  });

  test("sin cierre, la aprobada se ve como hoy", async ({ page }) => {
    await page.goto("/tickets/aprobada?rol=usuario");
    await expect(page.getByRole("main")).toContainText("Tu solicitud quedó registrada.");
    await expect(page.getByText("Ticket cerrado")).toHaveCount(0);
    await expect(page.getByText(SOLUCION)).toHaveCount(0);
  });
});
