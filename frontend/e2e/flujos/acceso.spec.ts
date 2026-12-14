import { expect, test, type Page } from "@playwright/test";
import { CLAVE_DE_EJEMPLO } from "../../src/fixtures/cuentas.ts";

// ODD frontend-prototipo-completo, E2: Landing, «Inicia sesión», «Sesión cerrada», «Sesión expirada» y el cuadro
// de aviso antes de que termine la sesión. Cuentas y clave: las del simulado (`fixtures/cuentas.ts`).

const ANA = "ana.ruiz@alfa.example";
const LUIS = "luis.herrera@alfa.example";

async function entrar(page: Page, correo: string, clave = CLAVE_DE_EJEMPLO): Promise<void> {
  await page.getByLabel("Correo institucional").fill(correo);
  await page.getByLabel("Contraseña", { exact: true }).fill(clave);
  await page.getByRole("button", { name: "Iniciar sesión" }).click();
}

test.describe("Landing (pública)", () => {
  test("explica el producto y lleva a «Inicia sesión»", async ({ page }) => {
    await page.goto("/?rol=ninguno");
    await expect(page.getByRole("heading", { level: 1, name: "Te acompañamos a preparar tu solicitud de TI" })).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: "Cómo funciona" })).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: "Qué cuida" })).toBeVisible();
    await expect(page.getByRole("heading", { level: 2, name: "Lo que observamos" })).toBeVisible();
    await expect(page.getByText("Estimaciones de un estudio en una sola organización; no son resultados de Ariadna")).toBeVisible();
    await expect(page.getByText("Ariadna no está afiliada a BMC Software. Remedy es marca de BMC Software.")).toBeVisible();
    await page.getByRole("banner").getByRole("link", { name: "Iniciar sesión" }).click();
    await expect(page).toHaveURL(/\/acceso(\?|$)/);
  });

  test("lo observado no publica tiempos sin fuente (SDD 016)", async ({ page }) => {
    await page.goto("/?rol=ninguno");
    const observado = page.getByRole("region", { name: "Lo que observamos" });
    await expect(observado).toContainText("7 pasos");
    await expect(observado.getByRole("listitem")).toHaveCount(1);
    await expect(page.getByText(/60 a 180|25 a 35/)).toHaveCount(0);
  });

  test("los espacios de imagen dicen qué van a llevar y que están pendientes", async ({ page }) => {
    await page.goto("/?rol=ninguno");
    await expect(page.getByRole("img", { name: "Espacio reservado para una imagen del producto" })).toBeVisible();
    await expect(page.getByRole("img", { name: "Espacio reservado para una imagen de apoyo" })).toBeVisible();
    await expect(page.getByText("pendiente").first()).toBeVisible();
  });

  test("«Ver cómo funciona» salta a su sección", async ({ page }) => {
    await page.goto("/?rol=ninguno");
    await page.getByRole("link", { name: "Ver cómo funciona" }).click();
    await expect(page.getByRole("heading", { level: 2, name: "Cómo funciona" })).toBeInViewport();
  });
});

