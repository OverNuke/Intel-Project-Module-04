import { expect, test } from "@playwright/test";

test.describe("Chat · campo de mensaje", () => {
  test("Enviar está deshabilitado con motivo mientras no haya texto", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    const enviar = page.getByRole("button", { name: "Enviar" });
    await expect(enviar).toHaveAttribute("aria-disabled", "true");
    await expect(enviar).toHaveAttribute("data-tooltip", "Escribe un mensaje para enviar");
    await page.getByLabel("Mensaje").fill("hola");
    await expect(enviar).not.toHaveAttribute("aria-disabled", "true");
  });

  test("Enter envía y Mayús + Enter agrega una línea", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    const campo = page.getByLabel("Mensaje");
    await campo.fill("Primera línea");
    await campo.press("Shift+Enter");
    await campo.type("Segunda línea");
    await expect(campo).toHaveValue("Primera línea\nSegunda línea");
    await campo.press("Enter");
    await expect(campo).toHaveValue("");
    await expect(page.locator("#hilo .msg--user").last()).toContainText("Primera línea");
  });

  test("las pastillas de respuesta envían igual que el texto escrito", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    await page.getByRole("button", { name: "Desde ayer" }).click();
    await expect(page.locator("#hilo .msg--user").last()).toHaveText(/Tú\s*Desde ayer/);
    await expect(page.getByText("Referencia provisional")).toBeVisible();
  });

  test("Detener (Esc) cancela la espera y no se pierde nada", async ({ page }) => {
    await page.goto("/chat/seguimiento?escenario=lento");
    await page.getByLabel("Mensaje").fill("Hola");
    await page.getByLabel("Mensaje").press("Enter");
    await expect(page.getByRole("button", { name: "Detener" })).toBeVisible();
    await expect(page.getByText("Evaluando el riesgo…")).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("button", { name: "Enviar" })).toBeVisible();
    await expect(page.getByText("Evaluando el riesgo…")).toHaveCount(0);
  });

  test("Ocultar chat esconde el hilo pero nunca el aviso de emergencia", async ({ page }) => {
    await page.goto("/chat/emergencia");
    const aviso = page.getByRole("alert");
    await expect(aviso).toContainText("911");
    await expect(aviso).toContainText("5100");
    await page.getByRole("button", { name: "Ocultar chat" }).click();
    await expect(page.locator("#hilo")).toBeHidden();
    await expect(aviso).toBeVisible();
    await expect(page.getByRole("button", { name: "Mostrar chat" })).toHaveAttribute("aria-controls", "hilo");
    await expect(page.locator("#hilo").getByRole("alert")).toHaveCount(0);
  });

  test("el aviso de escalamiento no tiene forma de cerrarse", async ({ page }) => {
    await page.goto("/chat/escalamiento");
    const aviso = page.getByRole("alert");
    await expect(aviso).toContainText("Escalamiento");
    await expect(aviso.getByRole("button")).toHaveCount(0);
  });

  test("hilo cerrado: campo y Enviar deshabilitados con motivo", async ({ page }) => {
    await page.goto("/chat/hilo-cerrado");
    await expect(page.getByText("Esta solicitud está cerrada.")).toBeVisible();
    await expect(page.getByLabel("Mensaje")).toBeDisabled();
    await expect(page.getByRole("button", { name: "Enviar" })).toHaveAttribute("aria-disabled", "true");
    await expect(page.getByRole("button", { name: "Adjuntar captura" })).toHaveAttribute("aria-disabled", "true");
  });

  test("adjuntar una captura muestra la ficha y se puede quitar", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    await page.locator("#archivo").setInputFiles({ name: "captura.png", mimeType: "image/png", buffer: Buffer.from("png") });
    const grupo = page.getByRole("group", { name: "Archivos adjuntos" });
    await expect(grupo).toContainText("captura.png");
    await page.getByRole("button", { name: "Quitar captura.png" }).click();
    await expect(grupo).toHaveCount(0);
  });

  test("después de enviar con adjunto no queda nada en localStorage ni sessionStorage", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    await page.locator("#archivo").setInputFiles({ name: "captura.png", mimeType: "image/png", buffer: Buffer.from("png") });
    await page.getByLabel("Mensaje").fill("Mi laptop se apaga sola cuando abro Teams.");
    await page.getByLabel("Mensaje").press("Enter");
    await expect(page.locator("#hilo .msg").last()).toBeVisible();
    const guardado = await page.evaluate(() => ({ local: { ...localStorage }, sesion: { ...sessionStorage } }));
    expect(guardado).toEqual({ local: {}, sesion: {} });
  });

  test("si el envío falla, el texto escrito se conserva y se avisa", async ({ page }) => {
    await page.goto("/chat/seguimiento?escenario=error");
    const campo = page.getByLabel("Mensaje");
    await campo.fill("Mi laptop se apaga sola.");
    await campo.press("Enter");
    await expect(page.getByRole("alert")).toContainText("No pudimos enviar tu mensaje. Inténtalo de nuevo.");
    await expect(campo).toHaveValue("Mi laptop se apaga sola.");
    await expect(page.locator("#hilo .msg--user")).toHaveCount(1);
  });

  test("el texto del usuario es un dato: el HTML no se interpreta", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    await page.getByLabel("Mensaje").fill('<img src=x onerror="window.__xss=1"><b>negrita</b>');
    await page.getByLabel("Mensaje").press("Enter");
    await expect(page.locator("#hilo .msg--user").last()).toContainText("<b>negrita</b>");
    expect(await page.evaluate(() => (window as unknown as { __xss?: number }).__xss)).toBeUndefined();
  });
});

