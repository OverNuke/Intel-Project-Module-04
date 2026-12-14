// Manual fallback form (`/formulario/:hilo`, SDD 015): used when the model is unavailable.
// There is no priority, impact or urgency field: TI sets them when deciding. The server validates everything;
// this screen only paints the catalog it returns and points at the fields it rejects.
import type { Api } from "../api/api.ts";
import { ErrorDeApi, ErrorDeFormulario } from "../api/api.ts";
import { alerta } from "../components/alerta.ts";
import { html, type Seguro } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import { navegar, type PantallaMontada, type Parametros } from "../core/router.ts";
import type { CatalogoDeFormulario } from "../domain/index.ts";

/** Fields long enough to deserve several lines. */
const DE_VARIAS_LINEAS = new Set(["que_ocurre", "ya_intentado"]);

interface Campo {
  nombre: string;
  etiqueta: string;
  largo: number;
  obligatorio: boolean;
}

const conMayuscula = (t: string): string => t.charAt(0).toUpperCase() + t.slice(1);

export function montarFormulario(contenedor: HTMLElement, params: Parametros, api: Api): PantallaMontada {
  const origen = params.hilo ?? "";
  let catalogo: CatalogoDeFormulario | null = null;
  let elegida = "";
  const valores: Record<string, string> = {};
  let marcados = new Set<string>();
  let problema = "";
  let enviando = false;
  let vivo = true;

  contenedor.innerHTML = html`<div class="pagina"><main class="fondo"><header class="cabecera cabecera--chat cabecera--formulario"><a class="btn btn-ghost" href="/chat/${origen}">${icono("arrow-left")}Volver al chat</a><h1 class="t-title sin-margen" id="formulario-t" tabindex="-1">Llenar la solicitud</h1></header><div class="columna-chat"><div class="formulario-intro"><p class="sin-margen">Ariadna no está disponible. La mesa de TI revisa tu solicitud antes de registrarla y fija su prioridad.</p><p class="note sin-margen">${icono("eye-off", "16")}No escribas nombres, correos, contraseñas ni otros datos personales.</p></div><div data-region="formulario"></div></div></main></div>`.valor;
  const region = contenedor.querySelector<HTMLElement>('[data-region="formulario"]')!;
  contenedor.querySelector<HTMLElement>("#formulario-t")?.focus();

  const categoria = () => catalogo?.categorias[Number(elegida || -1)];

  function campos(): Campo[] {
    const c = categoria();
    if (!catalogo || !c) return [];
    const propios = c.campos.map((p) => ({ ...p, largo: catalogo!.largoDeCampo, obligatorio: true }));
    const generales = catalogo.generales.map((g) => ({ ...g, obligatorio: c.requeridos.includes(g.nombre) }));
    // The long answers go first and share a row on wide screens: the problem, then the details of the category.
    const larga = (x: Campo) => DE_VARIAS_LINEAS.has(x.nombre);
    return [...generales.filter(larga), ...propios, ...generales.filter((x) => !larga(x))];
  }

  function control(c: Campo): Seguro {
    const id = `f-${c.nombre}`;
    const mal = marcados.has(c.nombre);
    const atributosComunes = html`class="input" id="${id}" name="${c.nombre}" maxlength="${c.largo}"${c.obligatorio ? html` aria-required="true"` : ""}${mal ? html` aria-invalid="true" aria-describedby="${id}-err"` : ""}`;
    const entrada = DE_VARIAS_LINEAS.has(c.nombre)
      ? html`<textarea ${atributosComunes} rows="3">${valores[c.nombre] ?? ""}</textarea>`
      : html`<input ${atributosComunes} type="text" autocomplete="off" value="${valores[c.nombre] ?? ""}">`;
    return html`<div class="field"><div class="field-head"><label class="field-label" for="${id}">${conMayuscula(c.etiqueta)}${c.obligatorio ? "" : " (opcional)"}</label></div>${entrada}${mal ? html`<p class="field-msg is-error" id="${id}-err">${icono("circle-alert", "16")}Falta este dato.</p>` : ""}</div>`;
  }

  function pintar(): void {
    if (!catalogo) return;
    const opciones = catalogo.categorias.map((c, i) => html`<option value="${i}"${String(i) === elegida ? html` selected` : ""}>${c.categoria} · ${c.subcategoria}</option>`);
    region.innerHTML = html`<form class="acc-form formulario-manual" novalidate>${problema ? alerta({ tono: "error", icono: "octagon-alert", titulo: problema, role: "alert" }) : ""}<div class="field campo-ancho"><div class="field-head"><label class="field-label" for="f-categoria">Categoría</label></div><select class="input" id="f-categoria" aria-required="true"><option value="">Elige una categoría</option>${opciones}</select></div>${campos().map(control)}<button type="submit" class="btn btn-primary"${enviando ? html` aria-busy="true"` : ""}>${icono("send")}Enviar solicitud</button></form>`.valor;
  }

  async function enviar(): Promise<void> {
    const c = categoria();
    if (enviando) return;
    marcados = new Set();
    problema = c ? "" : "Elige una categoría.";
    if (!c) {
      pintar();
      return region.querySelector<HTMLElement>("#f-categoria")?.focus();
    }
    enviando = true;
    pintar();
    const visibles = campos().map((x) => x.nombre);
    // Only what is on screen travels: values typed for a previously chosen category stay behind.
    const envio = Object.fromEntries(visibles.filter((n) => valores[n]?.trim()).map((n) => [n, valores[n]!]));
    try {
      const hilo = await api.enviarFormulario(origen, { categoria: c.categoria, subcategoria: c.subcategoria, valores: envio });
      if (vivo) navegar(`/chat/${hilo.id}`);
      return;
    } catch (e) {
      if (!vivo || !(e instanceof ErrorDeApi)) return;
      enviando = false;
      if (e instanceof ErrorDeFormulario) marcados = new Set(e.campos.filter((n) => visibles.includes(n)));
      if (marcados.size) problema = "Completa los campos marcados.";
      else if (e.codigoServidor === "formulario_no_disponible" || e.codigoServidor === "no_existe") problema = "El formulario ya no está disponible para esta conversación. Vuelve al chat.";
      else problema = "No pudimos enviar tu solicitud. Inténtalo de nuevo.";
    }
    pintar();
    const primero = visibles.find((n) => marcados.has(n));
    region.querySelector<HTMLElement>(primero ? `#f-${primero}` : 'button[type="submit"]')?.focus();
  }

  const alEscribir = (e: Event) => {
    const campo = e.target as HTMLInputElement;
    if (campo.name) valores[campo.name] = campo.value;
  };
  const alCambiar = (e: Event) => {
    const lista = e.target as HTMLSelectElement;
    if (lista.id !== "f-categoria") return;
    elegida = lista.value;
    marcados = new Set();
    problema = "";
    pintar();
    region.querySelector<HTMLElement>("#f-categoria")?.focus();
  };
  const alEnviar = (e: Event) => {
    e.preventDefault();
    void enviar();
  };
  const alHacerClic = (e: Event) => {
    if ((e.target as HTMLElement).closest('[data-accion="reintentar"]')) void cargar();
  };
  region.addEventListener("input", alEscribir);
  region.addEventListener("change", alCambiar);
  region.addEventListener("submit", alEnviar);
  region.addEventListener("click", alHacerClic);

  async function cargar(): Promise<void> {
    region.innerHTML = html`<p class="t-meta sin-margen" role="status">Cargando el formulario…</p>`.valor;
    try {
      const c = await api.leerCatalogo();
      if (!vivo) return;
      catalogo = c;
      pintar();
    } catch {
      if (!vivo) return;
      region.innerHTML = alerta({
        tono: "error", icono: "octagon-alert", titulo: "No pudimos cargar el formulario.", detalle: "Revisa tu conexión e inténtalo de nuevo.", role: "alert",
        accion: html`<button type="button" class="btn btn-primary" data-accion="reintentar">${icono("rotate-cw")}Reintentar</button>`,
      }).valor;
    }
  }
  void cargar();

  return {
    desmontar() {
      vivo = false;
      region.removeEventListener("input", alEscribir);
      region.removeEventListener("change", alCambiar);
      region.removeEventListener("submit", alEnviar);
      region.removeEventListener("click", alHacerClic);
    },
  };
}
