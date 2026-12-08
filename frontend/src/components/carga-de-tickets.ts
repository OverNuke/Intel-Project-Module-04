// Cargar `GET /api/hilos` y contar sus tres desenlaces (cargando, error, con o sin solicitudes) para las pantallas
// del Usuario. Si la API responde 401 o 403 no se pinta un error: el cliente ya está yendo a «Inicia sesión» o a
// «Sin acceso» (ver `main.ts`).
import type { Api, SolicitudPropia } from "../api/api.ts";
import { ErrorDeAcceso } from "../api/api.ts";
import { html, type Seguro } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import { alerta } from "./alerta.ts";
import { boton } from "./boton.ts";
import { estadoVacio } from "./estado-vacio.ts";

export type CargaDeTickets = { tipo: "cargando" } | { tipo: "error" } | { tipo: "ok"; lista: SolicitudPropia[] };

export interface TextosDeCarga {
  cargando: string;
  error: string;
  vacio: string;
}
export const TEXTOS_DE_LISTA: TextosDeCarga = {
  cargando: "Cargando tus tickets…",
  error: "No pudimos cargar tus tickets.",
  vacio: "Aún no tienes tickets. Empieza con «Nuevo ticket».",
};

/** Lo que va en lugar de la lista: la espera, el error con «Reintentar», el vacío, o la lista que pinta `ok`. */
export function cuerpoDeCarga(carga: CargaDeTickets, textos: TextosDeCarga, ok: (lista: SolicitudPropia[]) => Seguro): Seguro {
  switch (carga.tipo) {
    case "cargando":
      return html`<p class="note sin-margen" role="status">${icono("rotate-cw", "16")}${textos.cargando}</p>`;
    case "error":
      return alerta({
        tono: "error", icono: "octagon-alert", titulo: textos.error, detalle: "Revisa tu conexión e inténtalo de nuevo.", role: "alert",
        accion: boton({ variante: "primary", texto: "Reintentar", icono: "rotate-cw", extra: { "data-accion": "reintentar" } }),
      });
    case "ok":
      return carga.lista.length === 0 ? estadoVacio("ticket", textos.vacio) : ok(carga.lista);
  }
}

export interface Cargador {
  cargar(): Promise<void>;
  apagar(): void;
}

export function cargadorDeTickets(api: Api, alCambiar: (carga: CargaDeTickets) => void): Cargador {
  let vivo = true;
  return {
    async cargar() {
      alCambiar({ tipo: "cargando" });
      try {
        const lista = await api.listarMisSolicitudes();
        if (vivo) alCambiar({ tipo: "ok", lista });
      } catch (e) {
        if (vivo && !(e instanceof ErrorDeAcceso)) alCambiar({ tipo: "error" });
      }
    },
    apagar() {
      vivo = false;
    },
  };
}
