import { expect, test, type Page } from "@playwright/test";
import { existsSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";

// Criterio de aceptación: los textos son idénticos, carácter por carácter, a los de los tableros.
// Se abre el tablero exportado (file://) y la app al mismo tamaño y se compara TODO el texto renderizado de la
// página: aviso fijo, conversación, campo de mensaje, banda de tareas y ventanas. Se excluyen solo lo que no es texto
// de pantalla: los textos para lector de pantalla (`.sr`), lo que el CSS oculta, el aviso de datos personales del chat
// (`.aviso-datos` y `.compositor__aviso`: textos fuera del canvas, Q-50) y el chip «Datos de ejemplo»
// (no va en la app, Q-03). Los tooltips son atributos (`data-tooltip`) y los cubren las pruebas de flujo.
// El proyecto no instala @types/node: se declara solo lo que se usa.
declare const process: { env: Record<string, string | undefined> };
// Los tableros exportados no viajan en el repo: ARIADNA_TABLEROS apunta a la carpeta que tiene canvas.json y los .dc.html.
// Sin la variable (o sin canvas.json) la prueba se omite con un aviso y el resto de `npm test` no cambia.
const CANVAS = process.env.ARIADNA_TABLEROS ? resolve(process.env.ARIADNA_TABLEROS) : "";
const HAY_TABLEROS = CANVAS !== "" && existsSync(join(CANVAS, "canvas.json"));
const AVISO_SIN_TABLEROS = "Se omite: defina ARIADNA_TABLEROS con la carpeta de los tableros exportados (canvas.json y .dc.html).";
if (!HAY_TABLEROS) console.warn(`[textos-literales.spec.ts] ${AVISO_SIN_TABLEROS}`);
test.skip(!HAY_TABLEROS, AVISO_SIN_TABLEROS);

interface Tablero { file: string; w: number; h: number }
const tableros = new Map<string, Tablero>(
  HAY_TABLEROS
    ? (JSON.parse(readFileSync(join(CANVAS, "canvas.json"), "utf-8")) as { artboards: Tablero[] }).artboards.map((a) => [a.file.replace(".dc.html", ""), a])
    : [],
);

type Preparar = (p: Page) => Promise<void>;
const abrirBorrador: Preparar = async (p) => { await p.getByRole("button", { name: "Abrir borrador" }).click(); await p.getByRole("dialog").waitFor(); };
const rechazar: Preparar = async (p) => { await p.getByRole("button", { name: "Rechazar", exact: true }).click(); await p.getByRole("group", { name: "¿Rechazar esta solicitud?" }).waitFor(); };

interface Caso {
  tablero: string; ruta: string; listo: string; raiz?: string; preparar?: Preparar;
  /** Texto del tablero que la app no repite, con su motivo (siempre una divergencia documentada). */
  sinEnElTablero?: { app: string; motivo: string };
}
const CASOS: Caso[] = [
  ...([
    ["B-Seguimiento", "seguimiento"], ["B-Procesando", "procesando"], ["B-ProcesandoOscuro", "procesando"], ["B-EnRevision", "en-revision"],
    ["B-Aprobada", "aprobada"], ["B-AprobadaCompacto", "aprobada"], ["B-Rechazada", "rechazada"], ["B-Sin24h", "sin-respuesta-24h"],
    ["B-Emergencia", "emergencia"], ["B-EmergenciaCompacto", "emergencia"], ["B-Escalamiento", "escalamiento"], ["B-Critica", "prioridad-critica"],
    ["B-Agotadas", "preguntas-agotadas"], ["B-Persona", "pidio-persona"], ["B-Confidencial", "confidencial"], ["B-FallaModelo", "falla-modelo"],
    ["B-AreaDistinta", "area-distinta"], ["B-FueraAlcance", "fuera-de-alcance"], ["B-Bloqueado", "bloqueado"], ["B-HiloCerrado", "hilo-cerrado"],
  ] as const).map(([tablero, hilo]) => ({ tablero, ruta: `/chat/${hilo}`, listo: "textarea" })),
  // Q-30: este tablero no trae el botón «Volver» que sí tienen los demás tableros del chat.
  { tablero: "A2-Usuario", ruta: "/chat/borrador", listo: "textarea", preparar: abrirBorrador, sinEnElTablero: { app: "Volver ", motivo: "Q-30" } },
  { tablero: "Main", ruta: "/mesa/solicitudes", listo: "tbody tr" },
  { tablero: "A1-Medio", ruta: "/mesa/solicitudes", listo: "tbody tr" },
  { tablero: "A1-Compacto", ruta: "/mesa/solicitudes", listo: ".vista-tarjetas li" },
  { tablero: "A1-Vacia", ruta: "/mesa/solicitudes?escenario=vacia", listo: "text=No hay solicitudes por aprobar." },
  { tablero: "A1-Cargando", ruta: "/mesa/solicitudes?escenario=lento", listo: "role=status" },
  { tablero: "A1-Error", ruta: "/mesa/solicitudes?escenario=error", listo: "role=alert" },
  { tablero: "A2-Detalle", ruta: "/mesa/solicitudes/PROV-0039", listo: "role=dialog" },
  { tablero: "A2-Rechazar", ruta: "/mesa/solicitudes/PROV-0039", listo: "role=dialog", preparar: rechazar },
  { tablero: "A2-Compacto", ruta: "/mesa/solicitudes/PROV-0039", listo: "role=dialog" },
  // Tableros de varios estados: se comparan con su sección de la galería de componentes (`/dev/galeria`).
  { tablero: "B-Composer", ruta: "/dev/galeria", listo: "[data-componente]", raiz: '[data-componente="campo-de-mensaje"]' },
  { tablero: "A3-Resultados", ruta: "/dev/galeria", listo: "[data-componente]", raiz: '[data-componente="resultado-de-la-decision"]' },
];

/** Texto renderizado de una raíz, nodo a nodo. Se ejecuta en el navegador, sobre el tablero y sobre la app. */
const extraer = (raiz: Element): string => {
  const partes: string[] = [];
  const recorrido = raiz.ownerDocument.createTreeWalker(raiz, NodeFilter.SHOW_TEXT);
  for (let n = recorrido.nextNode(); n; n = recorrido.nextNode()) {
    const padre = n.parentElement;
    if (!padre || padre.closest(".sr, .aviso-datos, .compositor__aviso, style, script, helmet") || !padre.checkVisibility()) continue;
    const texto = (n.textContent ?? "").replace(/\s+/g, " ").trim();
    if (texto && texto !== "Datos de ejemplo") partes.push(texto);
  }
  return partes.join(" ");
};

/** Vacío si los textos son iguales; si no, el contexto de la primera diferencia en ambos. */
function primeraDiferencia(real: string, esperado: string): string {
  let i = 0;
  while (i < real.length && i < esperado.length && real[i] === esperado[i]) i++;
  if (i === real.length && i === esperado.length) return "";
  return `en el carácter ${i}\n  app:      …${real.slice(Math.max(0, i - 40), i + 80)}\n  tablero:  …${esperado.slice(Math.max(0, i - 40), i + 80)}`;
}
// El contador de segundos de la banda de tareas cambia con el tiempo; el tablero muestra «4 s» y «6 s».
const sinContador = (texto: string) => texto.replace(/\b\d+ s\b/g, "N s");

for (const caso of CASOS) {
  test(`${caso.tablero} ↔ ${caso.ruta}`, async ({ browser }) => {
    const t = tableros.get(caso.tablero);
    expect(t, "tablero no encontrado en canvas.json").toBeDefined();
    if (!t) return;
    const contexto = await browser.newContext({ viewport: { width: t.w, height: t.h }, locale: "es-MX", timezoneId: "America/Mexico_City" });
    const tablero = await contexto.newPage();
    await tablero.goto(`file:///${resolve(CANVAS, `${caso.tablero}.dc.html`).split(String.fromCharCode(92)).join("/")}`);
    await tablero.locator(".pg").first().waitFor();
    await tablero.waitForTimeout(800);
    const esperado = await tablero.evaluate(
      (codigo) => (new Function(`return (${codigo})`)() as (r: Element) => string)(document.querySelector(".pg") as Element),
      extraer.toString(),
    );
    expect(esperado.length).toBeGreaterThan(20);

    const app = await contexto.newPage();
    await app.goto(caso.ruta);
    await app.locator(caso.listo).first().waitFor({ state: "attached" });
    await caso.preparar?.(app);
    const real = await app.evaluate(
      ([codigo, selector]) => (new Function(`return (${codigo})`)() as (r: Element) => string)(document.querySelector(selector as string) as Element),
      [extraer.toString(), caso.raiz ?? ".pagina"],
    );
    await contexto.close();
    const sinExtra = caso.sinEnElTablero ? real.replace(caso.sinEnElTablero.app, "") : real;
    expect(primeraDiferencia(sinContador(sinExtra), sinContador(esperado))).toBe("");
  });
}
