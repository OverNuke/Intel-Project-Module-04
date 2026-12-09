import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { build } from "vite";
import { expect, test, type Page, type Route } from "@playwright/test";

// El cliente real contra respuestas simuladas con `page.route` (forma de la spec 006). NO hay servidor: esto no
// prueba el backend. `?api=real` solo existe en desarrollo; en producción el cliente real es el único.
const HILO = "0b8e6a52-7c1f-4f0e-8f2c-9d3a4b5c6d7e";
const SOLICITUD = "3d2f0c11-5a9b-4e7d-9c62-1f8a0b7e4d23";
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const FOLIO = "ALFA-TI-2026-000001";

const SOLICITUDES = [
  { id: SOLICITUD, referencia: "PROV-0001", resumen: "[Red y VPN] No conecta a la VPN", categoria: "Red y VPN", prioridad: "Media", venceEn: "2027-01-01T10:00:00-06:00" },
];
const BORRADOR = {
  id: SOLICITUD, referencia: "PROV-0001", categoria: "Red y VPN", subcategoria: "VPN", impacto: "Medio", urgencia: "Media",
  prioridad: "Media", fechaLimite: "2027-01-04T10:00:00-06:00", resumen: "[Red y VPN] No conecta a la VPN",
  descripcion: [{ etiqueta: "Qué ocurre", valor: ["no conecta a la VPN"] }, { etiqueta: "Ya intentó", valor: null }],
  venceEn: "2027-01-01T10:00:00-06:00",
};

const hiloVacio = { id: HILO, estado: "seguimiento", mensajes: [], opciones: [], datos: { extensionEmergencias: "100", borradorEnChat: false } };
const hiloEnRevision = {
  ...hiloVacio,
  estado: "en_revision",
  mensajes: [
    { id: "m:usuario", autor: "usuario", contenido: ["Soy ", { marca: "NOMBRE" }, ", no conecta la VPN."] },
    { id: "m:ariadna", autor: "ariadna", contenido: ["Tu solicitud está completa. Un agente de TI la revisará y te aviso el resultado."] },
  ],
  datos: { extensionEmergencias: "100", referencia: "PROV-0001", borradorEnChat: false },
};

const SESION_DE_TI = { cuerpo: { nombre: "Luis Herrera", correo: "luis.herrera@alfa.example", rol: "ti", expiraEn: "2099-01-01T00:00:00-06:00" } };

interface Peticion {
  metodo: string;
  ruta: string;
  cuerpo: string | null;
}
type Respuesta = { estado?: number; cuerpo?: unknown; demoraMs?: number; cabeceras?: Record<string, string> } | "red";

/** Atiende `/api/*`. La clave es «MÉTODO ruta»; con varias respuestas, se usan en orden y la última se repite. */
async function servidor(page: Page, rutas: Record<string, Respuesta | Respuesta[]>): Promise<Peticion[]> {
  const peticiones: Peticion[] = [];
  // Por ruta exacta: `**/api/**` atraparía también los módulos de `src/api/` que sirve Vite.
  await page.route(
    (url) => url.pathname.startsWith("/api/"),
    async (route: Route) => {
      const r = route.request();
      const ruta = new URL(r.url()).pathname;
      // La consulta de sesión al arrancar (SDD 007) no es lo que miden estas pruebas: no entra en la lista de peticiones.
      if (!(r.method() === "GET" && ruta === "/api/sesion")) peticiones.push({ metodo: r.method(), ruta, cuerpo: r.postData() });
      // Desde el SDD 007 todo `/api/*` pide sesión: si la prueba no define `GET /api/sesion`, hay una cuenta de TI vigente.
      const definida = rutas[`${r.method()} ${ruta}`] ?? (r.method() === "GET" && ruta === "/api/sesion" ? SESION_DE_TI : undefined);
      const respuesta: Respuesta = Array.isArray(definida)
        ? ((definida.length > 1 ? definida.shift() : definida[0]) as Respuesta)
        : (definida ?? { estado: 404, cuerpo: { error: "no_existe" } });
      if (respuesta === "red") return route.abort("connectionfailed");
      if (respuesta.demoraMs) await new Promise((listo) => setTimeout(listo, respuesta.demoraMs));
      await route.fulfill({ status: respuesta.estado ?? 200, contentType: "application/json", headers: respuesta.cabeceras, body: JSON.stringify(respuesta.cuerpo ?? {}) });
    },
  );
  return peticiones;
}

