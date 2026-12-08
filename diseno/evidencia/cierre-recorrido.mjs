// Como repetirlo (desde la raiz del repo, con `npm run build` hecho en frontend/):
//   1. Exporta ARIADNA_CLAVE_USUARIO, ARIADNA_CLAVE_TI, ARIADNA_CLAVE_SUPERVISOR (desechables) y ARIADNA_AGENTES=simulados.
//   2. En backend/: uv run python ../diseno/evidencia/cierre-recorrido-servidor.py <carpeta-temporal>   (puerto 8099)
//   3. node diseno/evidencia/cierre-recorrido.mjs <ruta-absoluta>/frontend <carpeta-para-capturas>
// Recorrido con navegador real contra el servidor real (agentes simulados). Datos sinteticos.
import { createRequire } from "node:module";
const require = createRequire(process.argv[2] + "/package.json");
const { chromium } = require("@playwright/test");
const SALIDA = process.argv[3];
const URL_BASE = "http://localhost:8099";
const anotar = (paso) => console.log("OK  " + paso);

const navegador = await chromium.launch({ channel: "chrome" });
async function entrar(correo, clave) {
  const contexto = await navegador.newContext({ locale: "es-MX", viewport: { width: 1280, height: 900 } });
  const p = await contexto.newPage();
  p.setDefaultTimeout(15000);
  await p.goto(URL_BASE + "/acceso");
  await p.getByLabel("Correo institucional").fill(correo);
  await p.getByLabel("Contraseña", { exact: true }).fill(clave);
  await p.getByRole("button", { name: "Iniciar sesión" }).click();
  await p.waitForURL(/\/inicio/);
  return p;
}
function exigir(condicion, texto) { if (!condicion) throw new Error("FALLA: " + texto); anotar(texto); }

try {
  const ana = await entrar("ana.ruiz@alfa.example", process.env.ARIADNA_CLAVE_USUARIO);
  await ana.getByRole("link", { name: "Nuevo ticket" }).click();
  await ana.getByLabel("Mensaje", { exact: true }).fill("No puedo conectarme a la VPN desde casa desde esta mañana.");
  await ana.getByLabel("Mensaje", { exact: true }).press("Enter");
  await ana.getByText(/PROV-\d{4}/).first().waitFor();
  anotar("el usuario envia su solicitud y recibe una referencia provisional");

  const luis = await entrar("luis.herrera@alfa.example", process.env.ARIADNA_CLAVE_TI);
  await luis.goto(URL_BASE + "/ti");
  await luis.getByText("Todavía no hay tickets registrados.").waitFor();
  anotar("antes de aprobar no hay ningun ticket (BR-11)");
  await luis.goto(URL_BASE + "/mesa/solicitudes");
  await luis.locator("tbody tr [data-abrir]").first().click();
  await luis.getByRole("button", { name: "Aprobar" }).click();
  await luis.getByRole("heading", { name: "Solicitud aprobada" }).waitFor();
  anotar("TI aprueba el borrador");

  await luis.goto(URL_BASE + "/ti");
  await luis.getByRole("link", { name: /^ALFA-TI-/ }).click();
  const folio = (await luis.url().split("/ti/")[1]).split("?")[0];
  const dialogo = luis.getByRole("dialog");
  await dialogo.getByRole("textbox", { name: "Solución" }).fill("Se renovó el perfil de VPN. Avisé a prueba.sintetica@alfa.example del cambio.");
  await dialogo.getByRole("button", { name: "Cerrar ticket", exact: true }).scrollIntoViewIfNeeded();
  const caja = await dialogo.getByRole("button", { name: "Cerrar ticket", exact: true }).boundingBox();
  await luis.mouse.click(caja.x + caja.width / 2, caja.y + caja.height / 2);
  await luis.waitForTimeout(150);
  await luis.mouse.click(caja.x + caja.width / 2, caja.y + caja.height / 2);
  await luis.waitForTimeout(700);
  const abierto = await luis.evaluate(async (f) => (await (await fetch(`/api/mesa/tickets/${f}`)).json()).estado, folio);
  exigir(abierto === "nuevo", "un doble clic en «Cerrar ticket» no cierra: solo pide confirmacion");
  await dialogo.getByRole("button", { name: "Confirmar cierre" }).waitFor();
  await luis.screenshot({ path: SALIDA + "/1-confirmar.png" });
  await dialogo.getByRole("button", { name: "Confirmar cierre" }).click();
  await dialogo.getByText(`Ticket ${folio} cerrado.`).waitFor();
  await luis.screenshot({ path: SALIDA + "/2-cerrado.png" });
  const texto = await dialogo.innerText();
  exigir(!texto.includes("prueba.sintetica") && texto.includes("CORREO"), `TI cierra ${folio} y el correo escrito sale como marca`);

  await luis.reload();
  await luis.getByRole("dialog").getByText("El cierre es definitivo").waitFor();
  exigir((await luis.getByRole("button", { name: "Cerrar ticket", exact: true }).count()) === 0, "tras recargar sigue cerrado y no se puede volver a cerrar");
  const segundo = await luis.evaluate(async (f) => {
    const r = await fetch(`/api/mesa/tickets/${f}/cerrar`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ solucion: "Otra solución distinta" }) });
    return [r.status, await r.text()];
  }, folio);
  exigir(segundo[0] === 409 && segundo[1].includes("ya_cerrado"), "un segundo cierre por la API responde 409 ya_cerrado");

  await ana.goto(URL_BASE + "/tickets");
  await ana.getByText("Ticket cerrado").waitFor();
  await ana.screenshot({ path: SALIDA + "/3-mis-tickets.png" });
  await ana.getByRole("link", { name: /./ }).filter({ hasText: /VPN/ }).first().click();
  await ana.getByText("TI atendió tu solicitud y cerró el ticket.").waitFor();
  await ana.screenshot({ path: SALIDA + "/4-detalle-usuario.png" });
  const deAna = await ana.getByRole("main").innerText();
  exigir(deAna.includes("Se renovó el perfil de VPN") && !deAna.includes("prueba.sintetica"), "quien pidio el ticket ve el cierre y la solucion enmascarada");

  const prohibido = await ana.evaluate(async () => (await fetch("/api/mesa/tickets")).status);
  exigir(prohibido === 403, "el usuario no puede listar los tickets de la mesa (403)");
} finally {
  await navegador.close();
}
