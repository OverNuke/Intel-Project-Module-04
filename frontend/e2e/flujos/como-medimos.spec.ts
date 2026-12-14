import { expect, test } from "@playwright/test";

// Nota de transparencia (SDD 016, criterios 4 a 6). Los textos son los aprobados por Keff (Q-6): cambiarlos
// exige su aprobación, por eso aquí van completos y literales.

const TITULO = "Cómo medimos y qué hacemos con tus datos";
const INTRODUCCION =
  "Ariadna es un proyecto académico. Usa solo datos sintéticos: no escribas datos reales. Esta página no es un aviso de privacidad legal.";
const APARTADOS: ReadonlyArray<readonly [string, string]> = [
  ["Qué se guarda.", "Tu cuenta (nombre y correo), tu conversación, el borrador y el ticket, quién aprobó o rechazó y cuándo, y los avisos generados."],
  ["Datos personales.", "Antes de guardar la conversación o enviarla al modelo, un filtro oculta los tipos de datos que reconoce. No lo detecta todo."],
  ["Quién procesa el texto.", "El texto, ya filtrado, se envía a Gemini, de Google. Usamos el servicio de pago: Google no usa lo enviado para mejorar sus productos, y lo registra por un tiempo limitado para detectar usos prohibidos y cumplir obligaciones legales."],
  ["Qué medimos.", "De cada solicitud: el área, la categoría sugerida, si se aprobó, se rechazó, venció o se transfirió y por qué, cuántas preguntas hizo Ariadna, si se detectó una emergencia o un escalamiento, y cuándo llegó y se registró. En «Seguimiento del agente», las cifras del proceso son totales de las solicitudes terminadas desde el último reinicio del servidor."],
  ["Registro de funcionamiento.", "Enviamos a LangSmith, un servicio de LangChain, un registro de cada solicitud: tu mensaje y las respuestas del agente, ya filtrados. Sirve para revisar cómo responde y mejorar las métricas."],
  ["Cuánto dura.", "En la versión publicada, lo que guarda el servidor se borra cuando se reinicia, se actualiza o se duerme. Los correos ya enviados permanecen en el buzón de demostración, y LangSmith conserva sus registros 14 o 180 días. No hay una opción para borrar tus datos."],
  ["En tu navegador.", "Una cookie de sesión, la fecha en que cerraste el aviso del chat y, si elegiste el modo oscuro, esa preferencia."],
  ["Correo.", "En la versión publicada, Ariadna decide cuándo hay que avisar a TI y envía el aviso por Gmail a un buzón de demostración. El aviso puede incluir tu mensaje o un resumen, ya filtrados y, en una emergencia, tu contacto. En una emergencia o al pasar tu caso a una persona, Ariadna solo dice que avisó si el correo salió; si no pudo, te pide que contactes a la mesa de TI. Ninguna solicitud se registra como ticket hasta que una persona de TI la aprueba. Los demás avisos se guardan, pero no se envían."],
];

test.describe("Cómo medimos (/como-medimos)", () => {
  test("se lee sin sesión, con su título de pestaña y el texto aprobado completo", async ({ page }) => {
    await page.goto("/como-medimos?rol=ninguno");
    await expect(page).toHaveURL(/\/como-medimos/);
    await expect(page.getByRole("heading", { level: 1, name: TITULO })).toBeVisible();
    await expect(page).toHaveTitle(`${TITULO} · Ariadna`);
    await expect(page.getByRole("main").getByText(INTRODUCCION, { exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { level: 2 })).toHaveText(APARTADOS.map(([titulo]) => titulo));
    for (const [, texto] of APARTADOS) await expect(page.getByRole("main").getByText(texto, { exact: true })).toBeVisible();
    await expect(page.getByRole("link", { name: "Volver al inicio" })).toHaveAttribute("href", "/");
  });

  test("con sesión también se lee: no redirige a Inicio", async ({ page }) => {
    await page.goto("/como-medimos?rol=usuario");
    await expect(page.getByRole("heading", { level: 1, name: TITULO })).toBeVisible();
    await expect(page).toHaveURL(/\/como-medimos/);
  });
});

test.describe("Cómo medimos · enlaces", () => {
  test("el pie de la portada lleva a la nota", async ({ page }) => {
    await page.goto("/?rol=ninguno");
    await page.locator("footer").getByRole("link", { name: TITULO }).click();
    await expect(page.getByRole("heading", { level: 1, name: TITULO })).toBeVisible();
  });

  test("el aviso del chat la abre en otra pestaña y lo escrito sin enviar sigue ahí", async ({ page }) => {
    await page.goto("/chat/seguimiento");
    const campo = page.getByRole("textbox");
    await campo.fill("La impresora no imprime");
    const enlace = page.getByRole("region", { name: "Antes de escribir" }).getByRole("link", { name: TITULO });
    const [nueva] = await Promise.all([page.context().waitForEvent("page"), enlace.click()]);
    await expect(nueva.getByRole("heading", { level: 1, name: TITULO })).toBeVisible();
    await expect(page).toHaveURL(/\/chat\/seguimiento/);
    await expect(campo).toHaveValue("La impresora no imprime");
  });
});

test.describe("Cómo medimos · ancho", () => {
  // 320 px es el mínimo de WCAG 1.4.10; 640 px equivale a 1280 con zoom al 200 %.
  for (const ancho of [320, 640]) {
    test(`a ${ancho} px no hay desplazamiento horizontal`, async ({ page }) => {
      await page.setViewportSize({ width: ancho, height: 700 });
      await page.goto("/como-medimos?rol=ninguno");
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBe(0);
    });
  }
});