const lista = "GET /api/mesa/solicitudes";
const detalle = `GET /api/mesa/solicitudes/${SOLICITUD}`;
const aprobar = `POST /api/mesa/solicitudes/${SOLICITUD}/aprobar`;
const rechazar = `POST /api/mesa/solicitudes/${SOLICITUD}/rechazar`;
const resultado = `GET /api/mesa/solicitudes/${SOLICITUD}/resultado`;
const leerHilo = `GET /api/hilos/${HILO}`;
const mandar = `POST /api/hilos/${HILO}/mensajes`;

const abrirMesa = (page: Page) => page.goto("/mesa/solicitudes?api=real");
const abrirBorrador = async (page: Page) => {
  await abrirMesa(page);
  await page.locator(`.vista-tabla [data-abrir="${SOLICITUD}"]`).click();
  await expect(page.getByRole("dialog")).toBeVisible();
};
const campo = (page: Page) => page.getByLabel("Mensaje", { exact: true });
const escribirYEnviar = async (page: Page, texto: string) => {
  await campo(page).fill(texto);
  await campo(page).press("Enter");
};
const idsEnviados = (p: Peticion[]) => p.filter((x) => x.metodo === "POST").map((x) => (JSON.parse(x.cuerpo ?? "{}") as { id_mensaje: string }).id_mensaje);

