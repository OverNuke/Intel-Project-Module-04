import { expect, test, type Page } from "@playwright/test";
import { existsSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";

// Comparación visual con los tableros exportados (criterio de aceptación: coinciden a 1440, 1100, 1024 y 390).
// El tablero se abre desde file:// al tamaño de su artboard (canvas.json) y la app al mismo tamaño.
// Se quita del tablero el chip «Datos de ejemplo» (no va en la app, Q-03). Se cuenta la fracción de píxeles que
// difieren más que un umbral de color; el límite absorbe el suavizado de bordes y la hora de las animaciones.
// El proyecto no instala @types/node: se declara solo lo que se usa.
declare const process: { env: Record<string, string | undefined> };
// Los tableros exportados no viajan en el repo: ARIADNA_TABLEROS apunta a la carpeta que tiene canvas.json y los .dc.html.
// Sin la variable (o sin canvas.json) la prueba se omite con un aviso y el resto de `npm test` no cambia.
const CANVAS = process.env.ARIADNA_TABLEROS ? resolve(process.env.ARIADNA_TABLEROS) : "";
const HAY_TABLEROS = CANVAS !== "" && existsSync(join(CANVAS, "canvas.json"));
const AVISO_SIN_TABLEROS = "Se omite: defina ARIADNA_TABLEROS con la carpeta de los tableros exportados (canvas.json y .dc.html).";
if (!HAY_TABLEROS) console.warn(`[visual.spec.ts] ${AVISO_SIN_TABLEROS}`);
test.skip(!HAY_TABLEROS, AVISO_SIN_TABLEROS);
const MAXIMO_DE_DIFERENCIA = 0.02;

interface Tablero { file: string; w: number; h: number }
const tableros = new Map<string, Tablero>(
  HAY_TABLEROS
    ? (JSON.parse(readFileSync(join(CANVAS, "canvas.json"), "utf-8")) as { artboards: Tablero[] }).artboards.map((a) => [a.file.replace(".dc.html", ""), a])
    : [],
);

type Preparar = (p: Page) => Promise<void>;
const pasivo: Preparar = async () => {};
const rechazar: Preparar = async (p) => { await p.getByRole("button", { name: "Rechazar", exact: true }).click(); await p.getByRole("group", { name: "¿Rechazar esta solicitud?" }).waitFor(); };
const abrirBorrador: Preparar = async (p) => { await p.getByRole("button", { name: "Abrir borrador" }).click(); await p.getByRole("dialog").waitFor(); };

// `recorte`: alto del tramo superior que se compara. En A2-Compacto el tablero deja crecer el diálogo más allá del
// artboard (el pie queda fuera de la vista); la app lo contiene con desplazamiento interno y pie visible.
const CASOS: Array<{ tablero: string; ruta: string; listo: string; preparar?: Preparar; recorte?: number }> = [
  { tablero: "Main", ruta: "/mesa/solicitudes", listo: "tbody tr" },
  { tablero: "A2-Detalle", ruta: "/mesa/solicitudes/PROV-0039", listo: "role=dialog" },
  { tablero: "A1-Vacia", ruta: "/mesa/solicitudes?escenario=vacia", listo: "text=No hay solicitudes por aprobar." },
  { tablero: "A1-Cargando", ruta: "/mesa/solicitudes?escenario=lento", listo: "role=status" },
  { tablero: "A1-Error", ruta: "/mesa/solicitudes?escenario=error", listo: "role=alert" },
  { tablero: "A2-Rechazar", ruta: "/mesa/solicitudes/PROV-0039", listo: "role=dialog", preparar: rechazar },
  { tablero: "A2-Usuario", ruta: "/chat/borrador", listo: "textarea", preparar: abrirBorrador },
  { tablero: "B-ProcesandoOscuro", ruta: "/chat/procesando?modo=oscuro", listo: "textarea" },
  { tablero: "A1-Medio", ruta: "/mesa/solicitudes", listo: "tbody tr" },
  { tablero: "A1-Compacto", ruta: "/mesa/solicitudes", listo: ".vista-tarjetas li" },
  { tablero: "A2-Compacto", ruta: "/mesa/solicitudes/PROV-0039", listo: "role=dialog", recorte: 640 },
  ...([
    ["B-Procesando", "procesando"], ["B-Seguimiento", "seguimiento"], ["B-EnRevision", "en-revision"], ["B-Aprobada", "aprobada"],
    ["B-Rechazada", "rechazada"], ["B-Sin24h", "sin-respuesta-24h"], ["B-Emergencia", "emergencia"], ["B-Escalamiento", "escalamiento"],
    ["B-Critica", "prioridad-critica"], ["B-Agotadas", "preguntas-agotadas"], ["B-Persona", "pidio-persona"], ["B-Confidencial", "confidencial"],
    ["B-FallaModelo", "falla-modelo"], ["B-AreaDistinta", "area-distinta"], ["B-FueraAlcance", "fuera-de-alcance"], ["B-Bloqueado", "bloqueado"],
    ["B-HiloCerrado", "hilo-cerrado"], ["B-EmergenciaCompacto", "emergencia"], ["B-AprobadaCompacto", "aprobada"],
  ] as const).map(([tablero, hilo]) => ({ tablero, ruta: `/chat/${hilo}`, listo: "textarea" })),
];

async function aQuieto(page: Page): Promise<void> {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.evaluate(async () => {
    await document.fonts.ready;
    document.activeElement instanceof HTMLElement && document.activeElement.blur();
  });
  await page.addStyleTag({ content: "*,*::before,*::after{caret-color:transparent!important;animation:none!important;transition:none!important}" });
  await page.waitForTimeout(150);
}

async function fraccionDiferente(page: Page, a: string, b: string): Promise<number> {
  return page.evaluate(async ([x, y]) => {
    const cargar = (src: string) => new Promise<HTMLImageElement>((ok) => { const i = new Image(); i.onload = () => ok(i); i.src = src; });
    const [ia, ib] = await Promise.all([cargar(`data:image/png;base64,${x}`), cargar(`data:image/png;base64,${y}`)]);
    const w = Math.max(ia.width, ib.width), h = Math.max(ia.height, ib.height);
    const datos = (img: HTMLImageElement) => {
      const c = document.createElement("canvas"); c.width = w; c.height = h;
      const g = c.getContext("2d", { willReadFrequently: true }) as CanvasRenderingContext2D;
      g.fillStyle = "#f0f"; g.fillRect(0, 0, w, h); g.drawImage(img, 0, 0);
      return g.getImageData(0, 0, w, h).data;
    };
    const da = datos(ia), db = datos(ib);
    let distintos = 0;
    for (let i = 0; i < da.length; i += 4) {
      const d = Math.max(Math.abs((da[i] ?? 0) - (db[i] ?? 0)), Math.abs((da[i + 1] ?? 0) - (db[i + 1] ?? 0)), Math.abs((da[i + 2] ?? 0) - (db[i + 2] ?? 0)));
      if (d > 40) distintos++;
    }
    return distintos / (w * h);
  }, [a, b] as const);
}

for (const caso of CASOS) {
  const t = tableros.get(caso.tablero);
  test(`${caso.tablero} ↔ ${caso.ruta}`, async ({ browser }) => {
    expect(t).toBeDefined();
    if (!t) return;
    const contexto = await browser.newContext({ viewport: { width: t.w, height: t.h }, locale: "es-MX", timezoneId: "America/Mexico_City" });
    const tablero = await contexto.newPage();
    await tablero.goto(`file:///${resolve(CANVAS, `${caso.tablero}.dc.html`).split(String.fromCharCode(92)).join("/")}`);
    await tablero.waitForTimeout(1200);
    await tablero.evaluate(() => {
      document.querySelectorAll<HTMLElement>(".chip").forEach((el) => { if (el.textContent?.trim() === "Datos de ejemplo") el.style.display = "none"; });
    });
    await aQuieto(tablero);

    const app = await contexto.newPage();
    await app.goto(caso.ruta);
    await app.locator(caso.listo).first().waitFor();
    await caso.preparar?.(app);
    await aQuieto(app);

    const comparador = await contexto.newPage();
    const fraccion = await fraccionDiferente(
      comparador,
      (await tablero.screenshot(caso.recorte ? { clip: { x: 0, y: 0, width: t.w, height: caso.recorte } } : {})).toString("base64"),
      (await app.screenshot(caso.recorte ? { clip: { x: 0, y: 0, width: t.w, height: caso.recorte } } : {})).toString("base64"),
    );
    test.info().annotations.push({ type: "diferencia", description: `${(fraccion * 100).toFixed(2)} %` });
    console.log(`DIFF ${caso.tablero} ${(fraccion * 100).toFixed(2)}%`);
    await contexto.close();
    expect(fraccion).toBeLessThanOrEqual(MAXIMO_DE_DIFERENCIA);
  });
}
