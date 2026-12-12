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

test.describe("RC-18: al enviar y recibir, el campo de mensaje se desliza y la banda respeta lo que dejaste", () => {
  interface Muestra { t: number; y: number }

  /** Sends one message with the slow API and records the field position on every frame, for both changes. */
  async function recorrido(page: Page): Promise<Array<number[]>> {
    // Animations play at a tenth of their speed, so sampling frames does not depend on how fast the machine is.
    const cdp = await page.context().newCDPSession(page);
    await cdp.send("Animation.enable");
    await cdp.send("Animation.setPlaybackRate", { playbackRate: 0.1 });
    await page.goto("/chat/nuevo?rol=usuario&escenario=lento");
    await expect(page.locator(".guia-chat")).toBeVisible({ timeout: 15_000 });
    await page.getByLabel("Mensaje", { exact: true }).fill("No puedo conectarme a la VPN desde casa.");
    await page.evaluate(() => {
      const w = window as unknown as { muestras: Muestra[] };
      w.muestras = [];
      const t0 = performance.now();
      const paso = (): void => {
        w.muestras.push({ t: performance.now() - t0, y: Math.round(document.querySelector(".compositor")!.getBoundingClientRect().top) });
        if (performance.now() - t0 < 6000) requestAnimationFrame(paso);
      };
      paso();
    });
    await page.keyboard.press("Enter");
    await page.waitForTimeout(6200);
    const muestras = await page.evaluate(() => (window as unknown as { muestras: Muestra[] }).muestras);
    // The slow API answers 3 s after sending: before 2.5 s is the change on send, after it the change on reply.
    const envio = muestras.filter((m) => m.t < 2500).map((m) => m.y);
    return [envio, [envio.at(-1)!, ...muestras.filter((m) => m.t >= 2500).map((m) => m.y)]];
  }

  const intermedias = (ys: number[]): number => {
    const [a, b] = [ys[0]!, ys.at(-1)!];
    return new Set(ys.filter((y) => y > Math.min(a, b) && y < Math.max(a, b))).size;
  };
  const mayorSalto = (ys: number[]): number => Math.max(...ys.slice(1).map((y, i) => Math.abs(y - ys[i]!))) / Math.abs(ys.at(-1)! - ys[0]!);

  for (const [ancho, alto] of [[375, 812], [1440, 900]] as const) {
    test(`el campo pasa por posiciones intermedias (${ancho} px)`, async ({ page }) => {
      await page.setViewportSize({ width: ancho, height: alto });
      for (const ys of await recorrido(page)) {
        expect(Math.abs(ys.at(-1)! - ys[0]!)).toBeGreaterThan(20);
        expect(intermedias(ys)).toBeGreaterThanOrEqual(3);
        expect(mayorSalto(ys)).toBeLessThanOrEqual(0.5);
      }
    });
  }

  test("con movimiento reducido se mueve en un solo paso", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    for (const ys of await recorrido(page)) expect(intermedias(ys)).toBe(0);
  });

  test("la banda entra con fundido solo cuando aparece y sigue plegada si la plegaste", async ({ page }) => {
    await page.goto("/chat/nuevo?rol=usuario&escenario=lento");
    await expect(page.locator(".guia-chat")).toBeVisible({ timeout: 15_000 });
    await enviar(page, "No puedo conectarme a la VPN desde casa.");
    const banda = page.locator("details.banda");
    await expect(banda).toHaveCSS("animation-name", "tg-fade");
    await expect(banda.locator(".chev")).toHaveCSS("transition-property", "transform");
    await banda.locator("summary").click();
    await expect(page.locator("#hilo .msg")).toHaveCount(2, { timeout: 15_000 });
    await expect(banda).not.toHaveAttribute("open");
    await expect(banda).toHaveCSS("animation-name", "none");
  });
});