test.describe("Cliente real · mesa", () => {
  test("lista, abre el borrador y aprueba con las rutas de la spec", async ({ page }) => {
    const p = await servidor(page, { [lista]: { cuerpo: SOLICITUDES }, [detalle]: { cuerpo: BORRADOR }, [aprobar]: { cuerpo: { tipo: "aprobada", folio: FOLIO } } });
    await abrirBorrador(page);
    await page.getByRole("button", { name: "Aprobar" }).click();
    await expect(page.getByRole("heading", { name: "Solicitud aprobada" })).toBeVisible();
    await expect(page.getByText(FOLIO)).toBeVisible();
    // El resultado sale de la respuesta del POST: no se pide `/resultado` (spec, diferencia 3).
    expect(p.map((x) => `${x.metodo} ${x.ruta}`)).toEqual([lista, detalle, aprobar]);
    expect(p[2]?.cuerpo).toBeNull();
  });

  test("rechazar pide su ruta y muestra el resultado", async ({ page }) => {
    const p = await servidor(page, { [lista]: { cuerpo: SOLICITUDES }, [detalle]: { cuerpo: BORRADOR }, [rechazar]: { cuerpo: { tipo: "rechazada" } } });
    await abrirBorrador(page);
    await page.getByRole("button", { name: "Rechazar" }).click();
    await page.getByRole("button", { name: "Rechazar solicitud" }).click();
    await expect(page.getByRole("heading", { name: "Solicitud rechazada" })).toBeVisible();
    expect(p.filter((x) => x.metodo === "POST").map((x) => x.ruta)).toEqual([`/api/mesa/solicitudes/${SOLICITUD}/rechazar`]);
  });

  test("el doble clic en Aprobar envía una sola petición", async ({ page }) => {
    const p = await servidor(page, { [lista]: { cuerpo: SOLICITUDES }, [detalle]: { cuerpo: BORRADOR }, [aprobar]: { cuerpo: { tipo: "aprobada", folio: FOLIO }, demoraMs: 400 } });
    await abrirBorrador(page);
    await page.getByRole("button", { name: "Aprobar" }).dblclick();
    await expect(page.getByRole("heading", { name: "Solicitud aprobada" })).toBeVisible();
    expect(p.filter((x) => x.metodo === "POST")).toHaveLength(1);
  });

  test("«ya decidida» se muestra con lo que dijo el servidor", async ({ page }) => {
    await servidor(page, { [lista]: { cuerpo: SOLICITUDES }, [detalle]: { cuerpo: BORRADOR }, [aprobar]: { cuerpo: { tipo: "ya_decidida", decision: "rechazada", cuando: "Hoy · 10:42, desde la mesa de TI" } } });
    await abrirBorrador(page);
    await page.getByRole("button", { name: "Aprobar" }).click();
    await expect(page.getByText("Hoy · 10:42, desde la mesa de TI")).toBeVisible();
  });

  test("al cerrar la ventana el foco vuelve a la fila (spec, diferencia 10)", async ({ page }) => {
    await servidor(page, { [lista]: { cuerpo: SOLICITUDES }, [detalle]: { cuerpo: BORRADOR } });
    await abrirBorrador(page);
    await page.keyboard.press("Escape");
    await expect(page.locator(`.vista-tabla [data-abrir="${SOLICITUD}"]`)).toBeFocused();
  });

  // S4 (aprobado por Keff, ODD frontend-prototipo-completo): 401 → «Tu sesión expiró» en «Inicia sesión»; 403 → «Sin acceso».
  test("401 en la lista: la sesión terminó y «Inicia sesión» lo explica", async ({ page }) => {
    await servidor(page, { [lista]: { estado: 401, cuerpo: { error: "sin_sesion" } } });
    await abrirMesa(page);
    await expect(page).toHaveURL(/\/acceso\?api=real$/);
    await expect(page.getByRole("heading", { level: 1, name: "Tu sesión expiró" })).toBeVisible();
  });

  test("403 en la lista: «Sin acceso»", async ({ page }) => {
    await servidor(page, { [lista]: { estado: 403, cuerpo: { error: "sin_acceso" } } });
    await abrirMesa(page);
    await expect(page).toHaveURL(/\/sin-acceso\?api=real$/);
    await expect(page.getByRole("heading", { level: 1, name: "Sin acceso" })).toBeVisible();
  });

  test("error de red en la lista: el mismo estado de error", async ({ page }) => {
    await servidor(page, { [lista]: "red" });
    await abrirMesa(page);
    await expect(page.getByRole("alert")).toContainText("No pudimos cargar las solicitudes por aprobar.");
  });

  test("404 al abrir un borrador que ya no está pendiente: se vuelve a la lista", async ({ page }) => {
    await servidor(page, { [lista]: { cuerpo: SOLICITUDES } });
    await abrirMesa(page);
    await page.locator(`.vista-tabla [data-abrir="${SOLICITUD}"]`).click();
    await expect(page).toHaveURL(/\/mesa\/solicitudes\?api=real$/);
    await expect(page.getByRole("dialog")).toHaveCount(0);
  });

  test("falla al abrir un borrador: estado de error, sin ventana", async ({ page }) => {
    await servidor(page, { [lista]: { cuerpo: SOLICITUDES }, [detalle]: { estado: 500, cuerpo: { error: "interno" } } });
    await abrirMesa(page);
    await page.locator(`.vista-tabla [data-abrir="${SOLICITUD}"]`).click();
    await expect(page.getByRole("alert")).toContainText("No pudimos cargar las solicitudes por aprobar.");
    await expect(page.getByRole("dialog")).toHaveCount(0);
  });

  for (const [estado, ruta, titulo] of [[401, /\/acceso\?api=real$/, "Tu sesión expiró"], [403, /\/sin-acceso\?api=real$/, "Sin acceso"]] as const) {
    test(`${estado} al aprobar: no se decide y se explica (S4)`, async ({ page }) => {
      await servidor(page, { [lista]: { cuerpo: SOLICITUDES }, [detalle]: { cuerpo: BORRADOR }, [aprobar]: { estado, cuerpo: { error: "x" } } });
      await abrirBorrador(page);
      await page.getByRole("button", { name: "Aprobar" }).click();
      await expect(page).toHaveURL(ruta);
      await expect(page.getByRole("heading", { level: 1, name: titulo })).toBeVisible();
      await expect(page.getByRole("dialog")).toHaveCount(0);
    });
  }

  for (const estado of [404, 409, 422, 429, "red"] as const) {
    test(`${estado} al aprobar: no se decide y la ventana sigue abierta`, async ({ page }) => {
      await servidor(page, { [lista]: { cuerpo: SOLICITUDES }, [detalle]: { cuerpo: BORRADOR }, [aprobar]: estado === "red" ? "red" : { estado, cuerpo: { error: "x" } } });
      await abrirBorrador(page);
      await page.getByRole("button", { name: "Aprobar" }).click();
      await expect(page.getByRole("dialog").getByRole("alert")).toContainText("No pudimos registrar tu decisión.");
      await expect(page).not.toHaveURL(/resultado/);
    });
  }

  test("abrir el resultado directamente lo pide; sin decisión, vuelve a la lista", async ({ page }) => {
    await servidor(page, { [lista]: { cuerpo: SOLICITUDES }, [resultado]: [{ cuerpo: { tipo: "llego_tarde" } }, { estado: 404, cuerpo: { error: "sin_decision" } }] });
    await page.goto(`/mesa/solicitudes/${SOLICITUD}/resultado?api=real`);
    await expect(page.getByRole("heading", { name: "Tu decisión llegó tarde" })).toBeVisible();
    await page.reload();
    await expect(page).toHaveURL(/\/mesa\/solicitudes\?api=real$/);
  });

  test("401 al leer el resultado: la sesión terminó y «Inicia sesión» lo explica", async ({ page }) => {
    await servidor(page, { [resultado]: { estado: 401, cuerpo: { error: "sin_sesion" } } });
    await page.goto(`/mesa/solicitudes/${SOLICITUD}/resultado?api=real`);
    await expect(page).toHaveURL(/\/acceso\?api=real$/);
    await expect(page.getByRole("heading", { level: 1, name: "Tu sesión expiró" })).toBeVisible();
  });

  test("500 al leer el resultado: error con «Reintentar»", async ({ page }) => {
    await servidor(page, { [resultado]: [{ estado: 500, cuerpo: { error: "interno" } }, { cuerpo: { tipo: "rechazada" } }] });
    await page.goto(`/mesa/solicitudes/${SOLICITUD}/resultado?api=real`);
    await expect(page.getByRole("alert")).toContainText("No pudimos cargar el resultado.");
    await page.getByRole("button", { name: "Reintentar" }).click();
    await expect(page.getByRole("heading", { name: "Solicitud rechazada" })).toBeVisible();
  });
});

