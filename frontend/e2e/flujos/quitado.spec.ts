// SDD 014: features removed on the product owner's request must stay removed (RC-19, RC-20).
import { expect, test } from "@playwright/test";

const BOTON_DE_OCULTAR = /Ocultar chat|Mostrar chat/;

test.describe("RC-19: el chat no se puede ocultar", () => {
  for (const ruta of ["/chat/seguimiento", "/chat/emergencia", "/chat/hilo-cerrado"]) {
    test(`sin botón para ocultar en ${ruta}`, async ({ page }) => {
      await page.goto(ruta);
      await expect(page.locator("#hilo .msg").first()).toBeVisible();
      await expect(page.getByRole("button", { name: BOTON_DE_OCULTAR })).toHaveCount(0);
    });
  }

  test("la galería ya no tiene el estado «Chat oculto»", async ({ page }) => {
    await page.goto("/dev/galeria");
    await expect(page.locator('[data-componente="campo-de-mensaje"]')).toBeVisible();
    await expect(page.getByText("Chat oculto")).toHaveCount(0);
    await expect(page.getByRole("button", { name: BOTON_DE_OCULTAR })).toHaveCount(0);
  });

  test("desde «Mensaje», Tab llega a «Adjuntar captura» y luego a «Enviar»", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    const campo = page.getByLabel("Mensaje", { exact: true });
    await campo.fill("Hola");
    await campo.focus();
    await page.keyboard.press("Tab");
    await expect(page.getByRole("button", { name: "Adjuntar captura" })).toBeFocused();
    await page.keyboard.press("Tab");
    await expect(page.getByRole("button", { name: "Enviar" })).toBeFocused();
  });
});

test.describe("RC-20: el acceso es solo con correo y contraseña", () => {
  test("no hay cuenta de la organización ni separador; queda el aviso de práctica", async ({ page }) => {
    await page.goto("/acceso?rol=ninguno");
    await expect(page.getByRole("heading", { level: 1, name: "Inicia sesión" })).toBeVisible();
    await expect(page.getByRole("button", { name: /cuenta de la organización/ })).toHaveCount(0);
    await expect(page.getByText("No disponible en este entorno")).toHaveCount(0);
    await expect(page.locator(".or-divider")).toHaveCount(0);
    await expect(page.getByText("Este es un entorno de práctica. No escribas datos reales.")).toBeVisible();
    await expect(page.locator(".btn-primary")).toHaveCount(1);
  });
});
