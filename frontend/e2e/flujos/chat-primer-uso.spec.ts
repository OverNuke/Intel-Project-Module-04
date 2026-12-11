import { expect, test } from "@playwright/test";

// Una persona nueva sabe qué pedir y qué pasará después (odd/tasks/ux-chat-primer-uso.md, textos Q-46 y Q-47).
const UUID = "3f0e8a52-7c1d-4b9e-8a46-2d5f6c9b1e07";

test.describe("Chat nuevo (S1)", () => {
  test("explica qué se puede pedir, cómo sigue y qué no escribir", async ({ page }) => {
    await page.goto(`/chat/${UUID}?rol=usuario`);
    const guia = page.getByRole("note");
    await expect(guia).toBeVisible();
    await expect(guia).toContainText("Cuéntame qué necesitas de TI, con tus palabras.");
    await expect(guia).toContainText("No puedo conectarme a la VPN");
    await expect(guia).toContainText("Te haré preguntas cortas, una a la vez.");
    await expect(guia).toContainText("la mesa de TI decide si se registra, en un máximo de 24 h");
    await expect(guia).toContainText("Si es de prioridad crítica, la paso de inmediato a una persona.");
    await expect(guia).toContainText("No escribas contraseñas.");
  });

  test("no promete aprobación y no va dentro de la región en vivo del hilo", async ({ page }) => {
    await page.goto(`/chat/${UUID}?rol=usuario`);
    const guia = page.getByRole("note");
    await expect(guia).toBeVisible();
    await expect(guia).not.toContainText("aprobada");
    await expect(page.locator("#hilo").getByRole("note")).toHaveCount(0);
  });

  test("desaparece con el primer mensaje", async ({ page }) => {
    await page.goto(`/chat/${UUID}?rol=usuario`);
    await expect(page.getByRole("note")).toBeVisible();
    await page.getByLabel("Mensaje", { exact: true }).fill("No puedo conectarme a la VPN");
    await page.getByRole("button", { name: "Enviar" }).click();
    await expect(page.locator("#hilo")).toContainText("No puedo conectarme a la VPN");
    await expect(page.getByRole("note")).toHaveCount(0);
  });

  test("no aparece en una conversación que ya tiene mensajes", async ({ page }) => {
    for (const ruta of ["/chat/seguimiento", "/chat/emergencia", "/chat/hilo-cerrado"]) {
      await page.goto(`${ruta}?rol=usuario`);
      await expect(page.locator("#hilo [data-mensaje]").first()).toBeVisible();
      await expect(page.getByRole("note")).toHaveCount(0);
    }
  });

  test("a 320 px no desborda y en oscuro sigue visible", async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 640 });
    await page.goto(`/chat/${UUID}?rol=usuario&modo=oscuro`);
    await expect(page.getByRole("note")).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
  });
});

test.describe("Mientras carga (S2)", () => {
  test("«Cargando la conversación…» se anuncia como estado y desaparece al llegar el hilo", async ({ page }) => {
    await page.goto(`/chat/seguimiento?rol=usuario&escenario=lento`);
    await expect(page.getByRole("status").filter({ hasText: "Cargando la conversación…" })).toBeVisible();
    await expect(page.locator("#hilo [data-mensaje]").first()).toBeVisible();
    await expect(page.getByText("Cargando la conversación…")).toHaveCount(0);
  });
});
