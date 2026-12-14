import { expect, test, type Page } from "@playwright/test";

// Con el campo de mensaje a la vista la app ya arrancó y `aplicarTema` ya corrió: sin esperarlo, «no tiene data-mode»
// pasaría antes de que corra el script.
const temaAplicado = (page: Page) => expect(page.getByLabel("Mensaje", { exact: true })).toBeVisible();

// Comportamiento del tema que no debe cambiar al volverlo tolerante a un almacenamiento bloqueado.
test.describe("Tema oscuro (extensión propuesta, Q-17)", () => {
  test("?modo=oscuro se recuerda en la siguiente visita y ?modo=claro lo quita; solo se guarda «oscuro»", async ({ page }) => {
    await page.goto("/chat/seguimiento?modo=oscuro");
    await expect(page.locator("html")).toHaveAttribute("data-mode", "oscuro");
    await page.goto("/chat/seguimiento");
    await expect(page.locator("html")).toHaveAttribute("data-mode", "oscuro");
    expect(await page.evaluate(() => ({ ...localStorage }))).toEqual({ "ariadna.modo": "oscuro" });
    await page.goto("/chat/seguimiento?modo=claro");
    await temaAplicado(page);
    await expect(page.locator("html")).not.toHaveAttribute("data-mode", /.+/);
    await page.goto("/chat/seguimiento");
    await temaAplicado(page);
    await expect(page.locator("html")).not.toHaveAttribute("data-mode", /.+/);
    expect(await page.evaluate(() => ({ ...localStorage }))).toEqual({});
  });
});