test.describe("Inicia sesión", () => {
  test("no ofrece datos de demostración, selector de cuenta ni cuenta de la organización", async ({ page }) => {
    await page.goto("/acceso?rol=ninguno");
    await expect(page.getByRole("heading", { level: 1, name: "Inicia sesión" })).toBeVisible();
    await expect(page.getByText("Usar datos de ejemplo")).toHaveCount(0);
    await expect(page.getByText(/demo2026|contraseña demo/i)).toHaveCount(0);
    await expect(page.getByText("Elige tu cuenta")).toHaveCount(0);
    await expect(page.getByRole("button", { name: /cuenta de la organización/ })).toHaveCount(0);
  });

  test("solo hay un botón primario y es «Iniciar sesión»", async ({ page }) => {
    await page.goto("/acceso?rol=ninguno");
    await expect(page.locator(".btn-primary")).toHaveCount(1);
    await expect(page.locator(".btn-primary")).toHaveText(/Iniciar sesión/);
  });

  test("vacío: resumen de errores con enlaces a cada campo, foco en el resumen", async ({ page }) => {
    await page.goto("/acceso?rol=ninguno");
    await page.getByRole("button", { name: "Iniciar sesión" }).click();
    const resumen = page.getByRole("alert");
    await expect(resumen).toBeFocused();
    await expect(resumen.getByText("Revisa lo siguiente:")).toBeVisible();
    await expect(resumen.getByRole("link", { name: "Falta tu correo. Escríbelo así: nombre@alfa.example" })).toBeVisible();
    await expect(resumen.getByRole("link", { name: "Falta tu contraseña. Escríbela para continuar." })).toBeVisible();
    await expect(page.getByLabel("Correo institucional")).toHaveAttribute("aria-invalid", "true");
    await resumen.getByRole("link", { name: /Falta tu correo/ }).click();
    await expect(page.getByLabel("Correo institucional")).toBeFocused();
  });

  test("un correo sin dominio se explica", async ({ page }) => {
    await page.goto("/acceso?rol=ninguno");
    await page.getByLabel("Correo institucional").fill("ana");
    await page.getByLabel("Contraseña", { exact: true }).fill("x");
    await page.getByRole("button", { name: "Iniciar sesión" }).click();
    await expect(page.getByRole("alert").getByRole("link", { name: "El correo no parece completo. Revisa que tenga @ y el dominio." })).toBeVisible();
  });

  test("datos incorrectos: mensaje único, sin decir cuál de los dos falló", async ({ page }) => {
    await page.goto("/acceso?rol=ninguno");
    await entrar(page, ANA, "otra-clave");
    const alerta = page.getByRole("alert");
    await expect(alerta).toContainText("No pudimos iniciar sesión con esos datos. Revisa el correo y la contraseña.");
    await expect(alerta).not.toContainText("ejemplo");
    await expect(alerta).toBeFocused();
    await expect(page).toHaveURL(/\/acceso(\?|$)/);
  });

  test("demasiados intentos: dice cuánto esperar", async ({ page }) => {
    await page.goto("/acceso?rol=ninguno&escenario=bloqueada");
    await entrar(page, ANA);
    await expect(page.getByRole("alert")).toContainText("Demasiados intentos. Espera 14 min para volver a intentar.");
  });

  test("«Mostrar» cambia el tipo del campo y lo anuncia con aria-pressed", async ({ page }) => {
    await page.goto("/acceso?rol=ninguno");
    const clave = page.getByLabel("Contraseña", { exact: true });
    await expect(clave).toHaveAttribute("type", "password");
    const mostrar = page.getByRole("button", { name: "Mostrar" });
    await mostrar.click();
    await expect(clave).toHaveAttribute("type", "text");
    await expect(mostrar).toHaveAttribute("aria-pressed", "true");
  });

  test("«¿Olvidaste tu contraseña?» solo informa: no hay recuperación en esta versión", async ({ page }) => {
    await page.goto("/acceso?rol=ninguno");
    const boton = page.getByRole("button", { name: "¿Olvidaste tu contraseña?" });
    await expect(boton).toHaveAttribute("aria-expanded", "false");
    await boton.click();
    await expect(boton).toHaveAttribute("aria-expanded", "true");
    await expect(page.getByText("Aquí no se restablecen contraseñas. Pide el cambio a la mesa de ayuda (Soporte TI).")).toBeVisible();
  });

  test("entrar como Usuario lleva a Inicio", async ({ page }) => {
    await page.goto("/acceso?rol=ninguno");
    await entrar(page, ANA);
    await expect(page).toHaveURL(/\/inicio(\?|$)/);
    await expect(page.getByRole("button", { name: /Ana Ruiz/ })).toBeVisible();
  });

  test("tras una puerta, vuelve a donde iba si su rol entra", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ninguno");
    await expect(page).toHaveURL(/\/acceso(\?|$)/);
    await entrar(page, LUIS);
    await expect(page).toHaveURL(/\/mesa\/solicitudes(\?|$)/);
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toBeVisible();
  });

  test("tras una puerta, si su rol no entra va a Inicio (no a «Sin acceso»)", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ninguno");
    await entrar(page, ANA);
    await expect(page).toHaveURL(/\/inicio(\?|$)/);
  });

  test("con sesión, `/acceso` lleva a Inicio", async ({ page }) => {
    await page.goto("/acceso?rol=usuario");
    await expect(page).toHaveURL(/\/inicio(\?|$)/);
  });

  test("la clave no queda en el navegador: ni en el almacenamiento ni en la URL", async ({ page }) => {
    await page.goto("/acceso?rol=ninguno");
    await entrar(page, ANA);
    await expect(page).toHaveURL(/\/inicio(\?|$)/);
    expect(page.url()).not.toContain(CLAVE_DE_EJEMPLO);
    const guardado = await page.evaluate(() => JSON.stringify({ ...localStorage }) + JSON.stringify({ ...sessionStorage }));
    expect(guardado).not.toContain(CLAVE_DE_EJEMPLO);
    expect(guardado).not.toContain("ana.ruiz");
  });
});

test.describe("Sesión cerrada y sesión expirada", () => {
  test("«Sesión cerrada» tiene una sola salida: volver a entrar", async ({ page }) => {
    await page.goto("/sesion-cerrada?rol=ninguno");
    await expect(page.getByRole("heading", { level: 1, name: "Cerraste sesión" })).toBeVisible();
    await expect(page.getByText("Para volver, inicia sesión de nuevo. Si usas una computadora compartida, cierra también el navegador.")).toBeVisible();
    await page.getByRole("link", { name: "Volver a entrar" }).click();
    await expect(page).toHaveURL(/\/acceso(\?|$)/);
    await expect(page.getByRole("heading", { level: 1, name: "Inicia sesión" })).toBeVisible();
  });

  test("«Sesión cerrada» no pide sesión", async ({ page }) => {
    await page.goto("/sesion-cerrada?rol=usuario");
    await expect(page).toHaveURL(/\/sesion-cerrada(\?|$)/);
  });

  test("«Sesión expirada»: se explica una vez y su botón abre el formulario", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti&escenario=sin-sesion");
    await expect(page.getByRole("heading", { level: 1, name: "Tu sesión expiró" })).toBeVisible();
    await expect(page.getByText("Por seguridad cerramos la sesión cuando pasa un rato sin actividad. Inicia sesión de nuevo para seguir.")).toBeVisible();
    await page.getByRole("button", { name: "Iniciar sesión" }).click();
    const titulo = page.getByRole("heading", { level: 1, name: "Inicia sesión" });
    await expect(titulo).toBeVisible();
    await expect(titulo).toBeFocused();
  });

  test("después de expirar, «Inicia sesión» ya no repite el aviso", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti&escenario=sin-sesion");
    await page.getByRole("button", { name: "Iniciar sesión" }).click();
    await page.goto("/acceso?rol=ninguno");
    await expect(page.getByRole("heading", { level: 1, name: "Inicia sesión" })).toBeVisible();
  });
});

