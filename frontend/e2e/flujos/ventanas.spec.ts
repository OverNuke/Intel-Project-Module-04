import { expect, test } from "@playwright/test";

// Ventanas que no atrapan el teclado y caben con zoom (odd/tasks/a11y-ventanas.md).
// Hace falta `page.clock` para llegar al aviso de sesión sin esperar minutos reales.

test.describe("Aviso de sesión encima de otra ventana (S1)", () => {
  test.beforeEach(async ({ page }) => {
    await page.clock.install({ time: new Date("2026-12-07T12:00:00-06:00") });
    await page.goto("/mesa/solicitudes?rol=ti&vida=300");
    await page.locator('tbody [data-abrir="PROV-0039"]').click();
    await expect(page.getByRole("dialog", { name: "Revisar borrador" })).toBeVisible();
    await page.clock.fastForward("03:05");
    await expect(page.getByRole("dialog", { name: "Tu sesión está por terminar" })).toBeVisible();
  });

  test("Tab llega a los botones del aviso y se queda dentro de él", async ({ page }) => {
    const aviso = page.getByRole("dialog", { name: "Tu sesión está por terminar" });
    await page.keyboard.press("Tab");
    await expect(aviso.getByRole("button", { name: "Cerrar sesión" })).toBeFocused();
    await page.keyboard.press("Tab");
    await expect(aviso.getByRole("button", { name: "Seguir conectado" })).toBeFocused();
    await page.keyboard.press("Tab");
    await expect(aviso.getByRole("button", { name: "Cerrar sesión" })).toBeFocused();
    await page.keyboard.press("Shift+Tab");
    await expect(aviso.getByRole("button", { name: "Seguir conectado" })).toBeFocused();
  });

  test("Esc cierra solo el aviso: el borrador sigue abierto y recupera el foco", async ({ page }) => {
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog", { name: "Tu sesión está por terminar" })).toHaveCount(0);
    const borrador = page.getByRole("dialog", { name: "Revisar borrador" });
    await expect(borrador).toBeVisible();
    await expect(borrador).toBeFocused();
    // Con el aviso cerrado, el borrador vuelve a atender el teclado.
    await page.keyboard.press("Tab");
    await expect(borrador.getByRole("button", { name: "Cerrar sin decidir" })).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(borrador).toBeHidden();
  });
});

test.describe("Aviso de sesión con poca altura (S2)", () => {
  test("a 320×256 los dos botones se pueden alcanzar con Tab y quedan a la vista", async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 256 });
    await page.clock.install({ time: new Date("2026-12-07T12:00:00-06:00") });
    await page.goto("/mesa/solicitudes?rol=ti&vida=300");
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toBeVisible();
    await page.clock.fastForward("03:05");
    const aviso = page.getByRole("dialog", { name: "Tu sesión está por terminar" });
    await expect(aviso).toBeVisible();
    await page.keyboard.press("Tab");
    await expect(aviso.getByRole("button", { name: "Cerrar sesión" })).toBeInViewport();
    await page.keyboard.press("Tab");
    await expect(aviso.getByRole("button", { name: "Seguir conectado" })).toBeInViewport();
  });
});

test.describe("El aviso de sesión dice la verdad sobre lo no enviado (S4, Q-45)", () => {
  test.beforeEach(async ({ page }) => {
    await page.clock.install({ time: new Date("2026-12-07T12:00:00-06:00") });
    await page.goto("/mesa/solicitudes?rol=ti&vida=300");
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toBeVisible();
  });

  test("el aviso distingue lo enviado de lo no enviado y no promete lo contrario", async ({ page }) => {
    await page.clock.fastForward("03:05");
    const aviso = page.getByRole("dialog", { name: "Tu sesión está por terminar" });
    await expect(aviso).toContainText("Lo que ya enviaste se conserva; lo que no hayas enviado se perderá.");
    await expect(aviso).not.toContainText("no se pierde");
  });

  test("«Tu sesión expiró» avisa que lo no enviado no se guardó", async ({ page }) => {
    await page.clock.fastForward("05:05");
    await expect(page.getByRole("heading", { level: 1, name: "Tu sesión expiró" })).toBeVisible();
    await expect(page.getByText("Lo que no habías enviado no se guardó.")).toBeVisible();
  });
});

