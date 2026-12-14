// Supervisor · Seguimiento del agente (`/supervisor`, SDD 016): cifras agregadas de las solicitudes de TI, cada una
// con su número de casos. Las calcula el backend según `diseno/metricas.md`; aquí no se calcula nada ni se muestran
// solicitudes una por una. Textos aprobados por Keff (spec 016, «Texto de la pantalla, etapa 4»).
import type { Api } from "../api/api.ts";
import { alerta } from "../components/alerta.ts";
import { estadoVacio } from "../components/estado-vacio.ts";
import { html, type Seguro } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { PantallaMontada } from "../core/router.ts";
import { sesionActual } from "../core/sesion.ts";
import { formatearFechaLimite } from "../domain/fechas.ts";
import type { FuenteDeEscalamiento, Metricas, MotivoDeTransferencia, ResultadoDeAprobacion } from "../domain/index.ts";
import { formatearDuracion } from "../domain/metricas.ts";

const MOTIVOS: Record<MotivoDeTransferencia, string> = {
  emergencia: "Emergencia",
  escalamiento: "Escalamiento",
  preguntas_agotadas: "Faltaron datos",
  categoria_sensible: "Categoría sensible",
  prioridad_critica: "Prioridad crítica",
  falla_modelo: "Falla del modelo",
  formato_invalido: "Descripción con formato inválido",
};
const RESULTADOS: Record<ResultadoDeAprobacion, string> = { registradas: "Registradas", rechazadas: "Rechazadas", vencidas: "Vencidas" };
const FUENTES: Record<FuenteDeEscalamiento, string> = { lista: "Listas de riesgo", enrutador: "Modelo" };

const casos = (n: number): string => `${n} ${n === 1 ? "caso" : "casos"}`;
const cuota = (n: number, porcentaje: number | null): string => (porcentaje === null ? casos(n) : `${porcentaje} % · ${casos(n)}`);

/** Una cifra: su valor grande y, cuando el valor no es el propio conteo, de cuántos casos sale. */
function cifra(id: string, titulo: string, valor: string | null, n: number, nota = ""): Seguro {
  return html`<article class="card tile" aria-labelledby="${id}"><h3 class="tile-label sin-margen" id="${id}">${titulo}</h3><span class="t-metric">${valor ?? casos(n)}</span>${valor === null ? "" : html`<span class="t-meta">${casos(n)}</span>`}${nota ? html`<span class="t-meta">${nota}</span>` : ""}</article>`;
}

/** El mismo total repartido en partes con nombre. */
function reparto(id: string, titulo: string, partes: ReadonlyArray<readonly [string, string]>): Seguro {
  return html`<article class="card tile" aria-labelledby="${id}"><h3 class="tile-label sin-margen" id="${id}">${titulo}</h3>${partes.length === 0 ? html`<span class="t-meta">${casos(0)}</span>` : html`<dl class="cifras-lista">${partes.map(([nombre, valor]) => html`<div class="row-between"><dt>${nombre}</dt><dd>${valor}</dd></div>`)}</dl>`}</article>`;
}

function medido(m: Metricas): Seguro {
  const { transferidas, preguntas, tiempoHastaRegistro: tiempo } = m;
  return html`<section class="section cifras" aria-labelledby="sup-medido"><div class="sec-head"><h2 class="t-section sin-margen" id="sup-medido">Medido</h2></div>${m.desde ? html`<p class="t-meta sin-margen">Desde ${formatearFechaLimite(m.desde, "mensaje")}.</p>` : ""}<p class="t-meta sin-margen">Con menos de 10 casos se muestran solo los conteos.</p><div class="grid-4">${[
    cifra("sup-terminadas", "Solicitudes de TI terminadas", null, m.terminadas),
    cifra("sup-transferidas", "Transferidas a una persona", transferidas.porcentaje === null ? null : `${transferidas.porcentaje} %`, transferidas.casos),
    cifra("sup-preguntas", "Preguntas por solicitud", preguntas.promedio === null ? null : preguntas.promedio.toFixed(1), preguntas.casos),
    cifra("sup-tiempo", "Tiempo hasta el registro (mediana)", tiempo.medianaSegundos === null ? null : formatearDuracion(tiempo.medianaSegundos), tiempo.casos, "Incluye la espera de aprobación."),
  ]}</div><div class="grid-3">${[
    reparto("sup-motivos", "Motivos de transferencia", m.motivos.map((x) => [MOTIVOS[x.motivo], cuota(x.casos, x.porcentaje)] as const)),
    reparto("sup-aprobacion", "Resultado de la aprobación", m.aprobacion.resultados.map((x) => [RESULTADOS[x.resultado], cuota(x.casos, x.porcentaje)] as const)),
    reparto("sup-escalamientos", "Escalamientos por fuente", m.escalamientos.map((x) => [FUENTES[x.fuente], casos(x.casos)] as const)),
  ]}</div></section>`;
}

export function montarSupervisor(contenedor: HTMLElement, api: Api): PantallaMontada {
  let vivo = true;
  const nombre = (sesionActual()?.nombre ?? "").trim().split(/\s+/)[0] ?? "";
  contenedor.innerHTML = html`<div class="pagina"><main class="fondo"><div class="greet"><div class="greet-text"><h1 class="t-greeting" id="supervisor-t" tabindex="-1">${nombre ? `Hola, ${nombre}` : "Hola"}</h1><p class="t-meta sin-margen">Seguimiento del agente: cómo se usa Ariadna y qué tanto ayuda. Solo tú ves esta sección.</p></div></div><div data-region="cifras"></div></main></div>`.valor;
  const region = contenedor.querySelector<HTMLElement>('[data-region="cifras"]')!;
  contenedor.querySelector<HTMLElement>("#supervisor-t")?.focus();

  async function cargar(): Promise<void> {
    region.innerHTML = html`<p class="note sin-margen" role="status">${icono("rotate-cw", "16")}Cargando las cifras…</p>`.valor;
    try {
      const m = await api.leerMetricas();
      if (!vivo) return;
      region.innerHTML = (m.terminadas === 0 ? estadoVacio("inbox", "Todavía no hay solicitudes terminadas.") : medido(m)).valor;
    } catch {
      if (!vivo) return;
      region.innerHTML = alerta({
        tono: "error", icono: "octagon-alert", titulo: "No pudimos cargar las cifras.", role: "alert",
        accion: html`<button type="button" class="btn btn-primary" data-accion="reintentar">${icono("rotate-cw")}Reintentar</button>`,
      }).valor;
    }
  }

  const alHacerClic = (e: Event) => {
    if ((e.target as HTMLElement).closest('[data-accion="reintentar"]')) void cargar();
  };
  region.addEventListener("click", alHacerClic);
  void cargar();

  return {
    desmontar() {
      vivo = false;
      region.removeEventListener("click", alHacerClic);
    },
  };
}
