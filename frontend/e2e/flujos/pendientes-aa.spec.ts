import { expect, test, type Locator } from "@playwright/test";

// Pendientes AA (odd/tasks/a11y-pendientes-aa.md): tooltip descartable con Esc (1.4.13), región desplazable con teclado
// (2.1.1) y un solo `banner` en la pantalla de resultado.

const tooltipVisible = (el: Locator): Promise<boolean> => el.evaluate((e) => getComputedStyle(e, "::after").display !== "none");

test.describe("El tooltip se cierra con Esc sin mover el foco ni el cursor (S1)", () => {
  test("con foco de teclado", async ({ page }) => {
    await page.goto("/chat/seguimiento?rol=usuario");
    const boton = page.getByRole("button", { name: "Adjuntar captura" });
    await page.getByLabel("Mensaje", { exact: true }).focus();
    await page.keyboard.press("Tab"); // «Adjuntar captura»
    await expect(boton).toBeFocused();
    expect(await tooltipVisible(boton)).toBe(true);
    await page.keyboard.press("Escape");
    expect(await tooltipVisible(boton)).toBe(false);
    await expect(boton).toBeFocused();
    // Al salir y volver, el tooltip reaparece.
    await page.keyboard.press("Shift+Tab");
    await page.keyboard.press("Tab");
    await expect(boton).toBeFocused();
    expect(await tooltipVisible(boton)).toBe(true);
  });

  test("con el cursor encima", async ({ page }) => {
    await page.goto("/chat/seguimiento?rol=usuario");
    const boton = page.getByRole("button", { name: "Adjuntar captura" });
    await boton.hover();
    expect(await tooltipVisible(boton)).toBe(true);
    await page.keyboard.press("Escape");
    expect(await tooltipVisible(boton)).toBe(false);
    await page.mouse.move(0, 0);
    await boton.hover();
    expect(await tooltipVisible(boton)).toBe(true);
  });

  test("Esc sigue cerrando la ventana abierta aunque el foco tenga tooltip", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0039?rol=ti");
    const dialogo = page.getByRole("dialog", { name: "Revisar borrador" });
    await expect(dialogo).toBeFocused();
    await page.keyboard.press("Tab");
    await expect(page.getByRole("button", { name: "Cerrar sin decidir" })).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(dialogo).toBeHidden();
  });
});

test.describe("Resultado de la decisión (S3)", () => {
  test("tiene un solo banner y el título dentro del contenido principal", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0039?rol=ti");
    await page.getByRole("button", { name: "Aprobar", exact: true }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Resultado de la decisión" })).toBeVisible();
    await expect(page.getByRole("banner")).toHaveCount(1);
    await expect(page.getByRole("main").getByRole("heading", { level: 1 })).toHaveCount(1);
  });
});

test("tras Esc, mover el cursor entre el icono y el texto del mismo botón no vuelve a mostrar el tooltip (revisión)", async ({ page }) => {
  await page.goto("/chat/seguimiento?rol=usuario");
  const boton = page.getByRole("button", { name: "Adjuntar captura" });
  const icono = boton.locator("svg").first();
  const texto = boton.locator(".solo-escritorio");
  await icono.hover();
  expect(await tooltipVisible(boton)).toBe(true);
  await page.keyboard.press("Escape");
  expect(await tooltipVisible(boton)).toBe(false);
  await texto.hover();
  expect(await tooltipVisible(boton)).toBe(false);
});