// S3 (Q-24 se conserva): con poca altura los botones de decisión siguen a la vista y el contenido no queda
// reducido a una franja. 96 px son unas cuatro líneas de texto.
const ALTURA_MINIMA_LEGIBLE = 96;

async function cuerpoLegible(page: import("@playwright/test").Page): Promise<void> {
  const medida = await page.locator(".ventana__cuerpo").evaluate((el) => ({ visible: el.clientHeight, total: el.scrollHeight }));
  expect(medida.visible).toBeGreaterThanOrEqual(Math.min(medida.total, ALTURA_MINIMA_LEGIBLE));
}

test.describe("Ventanas con poca altura (S3)", () => {
  for (const tam of [{ width: 640, height: 360 }, { width: 320, height: 256 }]) {
    test(`confirmación de rechazo a ${tam.width}×${tam.height}`, async ({ page }) => {
      await page.setViewportSize(tam);
      await page.goto("/mesa/solicitudes/PROV-0039");
      await page.getByRole("button", { name: "Rechazar", exact: true }).click();
      await expect(page.getByRole("button", { name: "Rechazar solicitud" })).toBeInViewport();
      await expect(page.getByRole("button", { name: "Volver al borrador" })).toBeInViewport();
      await cuerpoLegible(page);
    });

    test(`confirmación de cierre a ${tam.width}×${tam.height}`, async ({ page }) => {
      await page.setViewportSize(tam);
      await page.goto("/ti/ALFA-TI-2026-000118?rol=ti");
      await page.getByRole("textbox", { name: "Solución" }).fill("Se reinició el servicio.");
      await page.getByRole("button", { name: "Cerrar ticket", exact: true }).click();
      await expect(page.getByRole("button", { name: "Confirmar cierre" })).toBeInViewport();
      await expect(page.getByRole("button", { name: "Volver" })).toBeInViewport();
      await cuerpoLegible(page);
    });
  }

  test("a 640×360 el borrador deja leer su contenido y mantiene los botones a la vista", async ({ page }) => {
    await page.setViewportSize({ width: 640, height: 360 });
    await page.goto("/mesa/solicitudes/PROV-0039");
    await expect(page.getByRole("button", { name: "Aprobar", exact: true })).toBeInViewport();
    await expect(page.getByRole("button", { name: "Rechazar", exact: true })).toBeInViewport();
    await cuerpoLegible(page);
  });
});

test.describe("La pila de ventanas es robusta (revisión)", () => {
  test("cerrar dos veces una ventana no saca de la pila a otra que sigue abierta", async ({ page }) => {
    await page.goto("/acceso?rol=ninguno");
    const cerradas = await page.evaluate(async () => {
      const modulo = "/src/core/modal.ts";
      const { activarModal } = (await import(/* @vite-ignore */ modulo)) as typeof import("../../src/core/modal.ts");
      const crear = (): { dialogo: HTMLElement; fondo: HTMLElement } => {
        const fondo = document.createElement("main");
        const dialogo = document.createElement("div");
        document.body.append(fondo, dialogo);
        return { dialogo, fondo };
      };
      const a = crear();
      const b = crear();
      let cierresDeB = 0;
      const cerrarA = activarModal({ ...a, alCerrar: () => undefined, devolverFoco: () => null });
      const cerrarB = activarModal({ ...b, alCerrar: () => { cierresDeB += 1; }, devolverFoco: () => null });
      cerrarA();
      cerrarA(); // segunda llamada: no debe afectar a B
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
      cerrarB();
      return cierresDeB;
    });
    expect(cerradas).toBe(1);
  });
});
