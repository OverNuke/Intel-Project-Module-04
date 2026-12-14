import { expect, test, type Page } from "@playwright/test";

// Layout of the manual form (SDD 015): it must not run far past the menu, and nothing sits crooked on a phone.
async function abrirConVpn(page: Page, ancho: number, alto: number): Promise<void> {
  await page.setViewportSize({ width: ancho, height: alto });
  await page.goto("/formulario/sin-servicio");
  await page.getByLabel("Categoría").selectOption({ label: "Red y VPN · VPN" }); // the category with most fields
}

const izquierda = (page: Page, selector: string): Promise<number> => page.locator(selector).first().evaluate((e) => e.getBoundingClientRect().left);

test.describe("Formulario manual · geometría", () => {
  test("en una pantalla de escritorio cabe entero, sin pasar del menú", async ({ page }) => {
    await abrirConVpn(page, 1440, 900);
    expect(await page.evaluate(() => document.documentElement.scrollHeight)).toBeLessThanOrEqual(900);
  });

  test("si la pantalla es baja se desplaza, y el menú sigue de arriba abajo", async ({ page }) => {
    await abrirConVpn(page, 1280, 600);
    await page.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
    const riel = await page.locator(".rail").evaluate((e) => [e.getBoundingClientRect().top, e.getBoundingClientRect().bottom]);
    expect(riel).toEqual([0, 600]);
  });

  for (const ancho of [320, 375, 768, 1280]) {
    test(`a ${ancho} px no desborda y el texto no toca los bordes`, async ({ page }) => {
      await abrirConVpn(page, ancho, 800);
      const medidas = await page.evaluate(() => {
        const cajas = [...document.querySelectorAll(".contenido h1, .contenido p, .contenido label, .contenido .input, .contenido .btn")].map((e) => e.getBoundingClientRect());
        const d = document.documentElement;
        return { sobra: d.scrollWidth - d.clientWidth, izquierda: Math.min(...cajas.map((c) => c.left)), derecha: d.clientWidth - Math.max(...cajas.map((c) => c.right)) };
      });
      expect(medidas.sobra).toBeLessThanOrEqual(0);
      expect(medidas.izquierda).toBeGreaterThanOrEqual(0);
      expect(medidas.derecha).toBeGreaterThanOrEqual(16);
    });
  }

  test("en teléfono, la flecha de volver se alinea con el título", async ({ page }) => {
    await abrirConVpn(page, 375, 800);
    expect(Math.abs((await izquierda(page, "main header a .icon")) - (await izquierda(page, "#formulario-t")))).toBeLessThanOrEqual(1);
  });

  test("en teléfono, el icono del enlace del chat va con la primera línea de su texto", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 800 });
    await page.goto("/chat/sin-servicio");
    await expect(page.getByRole("link", { name: "Llenar la solicitud a mano" })).toBeVisible();
    const diferencia = await page.locator(".aviso-formulario").evaluate((nota) => {
      const icono = nota.querySelector(".icon")!.getBoundingClientRect();
      const primeraLetra = document.createRange(); // the first rendered line, not the whole block
      primeraLetra.setStart(nota.querySelector("span")!.firstChild!, 0);
      primeraLetra.setEnd(nota.querySelector("span")!.firstChild!, 1);
      const linea = primeraLetra.getBoundingClientRect();
      return Math.abs(icono.top + icono.height / 2 - (linea.top + linea.height / 2));
    });
    expect(diferencia).toBeLessThanOrEqual(4);
  });

  test("con errores, los campos de una misma fila siguen alineados", async ({ page }) => {
    await abrirConVpn(page, 1280, 800);
    await page.getByRole("button", { name: "Enviar solicitud" }).click();
    await expect(page.getByRole("alert")).toBeVisible();
    const arriba = (nombre: string) => page.getByText(nombre, { exact: true }).evaluate((e) => e.getBoundingClientRect().top);
    // "Qué ocurre" shows an error and its optional neighbour does not: the neighbour must not be pushed down.
    expect(Math.abs((await arriba("Qué ocurre")) - (await arriba("Qué intentaste (opcional)")))).toBeLessThanOrEqual(1);
  });
});