test.describe("Cliente real · chat", () => {
  for (const ruta of ["/chat", "/chat/nuevo", "/chat/en-revision"]) {
    test(`${ruta} abre un hilo nuevo con un UUID en la URL`, async ({ page }) => {
      const p = await servidor(page, {});
      await page.goto(`${ruta}?api=real`);
      await expect(page).toHaveURL(/\/chat\/[0-9a-f-]{36}\?api=real$/);
      const id = new URL(page.url()).pathname.split("/")[2] ?? "";
      expect(id).toMatch(UUID);
      await expect.poll(() => p.map((x) => x.ruta)).toEqual([`/api/hilos/${id}`]);
    });
  }

  test("envía con id_mensaje, muestra «procesando» y pinta el hilo que devuelve la API", async ({ page }) => {
    const p = await servidor(page, { [leerHilo]: { cuerpo: hiloVacio }, [mandar]: { cuerpo: hiloEnRevision, demoraMs: 600 } });
    await page.goto(`/chat/${HILO}?api=real`);
    await escribirYEnviar(page, "Soy Ana, no conecta la VPN.");
    await expect(page.getByText("Evaluando el riesgo…")).toBeVisible();
    await expect(page.getByText("Referencia provisional")).toBeVisible();
    await expect(page.getByText("PROV-0001")).toBeVisible();
    const cuerpo = JSON.parse(p[1]?.cuerpo ?? "{}") as { id_mensaje: string; texto: string };
    expect(cuerpo.texto).toBe("Soy Ana, no conecta la VPN.");
    expect(cuerpo.id_mensaje).toMatch(UUID);
    expect(await page.evaluate(() => ({ local: { ...localStorage }, sesion: { ...sessionStorage } }))).toEqual({ local: {}, sesion: {} });
  });

  test("401 al enviar: la sesión terminó, se explica y no queda texto del usuario en el navegador (S4, BR-9)", async ({ page }) => {
    await servidor(page, { [leerHilo]: { cuerpo: hiloVacio }, [mandar]: { estado: 401, cuerpo: { error: "sin_sesion" } } });
    await page.goto(`/chat/${HILO}?api=real`);
    await escribirYEnviar(page, "No conecta la VPN");
    await expect(page).toHaveURL(/\/acceso\?api=real$/);
    await expect(page.getByRole("heading", { level: 1, name: "Tu sesión expiró" })).toBeVisible();
    expect(await page.evaluate(() => ({ local: { ...localStorage }, sesion: { ...sessionStorage } }))).toEqual({ local: {}, sesion: {} });
  });

  for (const estado of [404, 409, 422, 500, "red"] as const) {
    test(`${estado} al enviar: el texto se conserva, se avisa y el reintento repite el id_mensaje`, async ({ page }) => {
      const falla: Respuesta = estado === "red" ? "red" : { estado, cuerpo: { error: "x" } };
      const p = await servidor(page, { [leerHilo]: { cuerpo: hiloVacio }, [mandar]: [falla, { cuerpo: hiloEnRevision }] });
      await page.goto(`/chat/${HILO}?api=real`);
      await escribirYEnviar(page, "No conecta la VPN");
      await expect(page.getByText("No pudimos enviar tu mensaje. Inténtalo de nuevo.")).toBeVisible();
      await expect(campo(page)).toHaveValue("No conecta la VPN");
      await campo(page).press("Enter");
      await expect(page.getByText("PROV-0001")).toBeVisible();
      const ids = idsEnviados(p);
      expect(ids).toHaveLength(2);
      expect(ids[1]).toBe(ids[0]);
    });
  }

  // Q-34 (409): el hilo quedó interrumpido en el servidor; reintentar no sirve, así que se explica y se manda a recargar.
  test("409 hilo_interrumpido al enviar: aviso propio, sin «Inténtalo de nuevo», y el texto no se pierde", async ({ page }) => {
    await servidor(page, { [leerHilo]: { cuerpo: hiloVacio }, [mandar]: { estado: 409, cuerpo: { error: "hilo_interrumpido" } } });
    await page.goto(`/chat/${HILO}?api=real`);
    await escribirYEnviar(page, "No conecta la VPN");
    await expect(page.getByText("Esta conversación se interrumpió. Recarga la página para ver cómo quedó.")).toBeVisible();
    await expect(page.getByText("Inténtalo de nuevo")).toHaveCount(0);
    await expect(campo(page)).toHaveValue("No conecta la VPN");
  });

  // Q-35 (decidido por Keff, 2026-12-07): lo que se escribe durante la espera no se reemplaza si el envío falla.
  test("si el envío falla, el texto escrito durante la espera se conserva (y el mensaje fallido no se pierde)", async ({ page }) => {
    await servidor(page, { [leerHilo]: { cuerpo: hiloVacio }, [mandar]: { estado: 500, cuerpo: { error: "x" }, demoraMs: 800 } });
    await page.goto(`/chat/${HILO}?api=real`);
    await escribirYEnviar(page, "No conecta la VPN");
    await campo(page).fill("Además se cae el correo");
    await expect(page.getByText("No pudimos enviar tu mensaje. Inténtalo de nuevo.")).toBeVisible();
    await expect(campo(page)).toHaveValue("No conecta la VPN\nAdemás se cae el correo");
  });

  test("si no se puede leer el hilo, hay error con «Reintentar»", async ({ page }) => {
    await servidor(page, { [leerHilo]: [{ estado: 500, cuerpo: { error: "interno" } }, { cuerpo: hiloEnRevision }] });
    await page.goto(`/chat/${HILO}?api=real`);
    await expect(page.getByRole("alert")).toContainText("No pudimos cargar la conversación.");
    await page.getByRole("button", { name: "Reintentar" }).click();
    await expect(page.getByText("PROV-0001")).toBeVisible();
  });

  test("«Adjuntar» está desactivado y explica por qué", async ({ page }) => {
    await servidor(page, { [leerHilo]: { cuerpo: hiloVacio } });
    await page.goto(`/chat/${HILO}?api=real`);
    const adjuntar = page.getByRole("button", { name: "Adjuntar captura" });
    await expect(adjuntar).toHaveAttribute("aria-disabled", "true");
    await expect(adjuntar).toHaveAttribute("data-tooltip", "Desactivado por privacidad");
    await expect(adjuntar).toHaveAccessibleDescription("Desactivado por privacidad");
    let selector = false;
    page.on("filechooser", () => (selector = true));
    await adjuntar.click({ force: true }); // Playwright trata `aria-disabled` como desactivado: se fuerza el clic
    await page.locator("#archivo").setInputFiles({ name: "captura.png", mimeType: "image/png", buffer: Buffer.from("png") });
    await expect(page.getByRole("group", { name: "Archivos adjuntos" })).toHaveCount(0);
    expect(selector).toBe(false);
  });

  test("a 320 px el motivo largo de «Adjuntar» no desborda la página", async ({ page }) => {
    await servidor(page, { [leerHilo]: { cuerpo: hiloVacio } });
    await page.setViewportSize({ width: 320, height: 640 });
    await page.goto(`/chat/${HILO}?api=real`);
    await page.getByRole("button", { name: "Adjuntar captura" }).focus();
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBe(0);
  });

  test("«Detener» está desactivado: ni el botón ni Esc cortan la espera", async ({ page }) => {
    await servidor(page, { [leerHilo]: { cuerpo: hiloVacio }, [mandar]: { cuerpo: hiloEnRevision, demoraMs: 800 } });
    await page.goto(`/chat/${HILO}?api=real`);
    await escribirYEnviar(page, "No conecta la VPN");
    const detener = page.getByRole("button", { name: "Detener" });
    await expect(detener).toHaveAttribute("aria-disabled", "true");
    await expect(detener).toHaveAccessibleDescription("No se puede detener una respuesta en curso");
    await detener.click({ force: true });
    await page.keyboard.press("Escape");
    await expect(page.getByText("Evaluando el riesgo…")).toBeVisible();
    await expect(page.getByText("PROV-0001")).toBeVisible();
  });

  test("emergencia con aviso NO enviado: el aviso fijo no dice «ya avisé» (D-17, P-8)", async ({ page }) => {
    await servidor(page, { [leerHilo]: { cuerpo: { ...hiloVacio, estado: "emergencia", avisoFijo: "emergencia", datos: { extensionEmergencias: "100", avisado: false } } } });
    await page.goto(`/chat/${HILO}?api=real`);
    const aviso = page.getByRole("alert");
    await expect(aviso).toContainText("911");
    await expect(aviso).toContainText("ext. 100");
    await expect(aviso).toContainText("No pude avisar a una persona del área; comunícate directamente con la mesa de TI.");
    await expect(aviso).not.toContainText("ya avisé");
  });

  test("escalamiento con aviso NO enviado: no dice que lo pasó (D-17, P-8)", async ({ page }) => {
    await servidor(page, {
      [leerHilo]: { cuerpo: { ...hiloVacio, estado: "escalamiento", avisoFijo: "escalamiento", datos: { extensionEmergencias: "100", avisado: false, escalamiento: { tipo: "un asunto legal", contacto: "Jurídico" } } } },
    });
    await page.goto(`/chat/${HILO}?api=real`);
    const aviso = page.getByRole("alert");
    await expect(aviso).toContainText("Tu caso describe un asunto legal y necesita a Jurídico. No pude avisar a una persona del área; comunícate directamente con la mesa de TI.");
    await expect(aviso).not.toContainText("lo pasé");
  });

  test("con el aviso enviado, el texto es el del diseño", async ({ page }) => {
    await servidor(page, { [leerHilo]: { cuerpo: { ...hiloVacio, estado: "emergencia", avisoFijo: "emergencia", datos: { extensionEmergencias: "100", avisado: true } } } });
    await page.goto(`/chat/${HILO}?api=real`);
    await expect(page.getByRole("alert")).toContainText("ya avisé a una persona.");
  });
});

