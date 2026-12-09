import { expect, test, type Page } from "@playwright/test";

// Spec 008: TI ve los tickets registrados y cierra uno. El cierre es definitivo y se confirma nombrando el folio.
// Contra el cliente simulado; el cliente real se prueba en `api-real.spec.ts`.
const NUEVO = "ALFA-TI-2026-000118";
const CERRADO = "ALFA-TI-2026-000115";
const SOLUCION = "Se renovó el perfil de VPN y se probó la conexión.";

const titulo = (p: Page) => p.getByRole("heading", { level: 1 });
const tabla = (p: Page) => p.getByRole("table", { name: "Tickets registrados" });
const dialogo = (p: Page) => p.getByRole("dialog");
const campo = (p: Page) => dialogo(p).getByRole("textbox", { name: "Solución" });
const botonCerrar = (p: Page) => dialogo(p).getByRole("button", { name: "Cerrar ticket", exact: true });
const confirmar = (p: Page) => dialogo(p).getByRole("button", { name: "Confirmar cierre" });
const fila = (p: Page, folio: string) => tabla(p).getByRole("row", { name: new RegExp(folio) });

async function abrir(p: Page, folio = NUEVO, consulta = ""): Promise<void> {
  await p.goto(`/ti?rol=ti${consulta}`);
  await tabla(p).getByRole("link", { name: folio }).click();
  await expect(dialogo(p)).toBeVisible();
}

test.describe("TI · lista de tickets", () => {
  test("muestra los tickets reales, sin rótulo de ejemplo, y el acceso a «Por aprobar»", async ({ page }) => {
    await page.goto("/ti?rol=ti");
    await expect(titulo(page)).toHaveText("Hola, Luis");
    await expect(titulo(page)).toBeFocused();
    await expect(page.getByRole("heading", { level: 2, name: "Seguimiento de tickets" })).toBeVisible();
    await expect(page.getByText("Fuera de V1 · Datos de ejemplo")).toHaveCount(0);
    await expect(tabla(page).getByRole("columnheader")).toHaveText(["Folio", "Resumen", "Prioridad", "Estado", "Registrado"]);
    await expect(tabla(page).locator("tbody tr")).toHaveCount(3);
    await expect(fila(page, NUEVO)).toContainText("Nuevo");
    await expect(fila(page, NUEVO)).toContainText("Alta");
    await expect(fila(page, CERRADO)).toContainText("Cerrado");
    await expect(page.getByRole("main").getByRole("link", { name: "Ir a Por aprobar" })).toHaveAttribute("href", "/mesa/solicitudes");
  });

  test("estados de carga, vacío y error con reintento", async ({ page }) => {
    await page.goto("/ti?rol=ti&escenario=lento");
    await expect(page.getByRole("status")).toContainText("Cargando tickets…");
    await page.goto("/ti?rol=ti&escenario=vacia");
    await expect(page.getByText("Todavía no hay tickets registrados.")).toBeVisible();
    await expect(page.getByRole("table")).toHaveCount(0);
    await page.goto("/ti?rol=ti&escenario=error");
    await expect(page.getByRole("alert")).toContainText("No pudimos cargar los tickets.");
    await expect(page.getByRole("button", { name: "Reintentar" })).toBeVisible();
  });
});

