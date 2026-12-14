import { expect, test, type Page } from "@playwright/test";
import { resolve } from "node:path";

// TI decides on a manually filled draft (SDD 015). Mock API: priorities come from the data, never from the client.
const MANUAL = "/mesa/solicitudes/PROV-0050?escenario=manual";

async function elegir(page: Page, impacto: string, urgencia: string): Promise<void> {
  await page.getByLabel("Impacto").selectOption(impacto);
  await page.getByLabel("Urgencia").selectOption(urgencia);
}

test.describe("Mesa · borrador llenado a mano", () => {
  test("la lista lo muestra sin prioridad", async ({ page }) => {
    await page.goto("/mesa/solicitudes?escenario=manual");
    const fila = page.locator('tbody tr[data-ref="PROV-0050"]');
    await expect(fila).toContainText("Sin prioridad");
  });

  test("el borrador no tiene prioridad, no dice que lo preparó Ariadna y no aprueba sin impacto y urgencia", async ({ page }) => {
    await page.goto(MANUAL);
    const ventana = page.getByRole("dialog");
    await expect(ventana).toContainText("Sin prioridad");
    await expect(ventana).toContainText("Llenado a mano");
    await expect(ventana).not.toContainText("Preparado por Ariadna");
    await ventana.getByRole("button", { name: "Aprobar" }).click();
    await expect(ventana.getByRole("alert")).toContainText("Elige impacto y urgencia.");
    await expect(page).not.toHaveURL(/resultado/);
  });

  test("la vista previa muestra la prioridad que mandó el servidor y aprobar da folio", async ({ page }) => {
    await page.goto(MANUAL);
    const ventana = page.getByRole("dialog");
    await elegir(page, "Medio", "Media");
    await expect(ventana.getByRole("status")).toContainText("Media");
    await ventana.getByRole("button", { name: "Aprobar" }).click();
    await expect(page.getByRole("heading", { name: "Solicitud aprobada" })).toBeVisible();
  });

  test("si la combinación transfiere, el botón lo dice y no nace folio", async ({ page }) => {
    await page.goto(MANUAL);
    const ventana = page.getByRole("dialog");
    await elegir(page, "Alto", "Alta");
    await expect(ventana.getByRole("status")).toContainText("Crítica");
    await expect(ventana.getByRole("button", { name: "Aprobar" })).toHaveCount(0);
    await ventana.getByRole("button", { name: "Marcar como transferida" }).click();
    await expect(page.getByRole("heading", { name: "Solicitud transferida" })).toBeVisible();
    await expect(page.locator(".resultado")).not.toContainText("ALFA-TI-");
  });

  test("un borrador del chat se revisa como antes, sin selectores", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0039");
    const ventana = page.getByRole("dialog");
    await expect(ventana).toContainText("Preparado por Ariadna");
    await expect(ventana.getByRole("combobox")).toHaveCount(0);
  });

  for (const ancho of [375, 1440]) {
    test(`cabe y pasa axe a ${ancho} px`, async ({ page }) => {
      await page.setViewportSize({ width: ancho, height: 900 });
      await page.goto(MANUAL);
      await elegir(page, "Alto", "Alta");
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      await page.addScriptTag({ path: resolve("node_modules/axe-core/axe.min.js") });
      const serias = await page.evaluate(async () => {
        const { axe } = window as unknown as { axe: { run(): Promise<{ violations: Array<{ id: string; impact: string }> }> } };
        return (await axe.run()).violations.filter((v) => v.impact === "serious" || v.impact === "critical").map((v) => v.id);
      });
      expect(serias).toEqual([]);
      await page.getByRole("dialog").getByRole("status").scrollIntoViewIfNeeded(); // the decision sits below the description
      await page.screenshot({ path: `test-results/mesa-manual-${ancho}.png` });
    });
  }
});
