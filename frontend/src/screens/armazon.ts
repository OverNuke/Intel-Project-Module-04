// Armazón de las pantallas con sesión: riel de secciones, barra superior con el menú de perfil, y debajo la
// pantalla. Las pantallas ya hechas (mesa, chat) se montan dentro sin cambiar.
import type { Api, Sesion } from "../api/api.ts";
import { html, type Seguro } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import { navegar, type PantallaMontada, type Parametros } from "../core/router.ts";
import { seccionesDe, type Seccion } from "../core/secciones.ts";
import { fijarSesion, iniciales, NOMBRE_DE_ROL } from "../core/sesion.ts";

function riel(secciones: readonly Seccion[], actual: string): Seguro {
  return html`<nav class="rail" aria-label="Secciones">${secciones.map(
    (s) => html`<a class="rail-btn" href="${s.ruta}" data-tooltip="${s.etiqueta}" data-tip="right"${s.clave === actual ? html` aria-current="page"` : ""}>${icono(s.icono)}<span class="rail-label">${s.etiqueta}</span></a>`,
  )}</nav>`;
}

function barra(sesion: Sesion): Seguro {
  const pastillaRol = sesion.rol === "usuario" ? "" : html`<span class="pill tone-neutral">${NOMBRE_DE_ROL[sesion.rol]}</span>`;
  return html`<header class="topbar"><div class="marca-barra"><span class="wordmark">Ariadna</span></div><div class="menu-wrap" data-perfil><button type="button" class="profile" id="perfil-boton" aria-haspopup="menu" aria-expanded="false" aria-controls="perfil-menu"><span class="avatar" aria-hidden="true">${iniciales(sesion.nombre)}</span><span class="t-strong">${sesion.nombre}</span>${pastillaRol}${icono("chevron-down", "16")}</button><div class="menu" role="menu" id="perfil-menu" aria-labelledby="perfil-boton" hidden><p class="t-meta menu-meta">${sesion.correo}</p><button type="button" role="menuitem" class="menu-item" data-accion="cerrar-sesion">${icono("log-out")}Cerrar sesión</button></div></div></header>`;
}

export interface OpcionesArmazon {
  api: Api;
  sesion: Sesion;
  /** Clave de la sección que se marca con `aria-current`. */
  seccion: string;
  montar(contenedor: HTMLElement, params: Parametros): PantallaMontada | Promise<PantallaMontada>;
}

/** Pinta el armazón en `contenedor`, monta la pantalla en su hueco y conecta el menú de perfil. */
export async function montarEnArmazon(contenedor: HTMLElement, params: Parametros, o: OpcionesArmazon): Promise<PantallaMontada> {
  contenedor.innerHTML = html`<div class="app app--labeled">${riel(seccionesDe(o.sesion.rol), o.seccion)}${barra(o.sesion)}<div class="contenido" data-contenido></div></div>`.valor;
  const hueco = contenedor.querySelector<HTMLElement>("[data-contenido]") as HTMLElement;
  const envoltorio = contenedor.querySelector<HTMLElement>("[data-perfil]") as HTMLElement;
  const boton = envoltorio.querySelector<HTMLButtonElement>("#perfil-boton") as HTMLButtonElement;
  const menu = envoltorio.querySelector<HTMLElement>("#perfil-menu") as HTMLElement;

  const estaAbierto = (): boolean => !menu.hasAttribute("hidden");
  const abrirMenu = (abierto: boolean): void => {
    menu.toggleAttribute("hidden", !abierto);
    boton.setAttribute("aria-expanded", String(abierto));
  };
  boton.addEventListener("click", () => {
    abrirMenu(!estaAbierto());
    if (estaAbierto()) envoltorio.querySelector<HTMLElement>('[role="menuitem"]')?.focus();
  });
  envoltorio.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && estaAbierto()) {
      e.preventDefault();
      abrirMenu(false);
      boton.focus();
    }
  });
  envoltorio.addEventListener("focusout", (e) => {
    if (estaAbierto() && !envoltorio.contains(e.relatedTarget as Node | null)) abrirMenu(false);
  });
  envoltorio.querySelector('[data-accion="cerrar-sesion"]')?.addEventListener("click", () => {
    void (async () => {
      try {
        await o.api.cerrarSesion();
      } catch {
        // Si la API no respondió igual se sale de aquí: la cookie vence sola por inactividad (SDD 007).
      }
      fijarSesion(null);
      navegar("/sesion-cerrada");
    })();
  });
  const pantalla = await o.montar(hueco, params);
  return {
    ...(pantalla.actualizar ? { actualizar: (p: Parametros) => pantalla.actualizar?.(p) } : {}),
    desmontar: () => pantalla.desmontar(),
  };
}
