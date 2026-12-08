import { expect, test, type Page } from "@playwright/test";

// ODD frontend-prototipo-completo, E3: Inicio, Mis tickets y Detalle del Usuario sobre `GET /api/hilos`.
// El simulado da cuatro solicitudes (de la más reciente a la más antigua): «seguimiento» (sin borrador),
// «en-revision», «aprobada» (con folio) y «rechazada». Solo se muestra lo que trae la API (supuesto A-1): sin
// prioridad, grupo ni SLA inventados, y el folio solo existe después de aprobar (BR-11).

const SIN_BORRADOR = "Solicitud en preparación";
const EN_REVISION = "Sin acceso a la carpeta compartida de Finanzas";
const APROBADA = "No puedo conectarme a la VPN desde casa";
const RECHAZADA = "Pedir una laptop nueva";
const FOLIO = "ALFA-TI-2026-000123";

const titulo = (p: Page) => p.getByRole("heading", { level: 1 });

test.describe("Inicio", () => {
  test("saluda por el primer nombre y ofrece «Nuevo ticket»", async ({ page }) => {
    await page.goto("/inicio?rol=usuario");
    await expect(titulo(page)).toHaveText("Hola, Ana");
    await expect(titulo(page)).toBeFocused();
    await expect(page.getByRole("link", { name: "Nuevo ticket" })).toHaveAttribute("href", /^\/chat\/[0-9a-f-]{36}$/);
    await expect(page.locator(".btn-primary")).toHaveCount(1);
  });

  test("cualquier rol entra a su Inicio con su nombre", async ({ page }) => {
    await page.goto("/inicio?rol=ti");
    await expect(titulo(page)).toHaveText("Hola, Luis");
    await page.goto("/inicio?rol=supervisor");
    await expect(titulo(page)).toHaveText("Hola, Sara");
  });

  test("el resumen cuenta las solicitudes por situación", async ({ page }) => {
    await page.goto("/inicio?rol=usuario");
    const resumen = page.getByRole("region", { name: "Resumen de tus tickets" });
    await expect(resumen.locator(".tile", { hasText: "En conversación" })).toContainText("1");
    await expect(resumen.locator(".tile", { hasText: "En revisión" })).toContainText("1");
    await expect(resumen.locator(".tile", { hasText: /^\s*Registrados/ })).toContainText("1");
    await expect(resumen.locator(".tile", { hasText: /^\s*No registrados/ })).toContainText("1");
  });

  test("muestra las tres solicitudes más recientes y enlaza a todas", async ({ page }) => {
    await page.goto("/inicio?rol=usuario");
    const seccion = page.getByRole("region", { name: "Mis tickets" });
    await expect(seccion.getByRole("article")).toHaveCount(3);
    await expect(seccion.getByRole("link", { name: SIN_BORRADOR })).toBeVisible();
    await expect(seccion.getByRole("link", { name: EN_REVISION })).toBeVisible();
    await expect(seccion.getByRole("link", { name: APROBADA })).toBeVisible();
    await expect(seccion.getByText(RECHAZADA)).toHaveCount(0);
    await expect(seccion.getByRole("link", { name: "Ver todos (4)" })).toHaveAttribute("href", "/tickets");
  });

  test("el título de una tarjeta abre su detalle", async ({ page }) => {
    await page.goto("/inicio?rol=usuario");
    await page.getByRole("link", { name: EN_REVISION }).click();
    await expect(page).toHaveURL(/\/tickets\/en-revision(\?|$)/);
    await expect(titulo(page)).toHaveText(EN_REVISION);
  });

  test("sin solicitudes: dice que no hay y deja crear la primera", async ({ page }) => {
    await page.goto("/inicio?rol=usuario&escenario=vacia");
    await expect(page.getByText("Aún no tienes tickets. Empieza con «Nuevo ticket».")).toBeVisible();
    await expect(page.getByRole("link", { name: "Nuevo ticket" })).toBeVisible();
    await expect(page.getByRole("link", { name: /Ver todos/ })).toHaveCount(0);
  });

  test("mientras carga avisa con role=status", async ({ page }) => {
    await page.goto("/inicio?rol=usuario&escenario=lento");
    await expect(page.getByRole("status").filter({ hasText: "Cargando tus tickets…" })).toBeVisible();
  });

  test("si la API falla: alerta con «Reintentar» y el saludo sigue ahí", async ({ page }) => {
    await page.goto("/inicio?rol=usuario&escenario=error");
    await expect(titulo(page)).toHaveText("Hola, Ana");
    const alerta = page.getByRole("alert");
    await expect(alerta).toContainText("No pudimos cargar tus tickets.");
    await alerta.getByRole("button", { name: "Reintentar" }).click();
    await expect(page.getByRole("alert")).toContainText("No pudimos cargar tus tickets.");
  });

  test("sin sesión lleva a «Inicia sesión»", async ({ page }) => {
    await page.goto("/inicio?rol=ninguno");
    await expect(page).toHaveURL(/\/acceso(\?|$)/);
  });
});

