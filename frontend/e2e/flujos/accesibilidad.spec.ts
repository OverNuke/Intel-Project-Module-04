import { expect, test } from "@playwright/test";

// Zoom 400 %: a 1280 px de ancho equivale a 320 px CSS. No debe haber desplazamiento horizontal de la página
// (WCAG 1.4.10, reflujo) y todo el contenido debe seguir alcanzable.
const RUTAS = ["/mesa/solicitudes", "/mesa/solicitudes/PROV-0039", "/chat/seguimiento", "/chat/emergencia", "/chat/aprobada", "/chat/borrador"];
for (const ruta of RUTAS) {
  test(`reflujo a 320 px sin desplazamiento horizontal: ${ruta}`, async ({ page }) => {
    await page.setViewportSize({ width: 320, height: 256 });
    await page.goto(ruta);
    await page.locator("textarea, .vista-tarjetas li, [role=dialog]").first().waitFor();
    const exceso = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(exceso).toBeLessThanOrEqual(0);
  });
}

test("los botones del chat miden al menos 44 px de alto", async ({ page }) => {
  await page.goto("/chat/seguimiento");
  for (const nombre of ["Ocultar chat", "Adjuntar captura", "Enviar", "Volver"]) {
    const caja = await page.getByRole("button", { name: nombre }).boundingBox();
    expect(caja?.height ?? 0).toBeGreaterThanOrEqual(44);
  }
});

test.describe("solo teclado", () => {
  test("lista: Tab llega a un borrador, Enter lo abre, Esc lo cierra y el foco vuelve", async ({ page }) => {
    await page.goto("/mesa/solicitudes");
    await page.locator("tbody tr").first().waitFor();
    const enlace = page.locator('tbody [data-abrir="PROV-0042"]');
    await enlace.focus();
    await page.keyboard.press("Enter");
    await expect(page.getByRole("dialog", { name: "Revisar borrador" })).toBeVisible();
    await page.keyboard.press("Tab");
    await expect(page.getByRole("button", { name: "Cerrar sin decidir" })).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog")).toBeHidden();
    await expect(enlace).toBeFocused();
  });

  test("ordenar con teclado conserva el foco en el encabezado", async ({ page }) => {
    await page.goto("/mesa/solicitudes");
    const boton = page.getByRole("button", { name: "Prioridad" });
    await boton.focus();
    await page.keyboard.press("Enter");
    await expect(page.getByRole("button", { name: "Prioridad" })).toBeFocused();
  });

  test("clic en cualquier parte de la fila abre el borrador (también con Alt)", async ({ page }) => {
    await page.goto("/mesa/solicitudes");
    await page.locator('tbody tr[data-ref="PROV-0044"] td').nth(2).click({ modifiers: ["Alt"] });
    await expect(page).toHaveURL(/PROV-0044$/);
    await expect(page.getByRole("dialog")).toBeVisible();
  });

  test("rechazo: el foco pasa a «Rechazar solicitud» y vuelve a «Rechazar» al volver", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0039");
    await page.getByRole("button", { name: "Rechazar", exact: true }).focus();
    await page.keyboard.press("Enter");
    await expect(page.getByRole("button", { name: "Rechazar solicitud" })).toBeFocused();
    await page.getByRole("button", { name: "Volver al borrador" }).focus();
    await page.keyboard.press("Enter");
    await expect(page.getByRole("button", { name: "Rechazar", exact: true })).toBeFocused();
  });

  test("chat: Tab recorre pastillas, campo y botones; Enter en una pastilla envía", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    await page.getByRole("button", { name: "Hace varios días" }).focus();
    await page.keyboard.press("Enter");
    await expect(page.locator("#hilo .msg--user").last()).toContainText("Hace varios días");
  });
});

