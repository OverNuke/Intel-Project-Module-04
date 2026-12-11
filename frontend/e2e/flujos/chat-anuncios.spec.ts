import { expect, test, type Page } from "@playwright/test";

// El chat anuncia solo lo nuevo (WCAG 4.1.3): odd/tasks/a11y-chat-anuncios.md.
// Solo presentación: el aviso de emergencia sigue siendo `role="alert"`, visible y sin forma de cerrarlo (BR-15).

/** Anota qué elementos con `data-mensaje` y qué `role="alert"` se insertan en el DOM a partir de ahora. */
async function observarInserciones(page: Page): Promise<void> {
  await page.evaluate(() => {
    const w = window as unknown as { __insertados: { mensajes: string[]; alertas: number } };
    w.__insertados = { mensajes: [], alertas: 0 };
    new MutationObserver((registros) => {
      for (const r of registros) {
        r.addedNodes.forEach((n) => {
          if (!(n instanceof Element)) return;
          const afectados = [n, ...Array.from(n.querySelectorAll("*"))];
          for (const el of afectados) {
            const id = el.getAttribute("data-mensaje");
            if (id) w.__insertados.mensajes.push(id);
            if (el.getAttribute("role") === "alert") w.__insertados.alertas += 1;
          }
        });
      }
    }).observe(document.querySelector("main") as Element, { childList: true, subtree: true });
  });
}

const insertados = (page: Page) => page.evaluate(() => (window as unknown as { __insertados: { mensajes: string[]; alertas: number } }).__insertados);

test.describe("Un envío no reinserta lo que ya estaba (S1)", () => {
  test("los mensajes anteriores no se vuelven a insertar; el nuevo sí", async ({ page }) => {
    await page.goto("/chat/seguimiento?rol=usuario");
    const campo = page.getByLabel("Mensaje", { exact: true });
    await expect(page.locator("#hilo [data-mensaje]").first()).toBeVisible();
    const previos = await page.locator("#hilo [data-mensaje]").evaluateAll((els) => els.map((e) => e.getAttribute("data-mensaje")));
    expect(previos.length).toBeGreaterThan(0);
    await observarInserciones(page);
    await campo.fill("Sigue sin conectar");
    await page.getByRole("button", { name: "Enviar" }).click();
    await expect(page.locator("#hilo")).toContainText("Sigue sin conectar");
    await expect(page.getByRole("button", { name: "Enviar" })).toBeVisible();
    const { mensajes } = await insertados(page);
    for (const id of previos) expect(mensajes, `el mensaje ${id} se reinsertó`).not.toContain(id);
    expect(mensajes.length).toBeGreaterThan(0);
  });

  test("la conversación sigue completa y en orden después de enviar", async ({ page }) => {
    await page.goto("/chat/seguimiento?rol=usuario");
    await expect(page.locator("#hilo [data-mensaje]").first()).toBeVisible();
    const antes = await page.locator("#hilo [data-mensaje]").count();
    await page.getByLabel("Mensaje", { exact: true }).fill("Sigue sin conectar");
    await page.getByRole("button", { name: "Enviar" }).click();
    await expect(page.locator("#hilo")).toContainText("Sigue sin conectar");
    await expect(page.getByRole("button", { name: "Enviar" })).toBeVisible();
    expect(await page.locator("#hilo [data-mensaje]").count()).toBeGreaterThan(antes);
    const quien = await page.locator("#hilo [data-mensaje] .msg-who").allTextContents();
    expect(quien.at(-1)).toBe("Ariadna");
  });

  test("el hilo conserva su región en vivo", async ({ page }) => {
    await page.goto("/chat/seguimiento?rol=usuario");
    await expect(page.locator("#hilo")).toHaveAttribute("aria-live", "polite");
  });
});

test.describe("El aviso de emergencia no se reanuncia (S2)", () => {
  test("enviar un mensaje no vuelve a insertar el aviso, que sigue visible y sin botón de cerrar", async ({ page }) => {
    await page.goto("/chat/emergencia?rol=usuario");
    const aviso = page.getByRole("alert");
    await expect(aviso).toContainText("911");
    await observarInserciones(page);
    await page.getByLabel("Mensaje", { exact: true }).fill("Ya llamé al 911");
    await page.getByRole("button", { name: "Enviar" }).click();
    await expect(page.locator("#hilo")).toContainText("Ya llamé al 911");
    await expect(page.getByRole("button", { name: "Enviar" })).toBeVisible();
    expect((await insertados(page)).alertas).toBe(0);
    await expect(aviso).toBeVisible();
    await expect(aviso).toContainText("5100");
    await expect(aviso.getByRole("button")).toHaveCount(0);
  });
});

test.describe("Una sola región anuncia el estado de Ariadna (S3)", () => {
  test("el nodo `output` es el mismo antes y después de enviar, y trae el texto del final", async ({ page }) => {
    await page.goto("/chat/seguimiento?rol=usuario");
    await expect(page.locator("#hilo [data-mensaje]").first()).toBeVisible();
    await page.locator("output").evaluate((el) => el.setAttribute("data-marca", "original"));
    await page.getByLabel("Mensaje", { exact: true }).fill("Sigue sin conectar");
    await page.getByRole("button", { name: "Enviar" }).click();
    await expect(page.locator("#hilo")).toContainText("Sigue sin conectar");
    await expect(page.getByRole("button", { name: "Enviar" })).toBeVisible();
    const salida = page.locator("output");
    await expect(salida).toHaveCount(1);
    await expect(salida).toHaveAttribute("data-marca", "original");
    await expect(salida).toHaveAttribute("aria-live", "polite");
    expect(((await salida.textContent()) ?? "").trim().length).toBeGreaterThan(0);
  });
});
