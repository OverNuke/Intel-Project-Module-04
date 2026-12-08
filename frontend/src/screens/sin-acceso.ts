// «Sin acceso»: la tarjeta de estado nombra la sección y el rol que la necesita, y da una sola salida.
import type { Rol } from "../api/api.ts";
import { html } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import { NOMBRE_DE_ROL } from "../core/sesion.ts";
import type { PantallaMontada } from "../core/router.ts";

export interface DatosSinAcceso {
  /** Sección a la que se intentó entrar, con el nombre que ve la persona. Sin ella, el mensaje es general. */
  seccion?: string;
  /** Rol que sí la ve. */
  rolNecesario?: Rol;
}

export function montarSinAcceso(contenedor: HTMLElement, datos: DatosSinAcceso = {}): PantallaMontada {
  const motivo =
    datos.seccion && datos.rolNecesario
      ? `${datos.seccion} es solo para ${NOMBRE_DE_ROL[datos.rolNecesario]}.`
      : "Tu cuenta no tiene acceso a esta sección.";
  contenedor.innerHTML = html`<div class="pagina"><main class="fondo estado-centro"><div class="state-card"><span class="estado-icono" aria-hidden="true">${icono("lock", "24")}</span><h1 class="t-title sin-margen" id="sin-acceso-t" tabindex="-1">Sin acceso</h1><p class="sin-margen">${motivo}</p><div class="row"><a class="btn btn-primary" href="/inicio">${icono("house")}Ir a tu sección</a><button type="button" class="btn btn-secondary" data-accion="cambiar-cuenta">Cambiar de cuenta</button></div></div></main></div>`.valor;
  const titulo = contenedor.querySelector<HTMLElement>("#sin-acceso-t");
  titulo?.focus();
  contenedor.querySelector('[data-accion="cambiar-cuenta"]')?.addEventListener("click", () => {
    // Misma salida que «Cerrar sesión»: el menú de perfil la tiene al alcance.
    document.querySelector<HTMLElement>('[data-accion="cerrar-sesion"]')?.click();
  });
  return { desmontar: () => undefined };
}
