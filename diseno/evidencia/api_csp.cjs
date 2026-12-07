// Parte del navegador de `api_csp.py`: abre las paginas y cuenta violaciones de la CSP y errores.
// Usa el Playwright que ya trae frontend/. CHROMIUM_EXE (opcional) apunta a un navegador ya instalado.
const path = require("path");
const { chromium } = require(path.resolve(__dirname, "../../frontend/node_modules/playwright"));

(async () => {
  const base = process.argv[2];
  const ejecutable = process.env.CHROMIUM_EXE;
  const navegador = await chromium.launch(ejecutable ? { executablePath: ejecutable } : {});
  const contexto = await navegador.newContext({
    httpCredentials: { username: process.env.U, password: process.env.P },
  });
  await contexto.addInitScript(() => {
    window.__csp = [];
    document.addEventListener("securitypolicyviolation", (e) => window.__csp.push(`${e.violatedDirective} ${e.blockedURI}`));
  });
  let fallos = 0;
  for (const ruta of ["/", "/chat/nuevo", "/mesa/solicitudes"]) {
    const pagina = await contexto.newPage();
    const errores = [];
    pagina.on("console", (m) => m.type() === "error" && errores.push(m.text()));
    pagina.on("pageerror", (e) => errores.push(String(e)));
    const respuesta = await pagina.goto(base + ruta);
    await pagina.waitForTimeout(2500);
    const texto = (await pagina.innerText("body")).replace(/\s+/g, " ").trim();
    const violaciones = await pagina.evaluate(() => window.__csp);
    const fuentes = await pagina.evaluate(async () => {
      await document.fonts.ready;
      return [...document.fonts].filter((f) => f.status === "loaded").length;
    });
    console.log(
      `${ruta}: HTTP ${respuesta.status()} · texto ${texto.length} caracteres · fuentes cargadas ${fuentes}` +
        ` · violaciones CSP ${violaciones.length} · errores ${errores.length}`,
    );
    for (const v of violaciones) console.log(`  CSP: ${v}`);
    for (const e of errores) console.log(`  error: ${e.slice(0, 200)}`);
    if (violaciones.length || errores.length || texto.length < 40) fallos++;
    await pagina.close();
  }
  await navegador.close();
  process.exit(fallos ? 1 : 0);
})();
