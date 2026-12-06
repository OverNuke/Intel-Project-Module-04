import { expect, test } from "@playwright/test";
import { readFileSync } from "node:fs";
import { join } from "node:path";

// Criterio de aceptación: los textos del chat son idénticos, carácter por carácter, a los de los tableros.
// Se compara el texto de lo que cambia con la situación (aviso fijo + conversación) del tablero exportado
// con el de la app. Los textos de apoyo (placeholders, tooltips) los cubren las pruebas de flujo.
const CANVAS = join("..", "banco-contexto", "Ariadna-Aprobación-mesa-y-estados-chat-project");

const PARES: Array<[tablero: string, hilo: string]> = [
  ["B-Seguimiento", "seguimiento"],
  ["B-Procesando", "procesando"],
  ["B-EnRevision", "en-revision"],
  ["B-Aprobada", "aprobada"],
  ["B-AprobadaCompacto", "aprobada"],
  ["B-Rechazada", "rechazada"],
  ["B-Sin24h", "sin-respuesta-24h"],
  ["B-Emergencia", "emergencia"],
  ["B-EmergenciaCompacto", "emergencia"],
  ["B-Escalamiento", "escalamiento"],
  ["B-Critica", "prioridad-critica"],
  ["B-Agotadas", "preguntas-agotadas"],
  ["B-Persona", "pidio-persona"],
  ["B-Confidencial", "confidencial"],
  ["B-FallaModelo", "falla-modelo"],
  ["B-AreaDistinta", "area-distinta"],
  ["B-FueraAlcance", "fuera-de-alcance"],
  ["B-Bloqueado", "bloqueado"],
  ["B-HiloCerrado", "hilo-cerrado"],
  ["A2-Usuario", "borrador"],
];

/** Extrae el HTML de las secciones `role="alert"` e `id="hilo"` del tablero. */
function regiones(fuente: string): string {
  const salida: string[] = [];
  for (const inicio of ['<section role="alert"', '<section id="hilo"']) {
    const i = fuente.indexOf(inicio);
    if (i < 0) continue;
    salida.push(fuente.slice(i, fuente.indexOf("</section>", i) + "</section>".length));
  }
  return salida.join("");
}

for (const [tablero, hilo] of PARES) {
  test(`${tablero} ↔ /chat/${hilo}`, async ({ page }) => {
    // Cada nodo de texto se compara completo; solo se recortan sus bordes, porque el HTML exportado
    // trae saltos de línea de formato entre bloques que no son texto visible.
    const esperado = await page.evaluate((html) => {
      const plantilla = document.createElement("div");
      plantilla.innerHTML = html;
      const nodos: string[] = [];
      const recorrer = document.createTreeWalker(plantilla, NodeFilter.SHOW_TEXT);
      for (let n = recorrer.nextNode(); n; n = recorrer.nextNode()) {
        const texto = (n.textContent ?? "").replace(/\s+/g, " ").trim();
        if (texto) nodos.push(texto);
      }
      return nodos;
    }, regiones(readFileSync(join(CANVAS, `${tablero}.dc.html`), "utf-8")));
    expect(esperado.join("").length).toBeGreaterThan(20);

    await page.goto(`/chat/${hilo}`);
    await page.locator("textarea").first().waitFor();
    const real = await page.evaluate(() => {
      const nodos: string[] = [];
      for (const raiz of document.querySelectorAll('section[role="alert"], #hilo')) {
        const recorrer = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT);
        for (let n = recorrer.nextNode(); n; n = recorrer.nextNode()) {
          const texto = (n.textContent ?? "").replace(/\s+/g, " ").trim();
          if (texto) nodos.push(texto);
        }
      }
      return nodos;
    });
    expect(real).toEqual(esperado);
  });
}
