// Enrutado en el cliente (History API), un módulo por pantalla. Sin librerías.
import { fijarTitulo } from "./titulo.ts";

export type Parametros = Record<string, string>;

export interface PantallaMontada {
  /** Se llama si cambia la ruta pero sigue la misma pantalla (p. ej. de la lista al detalle del borrador). */
  actualizar?(params: Parametros): void;
  desmontar(): void;
}

export interface Ruta {
  /** Patrón con `:parametros`, p. ej. `/mesa/solicitudes/:id`. */
  patron: string;
  /** Rutas con la misma clave comparten pantalla y no se vuelven a montar al pasar de una a otra. */
  clave: string;
  montar(contenedor: HTMLElement, params: Parametros): PantallaMontada | Promise<PantallaMontada>;
  /** Título de la pestaña sin el sufijo «· Ariadna». Sin él se usa el de la portada (index.html). */
  titulo?: string | ((params: Parametros) => string);
}

const ESTADO_HISTORIAL = "ariadna";

function compilar(patron: string): { re: RegExp; nombres: string[] } {
  const nombres: string[] = [];
  const fuente = patron.replace(/:([a-zA-Z]+)/g, (_t, nombre: string) => {
    nombres.push(nombre);
    return "([^/]+)";
  });
  return { re: new RegExp(`^${fuente}/?$`), nombres };
}

export function coincidir(rutas: readonly Ruta[], ruta: string): { ruta: Ruta; params: Parametros } | null {
  for (const r of rutas) {
    const { re, nombres } = compilar(r.patron);
    const m = re.exec(ruta);
    if (m) {
      const params: Parametros = {};
      nombres.forEach((n, i) => {
        params[n] = decodeURIComponent(m[i + 1] ?? "");
      });
      return { ruta: r, params };
    }
  }
  return null;
}

let rutasActuales: readonly Ruta[] = [];
let rutaNoEncontrada: Ruta | null = null;
let contenedorActual: HTMLElement | null = null;
let montada: { clave: string; pantalla: PantallaMontada } | null = null;
let version = 0;
let tituloBase = "";

function aplicarTitulo(ruta: Ruta, params: Parametros): void {
  const titulo = typeof ruta.titulo === "function" ? ruta.titulo(params) : ruta.titulo;
  if (titulo === undefined) document.title = tituloBase;
  else fijarTitulo(titulo);
}

/** Navega sin recargar. Conserva `?escenario=` y `?modo=` para que sigan valiendo al cambiar de pantalla. */
export function navegar(ruta: string, opciones: { reemplazar?: boolean } = {}): void {
  const destino = `${ruta}${location.search}`;
  const estado = { [ESTADO_HISTORIAL]: true, indice: (history.state?.indice ?? 0) + (opciones.reemplazar ? 0 : 1) };
  if (opciones.reemplazar) history.replaceState(estado, "", destino);
  else history.pushState(estado, "", destino);
  void resolver();
}

/** `true` si hay una entrada anterior dentro de la app (para que «cerrar» pueda volver sin salir del sitio). */
export function hayHistorialInterno(): boolean {
  return (history.state?.indice ?? 0) > 0;
}

export function volver(): void {
  history.back();
}

async function resolver(): Promise<void> {
  if (!contenedorActual) return;
  const miVersion = ++version;
  const encontrada = coincidir(rutasActuales, location.pathname) ?? (rutaNoEncontrada ? { ruta: rutaNoEncontrada, params: {} } : null);
  if (!encontrada) {
    montada?.pantalla.desmontar();
    montada = null;
    contenedorActual.replaceChildren();
    return;
  }
  const { ruta, params } = encontrada;
  if (montada && montada.clave === ruta.clave && montada.pantalla.actualizar) {
    aplicarTitulo(ruta, params);
    montada.pantalla.actualizar(params);
    return;
  }
  montada?.pantalla.desmontar();
  montada = null;
  contenedorActual.replaceChildren();
  aplicarTitulo(ruta, params);
  const pantalla = await ruta.montar(contenedorActual, params);
  if (miVersion !== version) {
    pantalla.desmontar();
    return;
  }
  montada = { clave: ruta.clave, pantalla };
}

/** Una pantalla con datos descubre que lo pedido no existe (p. ej. el ticket de otra cuenta): muestra el 404. */
export async function mostrarNoEncontrada(): Promise<void> {
  if (!contenedorActual || !rutaNoEncontrada) return;
  const miVersion = ++version;
  montada?.pantalla.desmontar();
  montada = null;
  contenedorActual.replaceChildren();
  const pantalla = await rutaNoEncontrada.montar(contenedorActual, {});
  if (miVersion !== version) {
    pantalla.desmontar();
    return;
  }
  montada = { clave: rutaNoEncontrada.clave, pantalla };
}

/** `noEncontrada` se monta cuando ninguna ruta coincide (la pantalla 404). Sin ella, la página queda vacía. */
/** Un clic en un enlace interno (`href="/..."`) navega sin recargar; Ctrl, Mayús, clic central y `target` no se tocan. */
export function instalarEnlaces(): void {
  document.addEventListener("click", (e) => {
    if (e.defaultPrevented || e.button !== 0 || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    const enlace = (e.target as Element | null)?.closest<HTMLAnchorElement>("a[href]");
    const destino = enlace?.getAttribute("href") ?? "";
    if (!enlace || enlace.target || enlace.hasAttribute("download") || !destino.startsWith("/") || destino.startsWith("//")) return;
    e.preventDefault();
    navegar(destino);
  });
}

export function iniciarRouter(contenedor: HTMLElement, rutas: readonly Ruta[], noEncontrada?: Ruta): void {
  contenedorActual = contenedor;
  tituloBase = document.title;
  rutasActuales = rutas;
  rutaNoEncontrada = noEncontrada ?? null;
  if (history.state?.[ESTADO_HISTORIAL] !== true) history.replaceState({ [ESTADO_HISTORIAL]: true, indice: 0 }, "", location.href);
  window.addEventListener("popstate", () => void resolver());
  void resolver();
}