test("el paquete de producción usa el cliente real y no trae el simulado ni sus datos", async () => {
  const salida = join("test-results", "paquete-sin-simulado");
  await build({ logLevel: "silent", build: { outDir: salida, emptyOutDir: true } });
  const archivos = (dir: string): string[] =>
    readdirSync(dir).flatMap((n) => (statSync(join(dir, n)).isDirectory() ? archivos(join(dir, n)) : [join(dir, n)]));
  const textuales = archivos(salida).filter((r) => /\.(js|html)$/.test(r));
  const todo = textuales.map((r) => readFileSync(r, "utf-8")).join("\n");
  // Las rutas se arman al vuelo: se buscan las piezas que solo escribe `http-api.ts`.
  for (const pieza of ["/api/", "same-origin", "id_mensaje"]) expect(todo).toContain(pieza);
  for (const marca of ["PROV-0039", "ALFA-TI-2026-", "ya-decidida", "Sale humo del cuarto de servidores", "api=real"]) {
    expect(todo, `el paquete contiene «${marca}»`).not.toContain(marca);
  }
  // «Datos de ejemplo» ya no está prohibido a secas (decisión de Keff, opción A, 2026-12-07): las pantallas
  // «Fuera de V1» (TI, Supervisor, Mi equipo) lo llevan en producción por diseño aprobado. Solo puede aparecer
  // dentro de ese rótulo; los datos del simulado (PROV-0039, ALFA-TI-2026-…) siguen prohibidos arriba.
  const rotulado = todo.split("Fuera de V1 · Datos de ejemplo").join("");
  expect(rotulado, "«Datos de ejemplo» fuera del rótulo «Fuera de V1»").not.toContain("Datos de ejemplo");
});

