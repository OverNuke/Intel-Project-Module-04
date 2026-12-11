// Cuadro «Tu sesión está por terminar»: avisa antes del cierre por inactividad y deja seguir (v1.4, SessionDialog).
// Seguir conectado es la opción por omisión (botón principal y Esc): cerrar la sesión nunca ocurre por accidente.
import type { Api, Sesion } from "../api/api.ts";
import { boton } from "../components/boton.ts";
import { html } from "../core/html.ts";
import { activarModal } from "../core/modal.ts";
import type { Reloj } from "../core/reloj.ts";
import { fijarSesion } from "../core/sesion.ts";

export interface AvisoDeSesion {
  mostrar(sesion: Sesion): void;
  cerrar(): void;
}

const tiempo = (ms: number): string => {
  const total = Math.max(0, Math.ceil(ms / 1000));
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
};

export function crearAvisoDeSesion(o: { api: Api; reloj: Reloj; raiz: HTMLElement; alCerrarSesion(): void }): AvisoDeSesion {
  let capa: HTMLElement | null = null;
  let desactivar: (() => void) | null = null;
  let cuenta: ReturnType<typeof setInterval> | null = null;

  function cerrar(): void {
    if (cuenta) clearInterval(cuenta);
    cuenta = null;
    desactivar?.();
    desactivar = null;
    capa?.remove();
    capa = null;
  }

  async function seguir(): Promise<void> {
    try {
      fijarSesion(await o.api.renovarSesion());
    } catch {
      // Un 401 ya lo atiende el aviso global (la sesión terminó); otro error deja el cuadro para reintentar.
      return;
    }
    cerrar();
  }

  function mostrar(sesion: Sesion): void {
    if (capa) return;
    const vence = Date.parse(sesion.expiraEn);
    const devolver = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    capa = document.createElement("div");
    capa.className = "dialog-scrim";
    capa.innerHTML = html`<div class="dialog" role="dialog" aria-modal="true" aria-labelledby="aviso-sesion-t" aria-describedby="aviso-sesion-d"><h2 class="t-title sin-margen" id="aviso-sesion-t">Tu sesión está por terminar</h2><p class="sin-margen" id="aviso-sesion-d">Por seguridad, tu sesión se cerrará pronto si no haces nada. Lo que ya enviaste se conserva; lo que no hayas enviado se perderá.</p><p class="t-meta sin-margen">Tiempo restante: <span data-resta aria-hidden="true">${tiempo(vence - o.reloj.ahora())}</span></p><div class="row dialog__acciones">${boton({ variante: "secondary", texto: "Cerrar sesión", extra: { "data-accion": "cerrar-sesion" } })}${boton({ variante: "primary", texto: "Seguir conectado", extra: { "data-accion": "seguir" } })}</div></div>`.valor;
    document.body.append(capa);
    const dialogo = capa.querySelector<HTMLElement>('[role="dialog"]') as HTMLElement;
    desactivar = activarModal({ dialogo, fondo: o.raiz, alCerrar: () => void seguir(), devolverFoco: () => devolver });
    capa.querySelector('[data-accion="seguir"]')?.addEventListener("click", () => void seguir());
    capa.querySelector('[data-accion="cerrar-sesion"]')?.addEventListener("click", () => {
      cerrar();
      o.alCerrarSesion();
    });
    const resta = capa.querySelector<HTMLElement>("[data-resta]");
    cuenta = setInterval(() => {
      if (resta) resta.textContent = tiempo(vence - o.reloj.ahora());
    }, 1000);
  }

  return { mostrar, cerrar };
}
