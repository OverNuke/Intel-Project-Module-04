// A3 «Resultado de la decisión» (`/mesa/solicitudes/:id/resultado`). Cuatro situaciones:
// aprobada, rechazada, llegó tarde y ya decidida (nadie decide dos veces).
import type { Api } from "../api/api.ts";
import { boton } from "../components/boton.ts";
import { filasDatos } from "../components/fila-datos.ts";
import { pastilla } from "../components/pastilla.ts";
import { html, type Seguro } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import { navegar, type PantallaMontada, type Parametros } from "../core/router.ts";
import type { Resultado } from "../domain/index.ts";

interface Tarjeta {
  rol: "status" | "alert";
  icono: string;
  tono: string;
  titulo: string;
  texto: Seguro;
  datos?: Seguro;
}

function tarjetaDe(r: Resultado): Tarjeta {
  switch (r.tipo) {
    case "aprobada":
      return { rol: "status", icono: "circle-check", tono: "tono-exito", titulo: "Solicitud aprobada", texto: html`Registrada con el folio <span class="t-id">${r.folio}</span>. El usuario ya recibió el aviso de aprobado.` };
    case "rechazada":
      return { rol: "status", icono: "circle-x", tono: "tono-neutro", titulo: "Solicitud rechazada", texto: html`El usuario ya recibió el aviso.` };
    case "llego_tarde":
      return { rol: "alert", icono: "clock-alert", tono: "tono-advertencia", titulo: "Tu decisión llegó tarde", texto: html`El plazo de 24 h venció antes de que decidieras, así que la decisión se ignoró. El borrador ya no se puede registrar.` };
    case "ya_decidida": {
      const aprobada = r.decision === "aprobada";
      return {
        rol: "status", icono: "user-check", tono: "tono-neutro", titulo: "Esta solicitud ya tiene una decisión",
        texto: html`Nadie puede decidir dos veces. Este es el resultado anterior.`,
        datos: filasDatos([
          { icono: aprobada ? "circle-check" : "circle-x", etiqueta: "Decisión", valor: aprobada ? pastilla({ tono: "success", icono: "circle-check", texto: "Aprobada" }) : pastilla({ tono: "neutral", icono: "circle-x", texto: "Rechazada" }) },
          ...(r.folio ? [{ icono: "ticket", etiqueta: "Folio", valor: html`<span class="t-id">${r.folio}</span>` }] : []),
          { icono: "user-check", etiqueta: "Cuándo", valor: r.cuando },
        ], "resultado__datos"),
      };
    }
  }
}

/** La tarjeta completa de un resultado (también la usa la galería de componentes). */
export function tarjetaDeResultado(r: Resultado): Seguro {
  const t = tarjetaDe(r);
  return html`<div class="card resultado" role="${t.rol}"><span class="${t.tono}">${icono(t.icono, "24")}</span><h2 class="t-title sin-margen">${t.titulo}</h2><p class="t-body sin-margen">${t.texto}</p>${t.datos ?? ""}${boton({ variante: "primary", texto: "Volver a la lista", extra: { "data-accion": "volver-lista" } })}</div>`;
}

export function montarResultado(contenedor: HTMLElement, params: Parametros, api: Api): PantallaMontada {
  let vivo = true;
  const id = params.id ?? "";
  contenedor.innerHTML = html`<div class="pagina"><header class="cabecera"><h1 class="t-title sin-margen" tabindex="-1" data-titulo>Resultado de la decisión</h1></header><main data-region="resultado"></main></div>`.valor;
  const region = contenedor.querySelector<HTMLElement>('[data-region="resultado"]') as HTMLElement;
  contenedor.querySelector<HTMLElement>("[data-titulo]")?.focus();

  void api.leerResultado(id).then((r) => {
    if (!vivo) return;
    // Sin decisión registrada no hay resultado que mostrar: se vuelve a la lista (Q-20).
    if (!r) return navegar("/mesa/solicitudes", { reemplazar: true });
    region.innerHTML = tarjetaDeResultado(r).valor;
  });

  const alHacerClic = (e: MouseEvent) => {
    if ((e.target as HTMLElement).closest('[data-accion="volver-lista"]')) navegar("/mesa/solicitudes");
  };
  contenedor.addEventListener("click", alHacerClic);

  return {
    desmontar() {
      vivo = false;
      contenedor.removeEventListener("click", alHacerClic);
    },
  };
}