test.describe("Mis tickets", () => {
  test("lista todas las solicitudes, la más reciente primero", async ({ page }) => {
    await page.goto("/tickets?rol=usuario");
    await expect(titulo(page)).toHaveText("Mis tickets");
    await expect(titulo(page)).toBeFocused();
    const tarjetas = page.getByRole("article");
    await expect(tarjetas).toHaveCount(4);
    await expect(tarjetas.nth(0)).toContainText(SIN_BORRADOR);
    await expect(tarjetas.nth(1)).toContainText(EN_REVISION);
    await expect(tarjetas.nth(2)).toContainText(APROBADA);
    await expect(tarjetas.nth(3)).toContainText(RECHAZADA);
  });

  test("cada tarjeta dice su situación con texto, no solo con color", async ({ page }) => {
    await page.goto("/tickets?rol=usuario");
    const tarjetas = page.getByRole("article");
    await expect(tarjetas.nth(0).locator(".pill")).toHaveText(/En conversación/);
    await expect(tarjetas.nth(1).locator(".pill")).toHaveText(/En revisión/);
    await expect(tarjetas.nth(2).locator(".pill")).toHaveText(/Registrada/);
    await expect(tarjetas.nth(3).locator(".pill")).toHaveText(/No registrada/);
  });

  test("el folio solo aparece en la solicitud ya aprobada; las demás llevan su referencia", async ({ page }) => {
    await page.goto("/tickets?rol=usuario");
    const tarjetas = page.getByRole("article");
    await expect(tarjetas.nth(2)).toContainText(FOLIO);
    await expect(tarjetas.nth(1)).toContainText("PROV-0039");
    await expect(tarjetas.nth(1)).not.toContainText("ALFA-TI-");
    await expect(tarjetas.nth(3)).toContainText("PROV-0041");
    await expect(tarjetas.nth(0)).toContainText("Sin referencia todavía");
  });

  test("no inventa prioridad, grupo ni plazo", async ({ page }) => {
    await page.goto("/tickets?rol=usuario");
    await expect(page.getByText(/Prioridad|Crítica|Grupo asignado|Vence|SLA/)).toHaveCount(0);
  });

  test("estados vacío, cargando y error", async ({ page }) => {
    await page.goto("/tickets?rol=usuario&escenario=vacia");
    await expect(page.getByText("Aún no tienes tickets. Empieza con «Nuevo ticket».")).toBeVisible();
    await page.goto("/tickets?rol=usuario&escenario=lento");
    await expect(page.getByRole("status").filter({ hasText: "Cargando tus tickets…" })).toBeVisible();
    await page.goto("/tickets?rol=usuario&escenario=error");
    await expect(page.getByRole("alert")).toContainText("No pudimos cargar tus tickets.");
  });

  test("«Nuevo ticket» abre el chat", async ({ page }) => {
    await page.goto("/tickets?rol=usuario");
    await page.getByRole("link", { name: "Nuevo ticket" }).click();
    await expect(page).toHaveURL(/\/chat\/[0-9a-f-]{36}(\?|$)/);
  });

  test("el riel marca «Mis tickets» y sin sesión se pide iniciar sesión", async ({ page }) => {
    await page.goto("/tickets?rol=usuario");
    await expect(page.getByRole("navigation", { name: "Secciones" }).getByRole("link", { name: "Mis tickets" })).toHaveAttribute("aria-current", "page");
    await page.goto("/tickets?rol=ninguno");
    await expect(page).toHaveURL(/\/acceso(\?|$)/);
  });
});

test.describe("Detalle del ticket", () => {
  test("una solicitud aprobada muestra su folio y su situación", async ({ page }) => {
    await page.goto("/tickets/aprobada?rol=usuario");
    await expect(titulo(page)).toHaveText(APROBADA);
    await expect(titulo(page)).toBeFocused();
    await expect(page.locator(".pill")).toHaveText(/Registrada/);
    await expect(page.getByText(FOLIO)).toBeVisible();
    await expect(page.getByText("PROV-0039")).toBeVisible();
    await expect(page.getByRole("link", { name: "Abrir conversación" })).toHaveAttribute("href", "/chat/aprobada");
    await expect(page.getByRole("link", { name: "Mis tickets" }).first()).toBeVisible();
  });

  test("antes de aprobar no hay folio (BR-11)", async ({ page }) => {
    await page.goto("/tickets/en-revision?rol=usuario");
    await expect(titulo(page)).toHaveText(EN_REVISION);
    await expect(page.locator(".pill")).toHaveText(/En revisión/);
    await expect(page.getByText("PROV-0039")).toBeVisible();
    await expect(page.getByText("Folio", { exact: true })).toHaveCount(0);
    await expect(page.getByText("Una persona de TI revisará el borrador antes de registrarlo.")).toBeVisible();
  });

  test("sin borrador todavía: título genérico y sin referencia", async ({ page }) => {
    await page.goto("/tickets/seguimiento?rol=usuario");
    await expect(titulo(page)).toHaveText(SIN_BORRADOR);
    await expect(page.getByText("Sin referencia todavía")).toBeVisible();
  });

  test("«Mis tickets» del encabezado vuelve a la lista", async ({ page }) => {
    await page.goto("/tickets/rechazada?rol=usuario");
    await page.getByRole("main").getByRole("link", { name: "Mis tickets" }).click();
    await expect(page).toHaveURL(/\/tickets(\?|$)/);
    await expect(titulo(page)).toHaveText("Mis tickets");
  });

  test("cargando y error", async ({ page }) => {
    await page.goto("/tickets/aprobada?rol=usuario&escenario=lento");
    await expect(page.getByRole("status").filter({ hasText: "Cargando el ticket…" })).toBeVisible();
    await page.goto("/tickets/aprobada?rol=usuario&escenario=error");
    await expect(page.getByRole("alert")).toContainText("No pudimos cargar el ticket.");
  });

  test("sin sesión lleva a «Inicia sesión»", async ({ page }) => {
    await page.goto("/tickets/aprobada?rol=ninguno");
    await expect(page).toHaveURL(/\/acceso(\?|$)/);
  });
});
