import { expect, test } from "@playwright/test";

// Con «bloquear todas las cookies» (o en algunos modos privados) el navegador lanza `SecurityError` al TOCAR
// `localStorage`. La app debe arrancar igual: el tema oscuro es opcional y nada de lo que guarda es imprescindible.
test.describe("Almacenamiento del navegador bloqueado", () => {
  test.beforeEach(async ({ page }) => {
    await page.addInitScript(() => {
      Object.defineProperty(window, "localStorage", { get() { throw new DOMException("bloqueado", "SecurityError"); } });
    });
  });

  test("el chat se pinta y se puede escribir", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    await expect(page.getByLabel("Mensaje", { exact: true })).toBeVisible();
  });

  test("con ?modo=oscuro tampoco falla: el tema se aplica solo en esa visita", async ({ page }) => {
    await page.goto("/chat/seguimiento?modo=oscuro");
    await expect(page.getByLabel("Mensaje", { exact: true })).toBeVisible();
    await expect(page.locator("html")).toHaveAttribute("data-mode", "oscuro");
  });
});
