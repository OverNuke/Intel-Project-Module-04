import { expect, test } from "@playwright/test";

test.describe("Mesa · lista (A1)", () => {
  test("muestra 6 borradores, primero el que vence antes", async ({ page }) => {
    await page.goto("/mesa/solicitudes");
    await expect(page.getByRole("heading", { name: "Por aprobar (6)" })).toBeVisible();
    const filas = page.locator("tbody tr");
    await expect(filas).toHaveCount(6);
    await expect(filas.first()).toContainText("PROV-0039");
    await expect(filas.last()).toContainText("PROV-0048");
  });

  test("ordenar por Prioridad cambia aria-sort y el orden", async ({ page }) => {
    await page.goto("/mesa/solicitudes");
    const th = page.getByRole("columnheader", { name: "Prioridad" });
    await expect(th).toHaveAttribute("aria-sort", "none");
    await page.getByRole("button", { name: "Prioridad" }).click();
    await expect(th).toHaveAttribute("aria-sort", "ascending");
    await expect(page.locator("tbody tr").first()).toContainText("Crítica");
    await page.getByRole("button", { name: "Prioridad" }).click();
    await expect(th).toHaveAttribute("aria-sort", "descending");
    await expect(page.locator("tbody tr").first()).toContainText("Baja");
  });

  test("vacía, error y cargando", async ({ page }) => {
    await page.goto("/mesa/solicitudes?escenario=vacia");
    await expect(page.getByText("No hay solicitudes por aprobar.")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Por aprobar (0)" })).toBeVisible();

    await page.goto("/mesa/solicitudes?escenario=error");
    await expect(page.getByRole("alert")).toContainText("No pudimos cargar las solicitudes por aprobar.");
    await expect(page.getByRole("button", { name: "Reintentar" })).toBeVisible();

    await page.goto("/mesa/solicitudes?escenario=lento");
    await expect(page.getByRole("status")).toContainText("Cargando solicitudes por aprobar…");
  });
});

test.describe("Mesa · borrador (A2)", () => {
  test("clic abre el borrador; Esc cierra sin decidir y devuelve el foco al enlace", async ({ page }) => {
    await page.goto("/mesa/solicitudes");
    const enlace = page.locator('tbody [data-abrir="PROV-0039"]');
    await enlace.click();
    await expect(page).toHaveURL(/\/mesa\/solicitudes\/PROV-0039$/);
    const dialogo = page.getByRole("dialog", { name: "Revisar borrador" });
    await expect(dialogo).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(dialogo).toBeHidden();
    await expect(page).toHaveURL(/\/mesa\/solicitudes$/);
    await expect(enlace).toBeFocused();
    await expect(page.getByRole("heading", { name: "Por aprobar (6)" })).toBeVisible();
  });

  test("Atrás cierra la ventana y no decide nada", async ({ page }) => {
    await page.goto("/mesa/solicitudes");
    await page.locator('tbody [data-abrir="PROV-0042"]').click();
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.goBack();
    await expect(page.getByRole("dialog")).toBeHidden();
    await expect(page.locator("tbody tr")).toHaveCount(6);
  });

  test("enlace directo abre la ventana sobre la lista y Esc vuelve a la lista", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0039");
    await expect(page.getByRole("dialog", { name: "Revisar borrador" })).toBeVisible();
    await expect(page.locator("tbody tr")).toHaveCount(6);
    await page.keyboard.press("Escape");
    await expect(page).toHaveURL(/\/mesa\/solicitudes$/);
    await expect(page.locator('tbody [data-abrir="PROV-0039"]')).toBeFocused();
  });

  test("el fondo queda inerte y el foco queda atrapado en la ventana", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0039");
    const dialogo = page.getByRole("dialog");
    await expect(dialogo).toBeVisible();
    await expect(page.locator("[data-fondo]")).toHaveAttribute("inert", "");
    for (let i = 0; i < 12; i++) {
      await page.keyboard.press("Tab");
      expect(await page.evaluate(() => !!document.activeElement?.closest('[role="dialog"]'))).toBe(true);
    }
  });

  test("Rechazar pide confirmación dentro de la misma ventana", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0039");
    await page.getByRole("button", { name: "Rechazar", exact: true }).click();
    const grupo = page.getByRole("group", { name: "¿Rechazar esta solicitud?" });
    await expect(grupo).toBeVisible();
    await expect(page.getByRole("dialog")).toHaveCount(1);
    await expect(grupo).toContainText("El ticket no se registrará y avisaremos al usuario.");
    await page.getByRole("button", { name: "Volver al borrador" }).click();
    await expect(grupo).toBeHidden();
    await expect(page.getByRole("button", { name: "Aprobar" })).toBeVisible();
    await page.getByRole("button", { name: "Rechazar", exact: true }).click();
    await page.getByRole("button", { name: "Rechazar solicitud" }).click();
    await expect(page).toHaveURL(/PROV-0039\/resultado$/);
    await expect(page.getByRole("heading", { name: "Solicitud rechazada" })).toBeVisible();
    await expect(page.getByText("El usuario ya recibió el aviso.")).toBeVisible();
  });

  test("doble clic en Aprobar registra una sola decisión", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0039");
    await page.getByRole("button", { name: "Aprobar" }).dblclick();
    await expect(page).toHaveURL(/PROV-0039\/resultado$/);
    await expect(page.getByRole("heading", { name: "Solicitud aprobada" })).toBeVisible();
    await expect(page.getByText("ya tiene una decisión")).toHaveCount(0);
    await expect(page.getByText("ALFA-TI-2026-000123")).toBeVisible();
  });

  test("decidir dos veces desde la app muestra «ya tiene una decisión»", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0042");
    await page.getByRole("button", { name: "Aprobar" }).click();
    await expect(page.getByRole("heading", { name: "Solicitud aprobada" })).toBeVisible();
    await page.goto("/mesa/solicitudes/PROV-0042?escenario=ya-decidida");
    await page.getByRole("button", { name: "Aprobar" }).click();
    await expect(page.getByRole("heading", { name: "Esta solicitud ya tiene una decisión" })).toBeVisible();
    await expect(page.getByText("Nadie puede decidir dos veces.")).toBeVisible();
  });

  test("si falla el registro, la ventana sigue abierta y no se decide nada", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0039?escenario=error");
    await page.getByRole("button", { name: "Aprobar" }).click();
    await expect(page.getByRole("dialog").getByRole("alert")).toContainText("No pudimos registrar tu decisión.");
    await expect(page.getByRole("dialog")).toBeVisible();
    await expect(page).toHaveURL(/PROV-0039/);
    await expect(page).not.toHaveURL(/resultado/);
  });

  test("llegó tarde: la decisión se ignora", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0039?escenario=tarde");
    await page.getByRole("button", { name: "Aprobar" }).click();
    await expect(page.getByRole("alert")).toContainText("Tu decisión llegó tarde");
    await page.getByRole("button", { name: "Volver a la lista" }).click();
    await expect(page).toHaveURL(/\/mesa\/solicitudes(\?.*)?$/);
  });

  test("los datos personales aparecen como marcas, nunca como valores", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0039");
    const descripcion = page.getByRole("group", { name: "Descripción" });
    await expect(descripcion.locator(".chip.marca")).toHaveCount(2);
    await expect(descripcion).toContainText("[EXT]");
    await expect(descripcion).toContainText("[NOMBRE]");
  });

  test("un borrador inexistente vuelve a la lista", async ({ page }) => {
    await page.goto("/mesa/solicitudes/NO-EXISTE");
    await expect(page).toHaveURL(/\/mesa\/solicitudes$/);
  });
});

// ODD frontend-prototipo-completo (A-4, aprobado por Keff): `/` ya no redirige a la lista; con sesión lleva a Inicio.
test("`/` con sesión lleva a Inicio y `/resultado` sin decisión vuelve a la lista", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveURL(/\/inicio$/);
  await page.goto("/mesa/solicitudes/PROV-0045/resultado");
  await expect(page).toHaveURL(/\/mesa\/solicitudes$/);
});
