import { expect, test, type Page } from "@playwright/test";

// SDD 016, etapa 4: «Seguimiento del agente» con cifras reales (spec, «Texto de la pantalla, etapa 4»).

const abrir = async (page: Page, extra = "") => page.goto(`/supervisor?rol=supervisor${extra}`);
const cifra = (page: Page, nombre: string) => page.getByRole("article", { name: nombre, exact: true });

test.describe("Supervisor · Seguimiento del agente", () => {
  test("muestra cada cifra con su número de casos y desde cuándo", async ({ page }) => {
    await abrir(page);
    await expect(page.getByRole("heading", { level: 2, name: "Medido", exact: true })).toBeVisible();
    await expect(page.getByText("Desde mar 1 dic 2026, 10:00.")).toBeVisible();
    await expect(page.getByText("Con menos de 10 casos se muestran solo los conteos.")).toBeVisible();
    await expect(cifra(page, "Solicitudes de TI terminadas")).toContainText("14 casos");
    await expect(cifra(page, "Transferidas a una persona")).toContainText("29 %");
    await expect(cifra(page, "Transferidas a una persona")).toContainText("4 casos");
    await expect(cifra(page, "Preguntas por solicitud")).toContainText("1.5");
    await expect(cifra(page, "Preguntas por solicitud")).toContainText("14 casos");
  });

  test("con menos de 10 casos solo hay conteos, y el tiempo avisa que incluye la espera", async ({ page }) => {
    await abrir(page);
    const tiempo = cifra(page, "Tiempo hasta el registro (mediana)");
    await expect(tiempo).toContainText("8 casos");
    await expect(tiempo).toContainText("Incluye la espera de aprobación.");
    await expect(tiempo).not.toContainText("min");
    const motivos = cifra(page, "Motivos de transferencia");
    await expect(motivos.getByRole("definition")).toHaveText(["2 casos", "2 casos"]);
    await expect(motivos.getByRole("term")).toHaveText(["Emergencia", "Falla del modelo"]);
  });

  test("los resultados y las fuentes usan los nombres aprobados", async ({ page }) => {
    await abrir(page);
    const resultados = cifra(page, "Resultado de la aprobación");
    await expect(resultados.getByRole("term")).toHaveText(["Registradas", "Rechazadas", "Vencidas"]);
    await expect(resultados.getByRole("definition")).toHaveText(["80 % · 8 casos", "10 % · 1 caso", "10 % · 1 caso"]);
    const fuentes = cifra(page, "Escalamientos por fuente");
    await expect(fuentes.getByRole("term")).toHaveText(["Listas de riesgo", "Modelo"]);
    await expect(fuentes.getByRole("definition")).toHaveText(["2 casos", "1 caso"]);
  });

  test("el subtítulo dice qué se ve, sin prometer lo que no se mide", async ({ page }) => {
    await abrir(page);
    await expect(page.getByText("Seguimiento del agente: cifras de las solicitudes de TI. Solo tú ves esta sección.", { exact: true })).toBeVisible();
  });

  test("sin solicitudes lo dice y no muestra ceros", async ({ page }) => {
    await abrir(page, "&escenario=vacia");
    await expect(page.getByText("Todavía no hay solicitudes terminadas.")).toBeVisible();
    await expect(page.getByRole("article")).toHaveCount(0);
  });

  test("mientras carga lo anuncia", async ({ page }) => {
    await abrir(page, "&escenario=lento");
    await expect(page.getByRole("status")).toContainText("Cargando las cifras…");
    await expect(page.getByRole("article").first()).toBeVisible();
  });

  test("si falla ofrece reintentar", async ({ page }) => {
    await abrir(page, "&escenario=error");
    await expect(page.getByRole("alert")).toContainText("No pudimos cargar las cifras.");
    await expect(page.getByRole("button", { name: "Reintentar" })).toBeVisible();
  });

  test("ya no queda nada de ejemplo, ni prioridades ni folios", async ({ page }) => {
    await abrir(page);
    await expect(cifra(page, "Solicitudes de TI terminadas")).toBeVisible();
    await expect(page.getByText(/Fuera de V1|de ejemplo|Adopción|Satisfacción|ahorrado|Prioridad:|ALFA-TI-/)).toHaveCount(0);
  });

  test("Usuario y TI ven «Sin acceso»", async ({ page }) => {
    for (const rol of ["usuario", "ti"]) {
      await page.goto(`/supervisor?rol=${rol}`);
      await expect(page.getByText("Seguimiento del agente es solo para Supervisor.")).toBeVisible();
    }
  });
});