test.describe("TI · cerrar un ticket", () => {
  test("la ventana muestra el detalle y es enlazable; cerrarla no cambia nada y devuelve el foco", async ({ page }) => {
    await abrir(page);
    await expect(page).toHaveURL(new RegExp(`/ti/${NUEVO}`));
    await expect(dialogo(page)).toContainText(NUEVO);
    await expect(dialogo(page)).toContainText("No puedo conectarme a la VPN desde casa");
    await expect(dialogo(page)).toContainText("Qué ocurre");
    await expect(campo(page)).toHaveAttribute("maxlength", "1000");
    await page.keyboard.press("Escape");
    await expect(dialogo(page)).toHaveCount(0);
    await expect(page).toHaveURL(/\/ti(\?|$)/);
    await expect(tabla(page).getByRole("link", { name: NUEVO })).toBeFocused();
    await expect(fila(page, NUEVO)).toContainText("Nuevo");
  });

  test("«Cerrar ticket» pide confirmación nombrando el folio y «Volver» no envía nada", async ({ page }) => {
    await abrir(page);
    await campo(page).fill(SOLUCION);
    await botonCerrar(page).click();
    await expect(dialogo(page).getByRole("group", { name: `¿Cerrar ${NUEVO}? No se puede reabrir.` })).toBeVisible();
    await expect(confirmar(page)).toBeFocused();
    await expect(campo(page)).toHaveAttribute("readonly", "");
    await dialogo(page).getByRole("button", { name: "Volver" }).click();
    await expect(botonCerrar(page)).toBeFocused();
    await expect(campo(page)).toHaveValue(SOLUCION);
    await expect(campo(page)).not.toHaveAttribute("readonly", "");
    await page.keyboard.press("Escape");
    await expect(fila(page, NUEVO)).toContainText("Nuevo");
  });

  test("Esc durante la confirmación tampoco cierra el ticket", async ({ page }) => {
    await abrir(page);
    await campo(page).fill(SOLUCION);
    await botonCerrar(page).click();
    await page.keyboard.press("Escape");
    await expect(dialogo(page)).toHaveCount(0);
    await expect(fila(page, NUEVO)).toContainText("Nuevo");
  });

  test("confirmar cierra: lo anuncia, muestra la solución, actualiza la lista y ya no se puede cerrar", async ({ page }) => {
    await abrir(page);
    await campo(page).fill(SOLUCION);
    await botonCerrar(page).click();
    await confirmar(page).dblclick();
    await expect(dialogo(page).getByRole("status")).toContainText(`Ticket ${NUEVO} cerrado.`);
    await expect(dialogo(page)).toContainText(SOLUCION);
    await expect(botonCerrar(page)).toHaveCount(0);
    await expect(campo(page)).toHaveCount(0);
    await expect(dialogo(page).getByRole("alert")).toHaveCount(0);
    await page.keyboard.press("Escape");
    await expect(fila(page, NUEVO)).toContainText("Cerrado");
  });

  test("sin una solución que diga algo no hay confirmación y el foco vuelve al campo", async ({ page }) => {
    await abrir(page);
    await campo(page).fill("  ok ");
    await botonCerrar(page).click();
    await expect(dialogo(page).getByRole("alert")).toContainText("Escribe qué se hizo para resolver el ticket.");
    await expect(confirmar(page)).toHaveCount(0);
    await expect(campo(page)).toBeFocused();
    await expect(campo(page)).toHaveAttribute("aria-invalid", "true");
    await expect(campo(page)).toHaveValue("  ok ");
  });

  test("si otra persona lo cerró antes, lo dice y muestra su solución", async ({ page }) => {
    await abrir(page, NUEVO, "&escenario=ya-decidida");
    await campo(page).fill(SOLUCION);
    await botonCerrar(page).click();
    await confirmar(page).click();
    await expect(dialogo(page).getByRole("alert")).toContainText("Este ticket ya estaba cerrado. No se cambió nada.");
    await expect(dialogo(page)).toContainText("Cerrado por otra persona de la mesa.");
    await expect(dialogo(page)).not.toContainText(SOLUCION);
    await expect(botonCerrar(page)).toHaveCount(0);
  });

  test("un ticket cerrado se ve en solo lectura", async ({ page }) => {
    await abrir(page, CERRADO);
    await expect(dialogo(page)).toContainText("Se cambió el cable de video.");
    await expect(dialogo(page)).toContainText("El cierre es definitivo");
    await expect(botonCerrar(page)).toHaveCount(0);
    await expect(campo(page)).toHaveCount(0);
  });

  test("un enlace a un folio que no existe vuelve a la lista", async ({ page }) => {
    await page.goto("/ti/ALFA-TI-2026-999999?rol=ti");
    await expect(page).toHaveURL(/\/ti(\?|$)/);
    await expect(dialogo(page)).toHaveCount(0);
    await expect(tabla(page)).toBeVisible();
  });

  test("Usuario y Supervisor ven «Sin acceso» también en el enlace de un ticket", async ({ page }) => {
    for (const rol of ["usuario", "supervisor"]) {
      await page.goto(`/ti/${NUEVO}?rol=${rol}`);
      await expect(page.getByText("Seguimiento de tickets es solo para TI.")).toBeVisible();
      await expect(dialogo(page)).toHaveCount(0);
    }
  });
});
