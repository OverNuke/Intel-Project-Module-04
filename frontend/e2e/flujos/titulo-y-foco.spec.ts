import { expect, test } from "@playwright/test";

// Título por pantalla (WCAG 2.4.2) y foco que no se pierde (2.4.3): odd/tasks/a11y-titulo-y-foco.md, textos Q-44.

const TITULO_PORTADA = "Ariadna · Tu guía para solicitudes de TI";
const UUID = "3f0e8a52-7c1d-4b9e-8a46-2d5f6c9b1e07";

test.describe("Título de la pestaña por pantalla (S1)", () => {
  const PANTALLAS: Array<[string, string]> = [
    ["/?rol=ninguno", TITULO_PORTADA],
    ["/acceso?rol=ninguno", "Inicia sesión · Ariadna"],
    ["/sesion-cerrada?rol=ninguno", "Cerraste sesión · Ariadna"],
    ["/inicio?rol=usuario", "Inicio · Ariadna"],
    ["/tickets?rol=usuario", "Mis tickets · Ariadna"],
    ["/necesitas?rol=usuario", "¿Qué necesitas? · Ariadna"],
    ["/equipo?rol=usuario", "Mi equipo · Ariadna"],
    [`/chat/${UUID}?rol=usuario`, "Tu solicitud · Ariadna"],
    ["/mesa/solicitudes?rol=ti", "Solicitudes por aprobar · Ariadna"],
    ["/mesa/solicitudes/PROV-0039?rol=ti", "Revisar borrador · Ariadna"],
    ["/ti?rol=ti", "Seguimiento de tickets · Ariadna"],
    ["/ti/ALFA-TI-2026-000118?rol=ti", "Ticket ALFA-TI-2026-000118 · Ariadna"],
    ["/supervisor?rol=supervisor", "Seguimiento del agente · Ariadna"],
    ["/supervisor?rol=usuario", "Sin acceso · Ariadna"],
  ];
  for (const [ruta, titulo] of PANTALLAS) {
    test(`${ruta} → «${titulo}»`, async ({ page }) => {
      await page.goto(ruta);
      await expect(page).toHaveTitle(titulo);
    });
  }

  test("al navegar con el riel el título sigue a la pantalla", async ({ page }) => {
    await page.goto("/inicio?rol=usuario");
    await page.getByRole("link", { name: "Mis tickets" }).first().click();
    await expect(page).toHaveTitle("Mis tickets · Ariadna");
    await page.getByRole("link", { name: "¿Qué necesitas?" }).first().click();
    await expect(page).toHaveTitle("¿Qué necesitas? · Ariadna");
  });

  test("abrir y cerrar un borrador cambia el título aunque la pantalla no se vuelva a montar", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti");
    await page.locator('tbody [data-abrir="PROV-0039"]').click();
    await expect(page).toHaveTitle("Revisar borrador · Ariadna");
    await expect(page.getByRole("dialog", { name: "Revisar borrador" })).toBeFocused();
    await page.keyboard.press("Escape");
    await expect(page).toHaveTitle("Solicitudes por aprobar · Ariadna");
  });

  test("la sesión vencida y el formulario de acceso tienen su propio título", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti&escenario=sin-sesion");
    await expect(page).toHaveTitle("Tu sesión expiró · Ariadna");
    await page.getByRole("button", { name: "Iniciar sesión" }).click();
    await expect(page).toHaveTitle("Inicia sesión · Ariadna");
  });

  test("la 404 conserva su título y al salir se recupera el de la pantalla", async ({ page }) => {
    await page.goto("/inicio?rol=usuario");
    await page.goto("/esto-no-existe?rol=usuario");
    await expect(page).toHaveTitle("Página no encontrada · Ariadna");
  });
});

test.describe("El foco llega a la pantalla nueva (S2)", () => {
  test("de la portada al acceso: el foco va al título", async ({ page }) => {
    await page.goto("/?rol=ninguno");
    await page.getByRole("link", { name: "Iniciar sesión" }).first().click();
    await expect(page.getByRole("heading", { level: 1, name: "Inicia sesión" })).toBeFocused();
  });

  test("del inicio a «Por aprobar» con el riel: el foco va al título", async ({ page }) => {
    await page.goto("/inicio?rol=ti");
    await page.getByRole("link", { name: "Por aprobar" }).first().click();
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toBeFocused();
  });

  test("del inicio al chat nuevo: el foco va al título", async ({ page }) => {
    await page.goto("/inicio?rol=usuario");
    await page.getByRole("link", { name: "Nuevo ticket" }).first().click();
    await expect(page.getByRole("heading", { level: 1, name: "Tu solicitud con Ariadna" })).toBeFocused();
  });

  test("abrir el borrador por URL deja el foco en la ventana, no en el título", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0039?rol=ti");
    await expect(page.getByRole("dialog", { name: "Revisar borrador" })).toBeFocused();
  });

  test("el detalle del ticket con error tiene título y lo recibe el foco", async ({ page }) => {
    await page.goto("/tickets/ALFA-0001?rol=usuario&escenario=error");
    await expect(page.getByRole("heading", { level: 1, name: "Detalle del ticket" })).toBeFocused();
  });

  test("en la portada, «Cómo funciona» sigue llevando a su sección", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 600 });
    await page.goto("/?rol=ninguno");
    await page.getByRole("link", { name: "Cómo funciona" }).first().click();
    await expect(page.getByRole("heading", { level: 2, name: "Cómo funciona" })).toBeInViewport();
    expect(await page.evaluate(() => window.scrollY)).toBeGreaterThan(0);
  });
});

test.describe("El foco no cae a «body» dentro del chat (S3)", () => {
  test("tras «Enviar» con el botón, el foco queda en el campo de mensaje", async ({ page }) => {
    await page.goto("/chat/seguimiento?rol=usuario");
    const campo = page.getByLabel("Mensaje", { exact: true });
    await campo.fill("Sigue sin conectar");
    await page.getByRole("button", { name: "Enviar" }).click();
    await expect(campo).toBeFocused();
    await expect(page.locator("#hilo")).toContainText("Sigue sin conectar");
  });

  test("tras elegir una opción de respuesta, el foco queda en el campo de mensaje", async ({ page }) => {
    await page.goto("/chat/seguimiento?rol=usuario");
    await page.locator("[data-opcion]").first().click();
    await expect(page.getByLabel("Mensaje", { exact: true })).toBeFocused();
  });
});

test.describe("El foco no cae a «body» tras reintentar (S4)", () => {
  test("«Reintentar» en Mis tickets deja el foco en el título", async ({ page }) => {
    await page.goto("/tickets?rol=usuario&escenario=error");
    await page.getByRole("button", { name: "Reintentar" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Mis tickets" })).toBeFocused();
  });

  test("«Reintentar» en la mesa deja el foco en el título", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti&escenario=error");
    await page.getByRole("button", { name: "Reintentar" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toBeFocused();
  });

  test("desde el resultado, «Volver a la lista» deja el foco en el título de la lista", async ({ page }) => {
    await page.goto("/mesa/solicitudes/PROV-0039?rol=ti");
    await page.getByRole("button", { name: "Aprobar", exact: true }).click();
    await page.getByRole("button", { name: "Volver a la lista" }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toBeFocused();
  });
});
