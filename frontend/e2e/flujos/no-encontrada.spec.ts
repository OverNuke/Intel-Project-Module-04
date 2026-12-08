import { expect, test } from "@playwright/test";

// ODD frontend-prototipo-completo, E5: pantalla 404 (S7). Se ve cuando ninguna ruta del cliente coincide y cuando
// una pantalla con datos descubre que lo pedido no es de la cuenta (ticket ajeno o inexistente).

const TITULO = "Perdimos el hilo de esta página.";

test.describe("Pantalla 404", () => {
  test("dice qué pasó, enfoca el título y cambia el título de la pestaña", async ({ page }) => {
    await page.goto("/ruta/que/no/existe?rol=usuario");
    const h1 = page.getByRole("heading", { level: 1, name: TITULO });
    await expect(h1).toBeVisible();
    await expect(h1).toBeFocused();
    await expect(page.getByText("Error 404")).toBeVisible();
    await expect(page.getByText("La dirección que buscas ya no existe o cambió de lugar. Vuelve al inicio para seguir con tus solicitudes.")).toBeVisible();
    await expect(page.getByText("Si llegaste desde un enlace de Ariadna, avisa a la mesa de TI.")).toBeVisible();
    await expect(page).toHaveTitle(/Página no encontrada/);
    await expect(page.locator('[aria-hidden="true"]', { hasText: /^404$/ })).toHaveCount(1);
  });

  test("la pantalla es completa: sin riel ni barra de perfil", async ({ page }) => {
    await page.goto("/otra-cosa?rol=usuario");
    await expect(page.getByRole("heading", { level: 1, name: TITULO })).toBeVisible();
    await expect(page.getByRole("navigation", { name: "Secciones" })).toHaveCount(0);
  });

  test("«Ir al inicio» es la única acción primaria: /inicio con sesión, / sin ella", async ({ page }) => {
    await page.goto("/nada?rol=usuario");
    await expect(page.locator(".btn-primary")).toHaveCount(1);
    await expect(page.getByRole("link", { name: "Ir al inicio" })).toHaveAttribute("href", "/inicio");
    await page.goto("/nada?rol=ninguno");
    await expect(page.getByRole("link", { name: "Ir al inicio" })).toHaveAttribute("href", "/");
    await page.getByRole("link", { name: "Ir al inicio" }).click();
    await expect(page.getByRole("heading", { level: 1 }).first()).not.toHaveText(TITULO);
    await expect(page).toHaveURL(/\/(\?|$)/);
  });

  test("«Volver» sin historial dentro de la app lleva al inicio", async ({ page }) => {
    await page.goto("/nada?rol=usuario");
    await page.getByRole("button", { name: "Volver" }).click();
    await expect(page).toHaveURL(/\/inicio(\?|$)/);
  });

  test("«Volver» con historial regresa a la pantalla anterior", async ({ page }) => {
    await page.goto("/tickets?rol=usuario");
    await expect(page.getByRole("heading", { level: 1, name: "Mis tickets" })).toBeVisible();
    await page.evaluate(() => {
      history.pushState({ ariadna: true, indice: 1 }, "", `/direccion-inventada${location.search}`);
      dispatchEvent(new PopStateEvent("popstate"));
    });
    await page.getByRole("button", { name: "Volver" }).click();
    await expect(page).toHaveURL(/\/tickets(\?|$)/);
    await expect(page.getByRole("heading", { level: 1, name: "Mis tickets" })).toBeVisible();
  });

  test("un ticket que no es de la cuenta (o no existe) muestra el 404", async ({ page }) => {
    await page.goto("/tickets/de-otra-persona?rol=usuario");
    await expect(page.getByRole("heading", { level: 1, name: TITULO })).toBeVisible();
  });

  test("las rutas que sí existen no caen en el 404", async ({ page }) => {
    for (const ruta of ["/inicio", "/tickets", "/necesitas", "/equipo"]) {
      await page.goto(`${ruta}?rol=usuario`);
      await expect(page.getByRole("heading", { level: 1 })).not.toHaveText(TITULO);
      await expect(page.getByRole("navigation", { name: "Secciones" })).toBeVisible();
    }
  });

  test("en compacto los botones ocupan el ancho y miden 44 px o más", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/nada?rol=usuario");
    const inicio = await page.getByRole("link", { name: "Ir al inicio" }).boundingBox();
    const volver = await page.getByRole("button", { name: "Volver" }).boundingBox();
    expect(inicio?.height ?? 0).toBeGreaterThanOrEqual(44);
    expect(volver?.height ?? 0).toBeGreaterThanOrEqual(44);
    expect(inicio?.width ?? 0).toBeGreaterThan(390 * 0.7);
    expect(volver?.width ?? 0).toBeGreaterThan(390 * 0.7);
    const sobra = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    expect(sobra).toBeLessThanOrEqual(0);
  });
});
