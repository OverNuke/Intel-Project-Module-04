import { expect, test, type Page } from "@playwright/test";
import { resolve } from "node:path";

// Manual fallback form (SDD 015), against the mock API: it checks the screens, not the backend rules.
const ENLACE = "Llenar la solicitud a mano";

async function llenarVpn(page: Page): Promise<void> {
  await page.getByLabel("Categoría").selectOption({ label: "Red y VPN · VPN" });
  await page.getByLabel("Qué ocurre").fill("No conecta la VPN");
  await page.getByLabel("Desde cuándo").fill("hoy");
  await page.getByLabel("sistema operativo").fill("Windows 11");
  await page.getByLabel("tipo de conexión").fill("VPN");
  await page.getByLabel("mensaje de error").fill("tiempo de espera agotado");
}

test.describe("Formulario manual", () => {
  test("el chat ofrece el formulario solo cuando Ariadna no está disponible", async ({ page }) => {
    await page.goto("/chat/falla-modelo"); // the team was already told: no link
    await expect(page.locator("#hilo .msg").last()).toBeVisible();
    await expect(page.getByRole("link", { name: ENLACE })).toHaveCount(0);
    await page.goto("/chat/sin-servicio");
    await page.getByRole("link", { name: ENLACE }).click();
    await expect(page).toHaveURL(/\/formulario\/sin-servicio$/);
    await expect(page.getByRole("heading", { name: "Llenar la solicitud" })).toBeFocused();
  });

  test("no hay forma de elegir prioridad, impacto ni urgencia", async ({ page }) => {
    await page.goto("/formulario/sin-servicio");
    await llenarVpn(page);
    for (const nombre of [/prioridad/i, /^impacto/i, /urgencia/i]) await expect(page.getByLabel(nombre)).toHaveCount(0);
  });

  test("al enviar queda en revisión, sin folio ni prioridad", async ({ page }) => {
    await page.goto("/formulario/sin-servicio");
    await llenarVpn(page);
    await page.getByRole("button", { name: "Enviar solicitud" }).click();
    await expect(page).toHaveURL(/\/chat\//);
    await expect(page.getByText("Referencia provisional")).toBeVisible();
    await expect(page.locator("#hilo")).not.toContainText("ALFA-TI-");
  });

  test("lo que falta se señala en su campo y no se pierde lo escrito", async ({ page }) => {
    await page.goto("/formulario/sin-servicio");
    await page.getByRole("button", { name: "Enviar solicitud" }).click();
    await expect(page.getByRole("alert")).toContainText("Elige una categoría.");
    await llenarVpn(page);
    await page.getByLabel("sistema operativo").fill("");
    await page.getByRole("button", { name: "Enviar solicitud" }).click();
    await expect(page.getByLabel("sistema operativo")).toHaveAttribute("aria-invalid", "true");
    await expect(page.getByLabel("sistema operativo")).toBeFocused();
    await expect(page.getByLabel("Qué ocurre")).toHaveValue("No conecta la VPN");
    await expect(page).toHaveURL(/\/formulario\//);
  });

  test("si el formulario ya no está disponible se dice y se puede volver al chat", async ({ page }) => {
    await page.goto("/formulario/falla-modelo");
    await llenarVpn(page);
    await page.getByRole("button", { name: "Enviar solicitud" }).click();
    await expect(page.getByRole("alert")).toContainText("El formulario ya no está disponible");
    await expect(page.getByRole("link", { name: "Volver al chat" })).toHaveAttribute("href", "/chat/falla-modelo");
  });

  for (const tema of ["light", "dark"] as const) {
    test(`sin violaciones serias de axe (${tema})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: tema });
      await page.goto("/formulario/sin-servicio");
      await llenarVpn(page);
      await page.addScriptTag({ path: resolve("node_modules/axe-core/axe.min.js") });
      const serias = await page.evaluate(async () => {
        const { axe } = window as unknown as { axe: { run(): Promise<{ violations: Array<{ id: string; impact: string }> }> } };
        return (await axe.run()).violations.filter((v) => v.impact === "serious" || v.impact === "critical").map((v) => v.id);
      });
      expect(serias).toEqual([]);
    });
  }

  for (const ancho of [375, 1440]) {
    test(`cabe sin desplazamiento horizontal a ${ancho} px`, async ({ page }) => {
      await page.setViewportSize({ width: ancho, height: 900 });
      await page.goto("/formulario/sin-servicio");
      await llenarVpn(page);
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      await page.screenshot({ path: `test-results/formulario-${ancho}.png`, fullPage: true });
    });
  }
});
