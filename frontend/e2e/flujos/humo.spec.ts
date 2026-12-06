import { expect, test } from "@playwright/test";

// Humo: cada ruta monta sin errores de consola y muestra su título.
const RUTAS: Array<[string, string]> = [
  ["/mesa/solicitudes", "Solicitudes por aprobar"],
  ["/mesa/solicitudes/PROV-0039", "Revisar borrador"],
  ["/chat/seguimiento", "Tu solicitud con Ariadna"],
  ["/chat/borrador", "Tu solicitud con Ariadna"],
];

for (const [ruta, texto] of RUTAS) {
  test(`monta ${ruta} sin errores de consola`, async ({ page }) => {
    const errores: string[] = [];
    page.on("pageerror", (e) => errores.push(e.message));
    page.on("console", (m) => m.type() === "error" && errores.push(m.text()));
    await page.goto(ruta);
    await expect(page.getByText(texto).first()).toBeVisible();
    expect(errores).toEqual([]);
  });
}
