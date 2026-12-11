import { expect, test, type Page } from "@playwright/test";

// Aviso de datos personales en el chat (auditoría de seguridad, T2; Q-44).
// A: una línea fija junto al campo de mensaje. C: un aviso informativo al abrir el chat, una vez al día.
// «Una vez al día» se recuerda con la FECHA del día en localStorage y nada más; si no se puede leer o escribir,
// el aviso se muestra (el valor por omisión).

const CLAVE = "ariadna.aviso-datos";
const NO_COMPARTIR = "Por favor no compartas datos personales ni confidenciales por este canal.";
const ENTORNO = "Este es un entorno de práctica. No escribas datos reales.";
const HOY = new Date("2026-12-11T18:00:00Z"); // 12:00 en la Ciudad de México
const MAÑANA = new Date("2026-12-12T18:00:00Z");

const aviso = (page: Page) => page.getByRole("region", { name: "Antes de escribir" });
const entendido = (page: Page) => page.getByRole("button", { name: "Entendido" });
const guardado = (page: Page) => page.evaluate(() => ({ local: { ...localStorage }, sesion: { ...sessionStorage } }));

test.describe("Chat · aviso de datos personales", () => {
  test("A: la línea junto al campo de mensaje está siempre, también cuando C ya se cerró", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    const linea = page.locator(".compositor-bloque").getByText(NO_COMPARTIR);
    await expect(linea).toBeVisible();
    await entendido(page).click();
    await expect(linea).toBeVisible();
  });

  test("C: la primera vez del día se muestra con las dos frases aprobadas y el botón «Entendido»", async ({ page }) => {
    await page.clock.setFixedTime(HOY);
    await page.goto("/chat/seguimiento");
    await expect(aviso(page)).toBeVisible();
    await expect(aviso(page).getByText(ENTORNO)).toBeVisible();
    await expect(aviso(page).getByText(NO_COMPARTIR)).toBeVisible();
    await expect(entendido(page)).toBeVisible();
    expect(await guardado(page)).toEqual({ local: {}, sesion: {} }); // mostrarlo no guarda nada
  });

  test("«Entendido» lo cierra, devuelve el foco al campo y guarda solo la fecha del día", async ({ page }) => {
    await page.clock.setFixedTime(HOY);
    await page.goto("/chat/seguimiento");
    await entendido(page).click();
    await expect(aviso(page)).toHaveCount(0);
    await expect(page.getByLabel("Mensaje", { exact: true })).toBeFocused();
    expect(await guardado(page)).toEqual({ local: { [CLAVE]: "2026-12-11" }, sesion: {} });
  });

  test("el mismo día no vuelve, ni al recargar ni al abrir otro hilo", async ({ page }) => {
    await page.clock.setFixedTime(HOY);
    await page.goto("/chat/seguimiento");
    await entendido(page).click();
    await page.reload();
    await expect(page.getByLabel("Mensaje", { exact: true })).toBeVisible();
    await expect(aviso(page)).toHaveCount(0);
    await page.goto("/chat/procesando");
    await expect(page.getByLabel("Mensaje", { exact: true })).toBeVisible();
    await expect(aviso(page)).toHaveCount(0);
  });

  test("al día siguiente vuelve a mostrarse", async ({ page }) => {
    await page.clock.setFixedTime(HOY);
    await page.goto("/chat/seguimiento");
    await entendido(page).click();
    await page.clock.setFixedTime(MAÑANA);
    await page.reload();
    await expect(aviso(page)).toBeVisible();
  });

  test("si no se cierra, vuelve a mostrarse en la siguiente visita", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    await expect(aviso(page)).toBeVisible();
    await page.reload();
    await expect(aviso(page)).toBeVisible();
  });

  test("un valor guardado que no es la fecha de hoy (o es basura) se ignora y el aviso se muestra", async ({ page }) => {
    await page.clock.setFixedTime(HOY);
    for (const valor of ["basura", "2026-12-10", "2099-01-01", ""]) {
      await page.goto("/chat/seguimiento");
      await page.evaluate(([c, v]) => localStorage.setItem(c!, v!), [CLAVE, valor]);
      await page.reload();
      await expect(aviso(page), `valor guardado «${valor}»`).toBeVisible();
    }
  });

  test("si el navegador no deja leer ni escribir el almacenamiento, se muestra y se puede cerrar", async ({ page }) => {
    await page.addInitScript(() => {
      Object.defineProperty(window, "localStorage", { get() { throw new DOMException("bloqueado", "SecurityError"); } });
    });
    await page.goto("/chat/seguimiento");
    await expect(aviso(page)).toBeVisible();
    await entendido(page).click();
    await expect(aviso(page)).toHaveCount(0);
    await expect(page.getByLabel("Mensaje", { exact: true })).toBeFocused();
  });

  test("BR-15: es independiente del aviso fijo de emergencia, que no se puede ocultar", async ({ page }) => {
    await page.goto("/chat/emergencia");
    const fijo = page.locator('[data-region="aviso"]').getByRole("alert");
    await expect(fijo).toBeVisible();
    await expect(aviso(page)).toBeVisible();
    await expect(aviso(page).getByRole("alert")).toHaveCount(0); // C informa; no es una alerta
    await entendido(page).click();
    await expect(fijo).toBeVisible();
    await page.getByRole("button", { name: "Ocultar chat" }).click();
    await expect(fijo).toBeVisible();
  });

  test("enviar un mensaje no guarda texto del usuario: lo único guardado es la fecha", async ({ page }) => {
    await page.clock.setFixedTime(HOY);
    await page.goto("/chat/seguimiento");
    await entendido(page).click();
    await page.getByLabel("Mensaje", { exact: true }).fill("Mi laptop se apaga sola cuando abro Teams.");
    await page.getByLabel("Mensaje", { exact: true }).press("Enter");
    await expect(page.locator("#hilo .msg").last()).toBeVisible();
    expect(await guardado(page)).toEqual({ local: { [CLAVE]: "2026-12-11" }, sesion: {} });
  });
});