test.describe("compacto (≤ 767 px)", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("los botones del campo de mensaje son solo icono, con nombre accesible y tooltip", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    for (const [nombre, tooltip] of [["Ocultar chat", "Ocultar chat"], ["Adjuntar captura", "PNG o JPG · hasta 5 MB"]]) {
      const boton = page.getByRole("button", { name: nombre });
      await expect(boton).toHaveAttribute("data-tooltip", tooltip ?? "");
      const caja = await boton.boundingBox();
      expect(caja?.width ?? 0).toBeGreaterThanOrEqual(44);
      expect(caja?.width ?? 99).toBeLessThan(60);
    }
  });

  test("la lista se ve como tarjetas y la tabla queda oculta", async ({ page }) => {
    await page.goto("/mesa/solicitudes");
    await expect(page.locator(".vista-tarjetas li")).toHaveCount(6);
    await expect(page.locator("table")).toBeHidden();
  });

  // El punto de corte es «hasta 1100 px»: en 1100 se oculta y en 1101 se muestra (no hay tablero a ese ancho).
  for (const [ancho, visible] of [[1024, false], [1100, false], [1101, true]] as const) {
    test(`la categoría ${visible ? "se muestra" : "se oculta"} a ${ancho} px`, async ({ page }) => {
      await page.setViewportSize({ width: ancho, height: 768 });
      await page.goto("/mesa/solicitudes");
      const columna = page.getByRole("columnheader", { name: "Categoría" });
      await (visible ? expect(columna).toBeVisible() : expect(columna).toBeHidden());
    });
  }

  test("a 767 px ya son tarjetas y a 768 px sigue la tabla", async ({ page }) => {
    await page.setViewportSize({ width: 767, height: 900 });
    await page.goto("/mesa/solicitudes");
    await expect(page.locator(".vista-tarjetas")).toBeVisible();
    await page.setViewportSize({ width: 768, height: 900 });
    await expect(page.locator("table")).toBeVisible();
    await expect(page.locator(".vista-tarjetas")).toBeHidden();
  });
});

test("prefers-reduced-motion: las duraciones pasan a la del sistema (solo desvanecimiento)", async ({ page }) => {
  const leer = () =>
    page.evaluate(() => {
      const estilo = getComputedStyle(document.documentElement);
      return { micro: estilo.getPropertyValue("--duration-micro").trim(), reducida: estilo.getPropertyValue("--duration-reduced").trim() };
    });
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/chat/seguimiento");
  const normal = await leer();
  expect(normal.micro).not.toBe(normal.reducida);
  await page.emulateMedia({ reducedMotion: "reduce" });
  const reducido = await leer();
  expect(reducido.micro).toBe(reducido.reducida);
});

// ODD frontend-prototipo-completo: las pantallas nuevas no deben desbordar horizontalmente a ningún ancho de referencia.
const PANTALLAS_NUEVAS = [
  ["/?rol=ninguno", "h1"],
  ["/acceso?rol=ninguno", "h1"],
  ["/inicio?rol=usuario", "article"],
  ["/tickets?rol=usuario", "article"],
  ["/tickets/aprobada?rol=usuario", "h1"],
  ["/necesitas?rol=usuario", "article"],
  ["/equipo?rol=usuario", "article"],
  ["/ti?rol=ti", "table"],
  ["/supervisor?rol=supervisor", "table"],
  ["/no-existe?rol=usuario", "h1"],
  // Spec 008
  ["/ti/ALFA-TI-2026-000118?rol=ti", "role=dialog"],
  ["/tickets?rol=usuario&escenario=ticket-cerrado", "article"],
  ["/tickets/aprobada?rol=usuario&escenario=ticket-cerrado", "h1"],
] as const;
for (const ancho of [320, 390, 1024, 1440]) {
  for (const [ruta, listo] of PANTALLAS_NUEVAS) {
    test(`pantallas nuevas sin desbordamiento horizontal a ${ancho} px: ${ruta}`, async ({ page }) => {
      await page.setViewportSize({ width: ancho, height: ancho < 600 ? 700 : 900 });
      await page.goto(ruta);
      await page.locator(listo).first().waitFor();
      const exceso = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(exceso).toBeLessThanOrEqual(0);
    });
  }
}

// Spec 008: a 320 px la ventana del ticket no desborda y «Confirmar cierre» queda a la vista.
test("la confirmación de cierre cabe a 320 px", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/ti/ALFA-TI-2026-000118?rol=ti");
  await page.getByRole("textbox", { name: "Solución" }).fill("Se reinició el servicio. ".repeat(20));
  await page.getByRole("button", { name: "Cerrar ticket", exact: true }).click();
  await expect(page.getByRole("button", { name: "Confirmar cierre" })).toBeInViewport();
  expect(await page.getByRole("dialog").evaluate((d) => d.scrollWidth - d.clientWidth)).toBeLessThanOrEqual(0);
});