test.describe("Chat · A2-Usuario", () => {
  test("«Abrir borrador» abre una vista de solo lectura y Cerrar devuelve el foco", async ({ page }) => {
    await page.goto("/chat/borrador");
    const abrir = page.getByRole("button", { name: "Abrir borrador" });
    await abrir.click();
    const dialogo = page.getByRole("dialog", { name: "Tu borrador" });
    await expect(dialogo).toBeVisible();
    await expect(dialogo).toContainText("Esperando a la mesa de TI");
    await expect(dialogo.getByRole("button", { name: "Aprobar" })).toHaveCount(0);
    await expect(dialogo.getByRole("button", { name: "Rechazar" })).toHaveCount(0);
    await dialogo.getByRole("button", { name: "Cerrar", exact: true }).click();
    await expect(dialogo).toBeHidden();
    await expect(abrir).toBeFocused();
  });
});

// Q-29 (decidido por Keff, 2026-12-07): «Volver» regresa a la pantalla anterior de la app; sin historial dentro de la app
// va a /inicio. Antes iba siempre a /mesa/solicitudes, que ahora es solo del rol TI.
test.describe("«Volver» del chat (Q-29)", () => {
  for (const rol of ["usuario", "supervisor", "ti"]) {
    test(`sin historial dentro de la app lleva a /inicio (${rol})`, async ({ page }) => {
      await page.goto(`/chat/seguimiento?rol=${rol}`);
      await page.getByRole("button", { name: "Volver" }).click();
      await expect(page).toHaveURL(/\/inicio(\?|$)/);
      await expect(page.getByRole("heading", { name: "Sin acceso" })).toHaveCount(0);
    });
  }

  test("con historial dentro de la app regresa a la pantalla anterior", async ({ page }) => {
    await page.goto("/tickets?rol=usuario");
    await expect(page.getByRole("heading", { level: 1, name: "Mis tickets" })).toBeVisible();
    await page.evaluate(() => {
      history.pushState({ ariadna: true, indice: 1 }, "", `/chat/seguimiento${location.search}`);
      dispatchEvent(new PopStateEvent("popstate"));
    });
    await page.getByRole("button", { name: "Volver" }).click();
    await expect(page).toHaveURL(/\/tickets(\?|$)/);
  });
});

// Q-34 (decidido por Keff, 2026-12-07): el servidor admite 1 a 4000 caracteres. Más de eso no se envía: «Enviar» queda
// deshabilitado con su motivo y se ve un aviso. No se recorta nada en silencio.
test.describe("Mensaje de más de 4000 caracteres (Q-34)", () => {
  const AVISO = "Tu mensaje supera los 4000 caracteres. Acórtalo para enviarlo.";

  test("con 4001 caracteres «Enviar» se deshabilita con su motivo, se avisa y Enter no envía", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    await page.getByLabel("Mensaje").fill("a".repeat(4001));
    const enviar = page.getByRole("button", { name: "Enviar" });
    await expect(enviar).toHaveAttribute("aria-disabled", "true");
    await expect(enviar).toHaveAttribute("data-tooltip", AVISO);
    await expect(page.locator(".note").filter({ hasText: AVISO })).toBeVisible();
    const mensajes = await page.locator(".msg").count();
    await page.getByLabel("Mensaje").press("Enter");
    await expect(page.locator(".msg")).toHaveCount(mensajes);
    await expect(page.getByLabel("Mensaje")).toHaveValue("a".repeat(4001));
  });

  test("con 4000 caracteres se puede enviar y no hay aviso", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    await page.getByLabel("Mensaje").fill("a".repeat(4000));
    await expect(page.getByRole("button", { name: "Enviar" })).not.toHaveAttribute("aria-disabled", "true");
    await expect(page.locator(".note").filter({ hasText: AVISO })).toHaveCount(0);
  });

  test("se cuentan caracteres, no unidades de UTF-16: 4000 emojis sí se pueden enviar", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    await page.getByLabel("Mensaje").fill("😀".repeat(4000));
    await expect(page.getByRole("button", { name: "Enviar" })).not.toHaveAttribute("aria-disabled", "true");
  });

  test("al acortar el mensaje el aviso desaparece y «Enviar» vuelve a funcionar", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    await page.getByLabel("Mensaje").fill("a".repeat(4001));
    await expect(page.locator(".note").filter({ hasText: AVISO })).toBeVisible();
    await page.getByLabel("Mensaje").fill("a".repeat(100));
    await expect(page.locator(".note").filter({ hasText: AVISO })).toHaveCount(0);
    await expect(page.getByRole("button", { name: "Enviar" })).not.toHaveAttribute("aria-disabled", "true");
  });
});