test.describe("Aviso antes de que termine la sesión", () => {
  test.beforeEach(async ({ page }) => {
    await page.clock.install({ time: new Date("2026-12-07T12:00:00-06:00") });
  });

  test("dos minutos antes avisa; «Seguir conectado» renueva y lo cierra", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti&vida=300");
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toBeVisible();
    await expect(page.getByRole("dialog")).toHaveCount(0);
    await page.clock.fastForward("02:55");
    await expect(page.getByRole("dialog")).toHaveCount(0);
    await page.clock.fastForward("00:10");
    const dialogo = page.getByRole("dialog", { name: "Tu sesión está por terminar" });
    await expect(dialogo).toBeVisible();
    await expect(dialogo).toBeFocused();
    await expect(dialogo).toContainText("Por seguridad, tu sesión se cerrará pronto si no haces nada.");
    await expect(dialogo.locator(".btn-primary")).toHaveText(/Seguir conectado/);
    await dialogo.getByRole("button", { name: "Seguir conectado" }).click();
    await expect(page.getByRole("dialog")).toHaveCount(0);
    // La sesión se alargó: el siguiente aviso es dentro de otros 3 min, no ahora.
    await page.clock.fastForward("02:00");
    await expect(page.getByRole("dialog")).toHaveCount(0);
    await page.clock.fastForward("01:10");
    await expect(page.getByRole("dialog", { name: "Tu sesión está por terminar" })).toBeVisible();
  });

  test("Esc equivale a «Seguir conectado» (la opción segura)", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti&vida=300");
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toBeVisible();
    await page.clock.fastForward("03:05");
    await expect(page.getByRole("dialog")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog")).toHaveCount(0);
    await page.clock.fastForward("01:00");
    await expect(page.getByRole("dialog")).toHaveCount(0);
  });

  test("el foco queda dentro del cuadro y vuelve a donde estaba al cerrarlo", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti&vida=300");
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toBeVisible();
    await page.getByRole("button", { name: /Luis Herrera/ }).focus();
    await page.clock.fastForward("03:05");
    const dialogo = page.getByRole("dialog");
    await expect(dialogo).toBeVisible();
    for (let i = 0; i < 4; i++) await page.keyboard.press("Tab");
    expect(await dialogo.evaluate((d) => d.contains(document.activeElement))).toBe(true);
    await dialogo.getByRole("button", { name: "Seguir conectado" }).click();
    await expect(page.getByRole("button", { name: /Luis Herrera/ })).toBeFocused();
  });

  test("«Cerrar sesión» del cuadro sale a «Sesión cerrada»", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti&vida=300");
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toBeVisible();
    await page.clock.fastForward("03:05");
    await page.getByRole("dialog").getByRole("button", { name: "Cerrar sesión" }).click();
    await expect(page).toHaveURL(/\/sesion-cerrada(\?|$)/);
  });

  test("si no se hace nada, al vencer la sesión se explica en «Inicia sesión»", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti&vida=300");
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toBeVisible();
    await page.clock.fastForward("05:05");
    await expect(page).toHaveURL(/\/acceso(\?|$)/);
    await expect(page.getByRole("heading", { level: 1, name: "Tu sesión expiró" })).toBeVisible();
  });

  test("sin sesión no hay cuadro de aviso", async ({ page }) => {
    await page.goto("/acceso?rol=ninguno&vida=300");
    await page.clock.fastForward("10:00");
    await expect(page.getByRole("dialog")).toHaveCount(0);
  });
});

test.describe("Sesión con vencimiento muy lejano", () => {
  // `setTimeout` guarda su espera en 32 bits: pasados ~24,8 días da la vuelta y el aviso salía a los pocos segundos
  // (y, al renovar la lectura de la sesión, se reprogramaba sin parar). Esta vida deja el aviso en 2^32 ms + 1,7 s.
  test("no abre el aviso de sesión antes de tiempo", async ({ page }) => {
    await page.goto("/mesa/solicitudes?rol=ti&vida=4295089");
    await expect(page.getByRole("heading", { level: 1, name: "Solicitudes por aprobar" })).toBeVisible();
    await page.waitForTimeout(3500);
    await expect(page.getByRole("dialog")).toHaveCount(0);
    await expect(page).toHaveURL(/\/mesa\/solicitudes/);
  });
});
