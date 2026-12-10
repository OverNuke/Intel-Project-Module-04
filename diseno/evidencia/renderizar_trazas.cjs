// Convierte en imagen cada página que genera exportar_trazas.py. Salida: diagramas-trazas/<caso>.png
//
//   node diseno/evidencia/renderizar_trazas.cjs <carpeta-con-los-html>
//
// Usa el Edge instalado en el equipo (channel: "msedge"): no hace falta `playwright install`.
const fs = require("fs");
const path = require("path");
const { pathToFileURL } = require("url");
const { chromium } = require(path.join(__dirname, "..", "..", "frontend", "node_modules", "@playwright", "test"));

const origen = process.argv[2];
const destino = path.join(__dirname, "diagramas-trazas");

(async () => {
  if (!origen) throw new Error("falta la carpeta con los .html");
  fs.mkdirSync(destino, { recursive: true });
  const navegador = await chromium.launch({ channel: "msedge" });
  const pagina = await navegador.newPage({ viewport: { width: 1008, height: 200 }, deviceScaleFactor: 1.5 });
  for (const archivo of fs.readdirSync(origen).filter((a) => a.endsWith(".html"))) {
    await pagina.goto(pathToFileURL(path.resolve(origen, archivo)).href);
    const salida = path.join(destino, archivo.replace(".html", ".png"));
    await pagina.screenshot({ path: salida, fullPage: true });
    console.log(path.basename(salida));
  }
  await navegador.close();
})();
