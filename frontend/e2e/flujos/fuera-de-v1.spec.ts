import { expect, test, type Page } from "@playwright/test";

// ODD frontend-prototipo-completo, E4: pantallas del prototipo que el SRS no cubre (S6). Todas llevan el rótulo
// «Fuera de V1 · Datos de ejemplo»: no salen de la API y no se confunden con datos reales (BR-12).

const ROTULO = "Fuera de V1 · Datos de ejemplo";
const titulo = (p: Page) => p.getByRole("heading", { level: 1 });

test.describe("¿Qué necesitas?", () => {
  test("lista los seis servicios con ejemplos, qué tener a la mano y quién los atiende", async ({ page }) => {
    await page.goto("/necesitas?rol=usuario");
    await expect(titulo(page)).toHaveText("¿Qué necesitas?");
    await expect(titulo(page)).toBeFocused();
    await expect(page.getByText(ROTULO)).toHaveCount(1);
    const servicios = page.getByRole("heading", { level: 2 });
    await expect(servicios).toHaveText(["Cuenta y acceso", "Equipo de cómputo", "Software", "Red e internet", "Impresión", "Otra cosa"]);
    const impresion = page.getByRole("article", { name: "Impresión" });
    await expect(impresion).toContainText("La impresora no imprime");
    await expect(impresion).toContainText("El piso o el nombre de la impresora.");
    await expect(impresion).toContainText("Lo atiende: Soporte de impresión");
  });

  test("Software avisa que instalar programas necesita autorización", async ({ page }) => {
    await page.goto("/necesitas?rol=usuario");
    await expect(page.getByRole("article", { name: "Software" })).toContainText("Instalar programas necesita la autorización de tu jefe o encargado.");
    await expect(page.getByText("Instalar programas necesita la autorización")).toHaveCount(1);
  });

  test("cada servicio abre una conversación nueva con Ariadna", async ({ page }) => {
    await page.goto("/necesitas?rol=usuario");
    const enlaces = page.getByRole("link", { name: "Empezar con Ariadna" });
    await expect(enlaces).toHaveCount(6);
    await expect(enlaces.first()).toHaveAttribute("href", /^\/chat\/[0-9a-f-]{36}$/);
    await enlaces.nth(4).click();
    await expect(page).toHaveURL(/\/chat\/[0-9a-f-]{36}(\?|$)/);
  });

  test("lo ve cualquier rol y sin sesión se pide iniciar sesión", async ({ page }) => {
    for (const rol of ["ti", "supervisor"]) {
      await page.goto(`/necesitas?rol=${rol}`);
      await expect(titulo(page)).toHaveText("¿Qué necesitas?");
    }
    await page.goto("/necesitas?rol=ninguno");
    await expect(page).toHaveURL(/\/acceso(\?|$)/);
  });
});

test.describe("Mi equipo", () => {
  test("muestra los equipos asignados con sus datos y el rótulo", async ({ page }) => {
    await page.goto("/equipo?rol=usuario");
    await expect(titulo(page)).toHaveText("Mi equipo");
    await expect(titulo(page)).toBeFocused();
    await expect(page.getByText(ROTULO)).toHaveCount(1);
    const laptop = page.getByRole("article", { name: "Laptop Dell Latitude 5440" });
    await expect(laptop).toContainText("AT-20871");
    await expect(laptop).toContainText("En uso");
    await expect(laptop.getByText("Tickets relacionados")).toBeVisible();
    await expect(page.getByRole("article", { name: "Monitor Dell 24 pulgadas" })).toContainText("AT-20912");
  });

  test("«Nuevo ticket» abre una conversación nueva y los tres roles lo ven", async ({ page }) => {
    await page.goto("/equipo?rol=supervisor");
    await expect(titulo(page)).toHaveText("Mi equipo");
    await page.getByRole("link", { name: "Nuevo ticket" }).click();
    await expect(page).toHaveURL(/\/chat\/[0-9a-f-]{36}(\?|$)/);
  });
});

test.describe("TI · Seguimiento de tickets", () => {
  // Spec 008: la lista y el cierre ya son reales (ver `tickets-ti.spec.ts`). Cerrar no envía correo.
  test("no ofrece enviar correos ni registrar tickets desde aquí", async ({ page }) => {
    await page.goto("/ti?rol=ti");
    await expect(page.getByRole("table")).toBeVisible();
    await expect(page.getByRole("button", { name: /Enviar correo|Registrar/ })).toHaveCount(0);
    await page.getByRole("table").getByRole("link").first().click();
    await expect(page.getByRole("dialog")).toBeVisible();
    await expect(page.getByRole("button", { name: /Enviar correo|Registrar/ })).toHaveCount(0);
  });

  test("Usuario y Supervisor ven «Sin acceso» con el nombre de la sección", async ({ page }) => {
    for (const rol of ["usuario", "supervisor"]) {
      await page.goto(`/ti?rol=${rol}`);
      await expect(page.getByText("Seguimiento de tickets es solo para TI.")).toBeVisible();
    }
  });
});

test.describe("Supervisor · Seguimiento del agente", () => {
  test("muestra los indicadores y las estimaciones de ejemplo, con el rótulo", async ({ page }) => {
    await page.goto("/supervisor?rol=supervisor");
    await expect(titulo(page)).toHaveText("Hola, Sara");
    await expect(page.getByText(ROTULO)).toHaveCount(1);
    await expect(page.getByRole("heading", { level: 2, name: "Indicadores de ejemplo", exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: "Estimaciones", exact: true })).toBeVisible();
    // SDD 016: no title claims the example numbers were measured.
    await expect(page.getByRole("heading", { name: "Medido", exact: true })).toHaveCount(0);
    await expect(page.getByRole("region", { name: "Estimaciones" }).getByText("No son resultados medidos")).toBeVisible();
    const tabla = page.getByRole("table", { name: "Adopción por semana (datos de ejemplo)" });
    await expect(tabla.getByRole("columnheader")).toHaveText(["Semana", "S1", "S2", "S3", "S4", "S5", "S6 · actual"]);
    await expect(tabla.getByRole("row", { name: /Adopción/ })).toContainText("68");
    await expect(page.getByText("Calidad del proceso")).toBeVisible();
  });

  test("las estimaciones de ejemplo muestran sus dos cifras", async ({ page }) => {
    await page.goto("/supervisor?rol=supervisor");
    const estimaciones = page.getByRole("region", { name: "Estimaciones" });
    await expect(estimaciones).toContainText("14 h");
    await expect(estimaciones).toContainText("4.4 / 5");
  });

  test("no usa prioridad ni resultados de tickets individuales", async ({ page }) => {
    await page.goto("/supervisor?rol=supervisor");
    await expect(page.getByText(/Prioridad|Crítica|ALFA-TI-/)).toHaveCount(0);
  });

  test("Usuario y TI ven «Sin acceso»", async ({ page }) => {
    for (const rol of ["usuario", "ti"]) {
      await page.goto(`/supervisor?rol=${rol}`);
      await expect(page.getByText("Seguimiento del agente es solo para Supervisor.")).toBeVisible();
    }
  });
});
