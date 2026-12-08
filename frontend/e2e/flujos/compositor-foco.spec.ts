import { expect, test } from "@playwright/test";

// El foco del campo de mensaje lo marca SOLO el contenedor. Una extensión de modo oscuro vuelve a declarar la regla
// global `:focus-visible` después de la hoja de la app; el área de texto no debe dibujar entonces un segundo borde.
test("con la regla global de foco declarada otra vez después, solo el contenedor muestra el anillo", async ({ page }) => {
  await page.goto("/chat/seguimiento?rol=usuario");
  const campo = page.getByLabel("Mensaje", { exact: true });
  await campo.waitFor();
  await page.addStyleTag({ content: ":focus-visible { outline: var(--border-focus) solid var(--color-ink); outline-offset: var(--border-focus); }" });
  await campo.click();
  await expect(campo).toBeFocused();
  expect(await campo.evaluate((el) => getComputedStyle(el).outlineStyle)).toBe("none");
  expect(await page.locator(".compositor").evaluate((el) => getComputedStyle(el).outlineStyle)).toBe("solid");
});
