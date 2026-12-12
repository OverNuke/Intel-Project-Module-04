// SDD 014: motion in the chat (RC-11, RC-17, RC-18).
import { expect, test, type Page } from "@playwright/test";

/** Records which message positions of the thread played the system fade, from the first paint on. */
async function registrarFundidos(page: Page): Promise<void> {
  await page.addInitScript(() => {
    const w = window as unknown as { fundidos: number[] };
    w.fundidos = [];
    document.addEventListener("animationstart", (e) => {
      const msg = e.target as Element;
      if (e.animationName === "tg-fade" && msg.matches("#hilo .msg")) w.fundidos.push([...document.querySelectorAll("#hilo .msg")].indexOf(msg));
    });
  });
}
const fundidos = (page: Page): Promise<number[]> => page.evaluate(() => [...(window as unknown as { fundidos: number[] }).fundidos].sort((a, b) => a - b));
const hasta = (n: number): number[] => Array.from({ length: n }, (_, i) => i);

async function enviar(page: Page, texto: string): Promise<void> {
  await page.getByLabel("Mensaje", { exact: true }).fill(texto);
  await page.keyboard.press("Enter");
}

test.describe("RC-11: cada mensaje nuevo aparece con el fundido del sistema una sola vez", () => {
  test("tu mensaje y la respuesta de Ariadna", async ({ page }) => {
    await registrarFundidos(page);
    await page.goto("/chat/nuevo?rol=usuario");
    await enviar(page, "No puedo conectarme a la VPN desde casa.");
    await expect(page.locator("#hilo .msg")).toHaveCount(2);
    await expect(page.locator("#hilo .msg").last()).toHaveCSS("animation-name", "tg-fade");
    await expect.poll(() => fundidos(page)).toEqual([0, 1]);
  });

  test("al cargar un hilo y seguir escribiendo, los anteriores no se vuelven a animar", async ({ page }) => {
    await registrarFundidos(page);
    await page.goto("/chat/seguimiento?rol=usuario");
    const mensajes = page.locator("#hilo .msg");
    await expect(mensajes.first()).toBeVisible();
    const alCargar = await mensajes.count();
    await expect.poll(() => fundidos(page)).toEqual(hasta(alCargar));
    await enviar(page, "Sigue sin funcionar.");
    await expect.poll(() => mensajes.count()).toBeGreaterThan(alCargar + 1);
    await page.waitForTimeout(400);
    expect(await fundidos(page)).toEqual(hasta(await mensajes.count()));
  });
});

test.describe("RC-17: la carga de la conversación muestra actividad", () => {
  const iconoDeCarga = (page: Page) => page.locator('[data-region="guia"] [role="status"] .girando');
  const enCurso = (page: Page): Promise<number> =>
    iconoDeCarga(page).evaluate((el) => el.getAnimations().filter((a) => a.playState === "running").length);

  test("el icono gira mientras carga", async ({ page }) => {
    await page.goto("/chat/seguimiento?rol=usuario&escenario=lento");
    await expect(page.getByText("Cargando la conversación…")).toBeVisible();
    expect(await enCurso(page)).toBe(1);
  });

  test("con movimiento reducido no gira", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/chat/seguimiento?rol=usuario&escenario=lento");
    await expect(page.getByText("Cargando la conversación…")).toBeVisible();
    await expect(iconoDeCarga(page)).toHaveCSS("animation-name", "none");
  });
});
