import { expect, test, type Page } from "@playwright/test";

// Spec 008 §5 y riesgo 1: la única defensa contra un cierre equivocado es la confirmación, así que un doble clic o
// una tecla sostenida sobre «Cerrar ticket» no pueden confirmar. Salió de la verificación independiente.
const NUEVO = "ALFA-TI-2026-000118";

const grupo = (p: Page) => p.getByRole("dialog").getByRole("group", { name: `¿Cerrar ${NUEVO}? No se puede reabrir.` });
const botonCerrar = (p: Page) => p.getByRole("dialog").getByRole("button", { name: "Cerrar ticket", exact: true });

async function conSolucion(page: Page): Promise<void> {
  await page.goto("/ti?rol=ti");
  await page.getByRole("link", { name: NUEVO }).click();
  await page.getByRole("dialog").getByRole("textbox", { name: "Solución" }).fill("Se renovó el perfil de VPN.");
}

async function sigueSinCerrar(page: Page): Promise<void> {
  await page.waitForTimeout(500);
  await expect(grupo(page)).toBeVisible();
  await expect(page.getByRole("dialog").getByRole("status")).toHaveCount(0);
}

for (const [width, height] of [[1280, 800], [768, 900], [320, 640]] as const) {
  for (const pausa of [150, 450]) {
    test(`dos clics en el mismo punto, a ${pausa} ms, no cierran el ticket (${width}px)`, async ({ page }) => {
      await page.setViewportSize({ width, height });
      await conSolucion(page);
      await botonCerrar(page).scrollIntoViewIfNeeded();
      const caja = await botonCerrar(page).boundingBox();
      expect(caja).not.toBeNull();
      if (!caja) return;
      const x = caja.x + caja.width / 2;
      const y = caja.y + caja.height / 2;
      await page.mouse.click(x, y);
      await page.waitForTimeout(pausa);
      await page.mouse.click(x, y);
      await sigueSinCerrar(page);
    });
  }
}

test("Enter sostenido no cierra el ticket, ni siquiera cuando el botón ya está activo", async ({ page }) => {
  await conSolucion(page);
  await botonCerrar(page).focus();
  await page.keyboard.down("Enter");
  for (let i = 0; i < 6; i++) {
    await page.waitForTimeout(200);
    await page.keyboard.down("Enter"); // repetición de la tecla (`repeat: true`)
  }
  await page.keyboard.up("Enter");
  await sigueSinCerrar(page);
});

test("pasado un momento, «Confirmar cierre» se activa y cierra", async ({ page }) => {
  await conSolucion(page);
  await botonCerrar(page).click();
  const confirmar = page.getByRole("dialog").getByRole("button", { name: "Confirmar cierre" });
  await expect(confirmar).toHaveAttribute("aria-disabled", "true");
  await expect(confirmar).not.toHaveAttribute("aria-disabled", "true");
  await page.keyboard.press("Enter"); // el foco ya está en «Confirmar cierre»
  await expect(page.getByRole("dialog").getByRole("status")).toContainText(`Ticket ${NUEVO} cerrado.`);
});