// Spec 008: la pantalla de TI contra la forma de la API de cierre.
test.describe("Cliente real · cerrar un ticket", () => {
  const RESUMEN = { folio: FOLIO, resumen: "[Red y VPN] No conecta a la VPN", categoria: "Red y VPN", prioridad: "Media", estado: "nuevo", registradoEn: "2026-12-07T10:00:00-06:00" };
  const ABIERTO = { ...RESUMEN, fechaLimite: "2026-12-09T10:00:00-06:00", descripcion: [{ etiqueta: "Qué ocurre", valor: ["no conecta"] }] };
  const CERRADO = { ...ABIERTO, estado: "cerrado", cerradoEn: "2026-12-07T11:00:00-06:00", solucion: ["Escribí a ", { marca: "CORREO" }, " y se reinició."] };
  const listar = "GET /api/mesa/tickets";
  const leer = `GET /api/mesa/tickets/${FOLIO}`;
  const cerrar = `POST /api/mesa/tickets/${FOLIO}/cerrar`;

  async function pedirCierre(page: Page, solucion = "Se reinició el servicio.") {
    await page.goto("/ti?api=real");
    await page.getByRole("link", { name: FOLIO }).click();
    await page.getByRole("textbox", { name: "Solución" }).fill(solucion);
    await page.getByRole("button", { name: "Cerrar ticket", exact: true }).click();
  }
  const confirmar = (page: Page) => page.getByRole("button", { name: "Confirmar cierre" });
  const envios = (p: Peticion[]) => p.filter((x) => x.metodo === "POST");

  test("no envía nada hasta confirmar; el doble clic manda una sola petición con la solución", async ({ page }) => {
    const p = await servidor(page, { [listar]: [{ cuerpo: [RESUMEN] }, { cuerpo: [{ ...RESUMEN, estado: "cerrado" }] }], [leer]: { cuerpo: ABIERTO }, [cerrar]: { cuerpo: CERRADO, demoraMs: 400 } });
    await pedirCierre(page);
    await expect(confirmar(page)).toBeVisible();
    expect(envios(p)).toHaveLength(0);
    await confirmar(page).dblclick();
    await expect(page.getByRole("dialog").getByRole("status")).toContainText(`Ticket ${FOLIO} cerrado.`);
    await expect(page.getByRole("dialog")).toContainText("se reinició");
    expect(envios(p).map((x) => `${x.metodo} ${x.ruta}`)).toEqual([cerrar]);
    expect(JSON.parse(envios(p)[0]?.cuerpo ?? "{}")).toEqual({ solucion: "Se reinició el servicio." });
    await page.keyboard.press("Escape");
    await expect(page.getByRole("row", { name: new RegExp(FOLIO) })).toContainText("Cerrado");
  });

  test("«Volver» y Esc no envían ninguna petición", async ({ page }) => {
    const p = await servidor(page, { [listar]: { cuerpo: [RESUMEN] }, [leer]: { cuerpo: ABIERTO } });
    await pedirCierre(page);
    await page.getByRole("button", { name: "Volver" }).click();
    await page.getByRole("button", { name: "Cerrar ticket", exact: true }).click();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("dialog")).toHaveCount(0);
    expect(envios(p)).toHaveLength(0);
  });

  test("409: dice que ya estaba cerrado y muestra lo que guardó el servidor", async ({ page }) => {
    await servidor(page, { [listar]: { cuerpo: [RESUMEN] }, [leer]: [{ cuerpo: ABIERTO }, { cuerpo: CERRADO }], [cerrar]: { estado: 409, cuerpo: { error: "ya_cerrado" } } });
    await pedirCierre(page);
    await confirmar(page).click();
    await expect(page.getByRole("dialog").getByRole("alert")).toContainText("Este ticket ya estaba cerrado. No se cambió nada.");
    await expect(page.getByRole("dialog")).toContainText("se reinició");
  });

  for (const [estado, texto] of [[422, "Escribe qué se hizo para resolver el ticket."], [500, "No pudimos cerrar el ticket."], ["red", "No pudimos cerrar el ticket."]] as const) {
    test(`${estado} al cerrar: el ticket sigue abierto, se avisa y lo escrito se conserva`, async ({ page }) => {
      await servidor(page, { [listar]: { cuerpo: [RESUMEN] }, [leer]: { cuerpo: ABIERTO }, [cerrar]: estado === "red" ? "red" : { estado, cuerpo: { error: "x" } } });
      await pedirCierre(page);
      await confirmar(page).click();
      await expect(page.getByRole("dialog").getByRole("alert")).toContainText(texto);
      await expect(page.getByRole("textbox", { name: "Solución" })).toHaveValue("Se reinició el servicio.");
      await expect(page.getByRole("button", { name: "Cerrar ticket", exact: true })).toBeVisible();
    });
  }

  for (const [estado, destino] of [[401, /\/acceso\?api=real$/], [403, /\/sin-acceso\?api=real$/]] as const) {
    test(`${estado} al cerrar: se explica y no queda ventana`, async ({ page }) => {
      await servidor(page, { [listar]: { cuerpo: [RESUMEN] }, [leer]: { cuerpo: ABIERTO }, [cerrar]: { estado, cuerpo: { error: "x" } } });
      await pedirCierre(page);
      await confirmar(page).click();
      await expect(page).toHaveURL(destino);
      await expect(page.getByRole("dialog")).toHaveCount(0);
    });
  }
});
