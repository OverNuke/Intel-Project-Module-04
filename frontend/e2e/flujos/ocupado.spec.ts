// SDD 014, RC-10: while a decision is being sent, the pressed button shows it.
import { expect, test, type Locator } from "@playwright/test";

const LARGO = { timeout: 15_000 };

async function seVeTrabajando(boton: Locator): Promise<void> {
  await expect(boton).toHaveAttribute("aria-busy", "true");
  await expect(boton.locator('use[href="#i-rotate-cw"]')).toHaveCount(1);
  await expect(boton).toHaveCSS("cursor", "progress");
  await expect(boton).toBeFocused();
  // A second click changes nothing: the button keeps showing that it is working.
  await boton.click({ force: true });
  await expect(boton).toHaveAttribute("aria-busy", "true");
}

test("mesa: aprobar", async ({ page }) => {
  await page.goto("/mesa/solicitudes/PROV-0039?rol=ti&escenario=lento");
  const boton = page.getByRole("dialog").getByRole("button", { name: "Aprobar", exact: true });
  await boton.click(LARGO);
  await seVeTrabajando(boton);
  await expect(page).toHaveURL(/PROV-0039\/resultado/, LARGO);
});

test("mesa: rechazar", async ({ page }) => {
  await page.goto("/mesa/solicitudes/PROV-0039?rol=ti&escenario=lento");
  await page.getByRole("button", { name: "Rechazar", exact: true }).click(LARGO);
  const boton = page.getByRole("button", { name: "Rechazar solicitud" });
  await boton.click();
  await seVeTrabajando(boton);
  await expect(page).toHaveURL(/PROV-0039\/resultado/, LARGO);
});

test("TI: cerrar ticket", async ({ page }) => {
  await page.goto("/ti/ALFA-TI-2026-000118?rol=ti&escenario=lento");
  await page.getByRole("textbox", { name: "Solución" }).fill("Se reinició el servicio.", LARGO);
  await page.getByRole("button", { name: "Cerrar ticket", exact: true }).click();
  const boton = page.getByRole("button", { name: "Confirmar cierre" });
  await boton.click();
  await seVeTrabajando(boton);
  await expect(boton).toHaveCount(0, LARGO);
});
