import { expect, test, type Page } from "@playwright/test";

// ODD frontend-prototipo-completo, E1: armazón (riel + barra superior + menú de perfil), guardas por rol y
// errores de acceso. El simulado arranca con `?rol=usuario|ti|supervisor|ninguno` (por omisión, ti).

const rail = (p: Page) => p.getByRole("navigation", { name: "Secciones" });

test.describe("Guardas por sesión y rol", () => {
  test("sin sesión, una página privada lleva a «Inicia sesión»", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ninguno");
    await expect(page).toHaveURL(/\/acceso(\?|$)/);
  });

  test("sin sesión, el chat también lleva a «Inicia sesión»", async ({ page }) => {
    await page.goto("/chat/seguimiento?rol=ninguno");
    await expect(page).toHaveURL(/\/acceso(\?|$)/);
  });

  test("con sesión, `/` lleva a Inicio", async ({ page }) => {
    await page.goto("/?rol=usuario");
    await expect(page).toHaveURL(/\/inicio(\?|$)/);
  });

  test("Usuario en la mesa: «Sin acceso» nombra la sección y el rol que la necesita", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=usuario");
    await expect(page.getByRole("heading", { level: 1, name: "Sin acceso" })).toBeVisible();
    await expect(page.getByText("Solicitudes por aprobar es solo para TI.")).toBeVisible();
    await expect(page.getByRole("link", { name: "Ir a tu sección" })).toHaveAttribute("href", /\/inicio/);
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toHaveCount(0);
  });

  test("TI en «Seguimiento del agente»: Sin acceso, solo para Supervisor", async ({ page }) => {
    await page.goto("/supervisor?rol=ti");
    await expect(page.getByText("Seguimiento del agente es solo para Supervisor.")).toBeVisible();
  });

  test("Supervisor en la mesa: Sin acceso", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=supervisor");
    await expect(page.getByRole("heading", { level: 1, name: "Sin acceso" })).toBeVisible();
  });
});

test.describe("Armazón", () => {
  test("la barra superior muestra el nombre y el rol de la sesión", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti");
    const barra = page.getByRole("banner");
    await expect(barra.getByText("Ariadna", { exact: true })).toBeVisible();
    await expect(barra.getByRole("button", { name: /Luis Herrera/ })).toBeVisible();
    await expect(barra.getByText("TI", { exact: true })).toBeVisible();
  });

  test("el riel depende del rol", async ({ page }) => {
    const propios = ["Inicio", "Mis tickets", "¿Qué necesitas?", "Mi equipo"];
    const etiquetas = async () => {
      await expect(rail(page)).toBeVisible();
      return (await rail(page).getByRole("link").allInnerTexts()).map((t) => t.trim());
    };
    await page.goto("/mesa/solicitudes?rol=ti");
    expect(await etiquetas()).toEqual([...propios, "Seguimiento de tickets", "Por aprobar"]);
    await page.goto("/supervisor?rol=supervisor");
    expect(await etiquetas()).toEqual([...propios, "Seguimiento del agente"]);
    await page.goto("/mesa/solicitudes?rol=usuario");
    expect(await etiquetas()).toEqual(propios);
  });

  test("el riel marca la sección actual con aria-current", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti");
    await expect(rail(page).getByRole("link", { name: "Por aprobar" })).toHaveAttribute("aria-current", "page");
  });

  test("un enlace del riel navega sin recargar la página", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti");
    await page.evaluate(() => { (window as unknown as { __marca: number }).__marca = 1; });
    await rail(page).getByRole("link", { name: "Mis tickets" }).click();
    await expect(page).toHaveURL(/\/tickets(\?|$)/);
    expect(await page.evaluate(() => (window as unknown as { __marca?: number }).__marca)).toBe(1);
  });

  test("el menú de perfil abre con clic, cierra con Esc y devuelve el foco al botón", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=usuario&x=1");
    const boton = page.getByRole("button", { name: /Ana Ruiz/ });
    await expect(boton).toHaveAttribute("aria-expanded", "false");
    await boton.click();
    await expect(boton).toHaveAttribute("aria-expanded", "true");
    await expect(page.getByRole("menuitem", { name: "Cerrar sesión" })).toBeFocused();
    await expect(page.getByText("ana.ruiz@alfa.example")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(boton).toHaveAttribute("aria-expanded", "false");
    await expect(boton).toBeFocused();
  });

  test("«Cerrar sesión» lleva a «Sesión cerrada» y la página privada deja de abrir", async ({ page }) => {
    await page.goto("/chat/seguimiento?rol=usuario");
    await page.getByRole("button", { name: /Ana Ruiz/ }).click();
    await page.getByRole("menuitem", { name: "Cerrar sesión" }).click();
    await expect(page).toHaveURL(/\/sesion-cerrada(\?|$)/);
    await page.goBack();
    await expect(page).toHaveURL(/\/acceso(\?|$)/);
  });

  test("las pantallas existentes siguen dentro del armazón: la mesa conserva su título", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti");
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toBeVisible();
    await expect(page.getByRole("main")).toHaveCount(1);
  });
});

test.describe("Errores de acceso en la API", () => {
  test("un 401 en la mesa lleva a «Sesión expirada»", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti&escenario=sin-sesion");
    await expect(page).toHaveURL(/\/acceso(\?|$)/);
    await expect(page.getByRole("heading", { level: 1, name: "Tu sesión expiró" })).toBeVisible();
  });

  test("un 403 en la mesa lleva a «Sin acceso»", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti&escenario=sin-acceso");
    await expect(page.getByRole("heading", { level: 1, name: "Sin acceso" })).toBeVisible();
  });
});
