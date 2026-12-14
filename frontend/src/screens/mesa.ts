// A1 «Solicitudes por aprobar» (`/mesa/solicitudes`) y A2 «Revisar borrador» (`/mesa/solicitudes/:id`).
// El detalle es una ventana modal sobre la lista, enlazable por URL; la confirmación de rechazo vive en la
// misma ventana. Aprobar y Rechazar son las únicas decisiones; cerrar la ventana no decide nada.
import type { Api } from "../api/api.ts";
import { ErrorDeApi } from "../api/api.ts";
import { alerta } from "../components/alerta.ts";
import { boton, marcarOcupado } from "../components/boton.ts";
import { cuerpoBorrador } from "../components/borrador.ts";
import { decisionManual, ELECCION_VACIA, opcionElegida, vistaPrevia, type Eleccion } from "../components/decision-manual.ts";
import { estadoVacio } from "../components/estado-vacio.ts";
import { pastillaPorAprobar } from "../components/pastilla.ts";
import { ORDEN_DE_PRIORIDAD } from "../components/pastilla.ts";
import { refrescarSla, slaVivo } from "../components/sla.ts";
import { tablaSolicitudes, tarjetasSolicitudes, type Orden } from "../components/tabla-solicitudes.ts";
import { ventanaModal } from "../components/ventana-modal.ts";
import { crudo, html, type Seguro } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import { activarModal } from "../core/modal.ts";
import type { Reloj } from "../core/reloj.ts";
import { hayHistorialInterno, navegar, volver, type PantallaMontada, type Parametros } from "../core/router.ts";
import type { Ajuste, Borrador, Solicitud } from "../domain/index.ts";

type Carga = { tipo: "cargando" } | { tipo: "ok"; lista: Solicitud[] } | { tipo: "vacia" } | { tipo: "error" };

const RENGLONES_DE_ESQUELETO = ["62%", "48%", "70%", "55%", "64%"] as const;

function esqueleto(): Seguro {
  return html`<div class="card tarjeta-recorte" aria-busy="true"><div class="esqueleto-cabecera"></div>${RENGLONES_DE_ESQUELETO.map(
    (ancho) => html`<div class="esqueleto-fila"><span class="esqueleto esqueleto--ref"></span><span class="esqueleto-relleno"><span class="esqueleto" style="width:${ancho}"></span></span><span class="esqueleto esqueleto--prioridad"></span><span class="esqueleto esqueleto--vence"></span><span class="esqueleto esqueleto--estado"></span></div>`,
  )}</div>`;
}

function ordenar(lista: readonly Solicitud[], orden: Orden): Solicitud[] {
  const signo = orden.sentido === "ascendente" ? 1 : -1;
  // Without priority yet (manual draft) it sorts first: nobody has judged how urgent it is.
  const clave = (s: Solicitud) => (orden.columna === "prioridad" ? (s.prioridad ? ORDEN_DE_PRIORIDAD[s.prioridad] : -1) : Date.parse(s.venceEn));
  return [...lista].sort((a, b) => (clave(a) - clave(b) || Date.parse(a.venceEn) - Date.parse(b.venceEn)) * signo);
}

export function montarMesa(contenedor: HTMLElement, params: Parametros, api: Api, reloj: Reloj): PantallaMontada {
  let carga: Carga = { tipo: "cargando" };
  let orden: Orden = { columna: "vence", sentido: "ascendente" };
  let abiertaId = params.id ?? null;
  let borrador: Borrador | null = null;
  let confirmando = false;
  let decidiendo = false;
  let errorDeDecision = false;
  let eleccion: Eleccion = { ...ELECCION_VACIA };
  let faltaElegir = false;
  let abiertaDesdeLista = false;
  let idAbridor: string | null = null;
  let idVentana: string | null = null;
  let desactivarModal: (() => void) | null = null;
  let vivo = true;

  contenedor.innerHTML = html`<div class="pagina"><main class="fondo" data-fondo><header class="cabecera"><div class="cabecera__texto"><h1 class="t-title sin-margen" id="mesa-t" tabindex="-1">Solicitudes por aprobar</h1><p class="t-body sin-margen texto-apagado">Borradores de formulario que Ariadna preparó y que necesitan tu decisión.</p></div></header><section aria-labelledby="lista-t" class="lista" data-region="lista"></section></main><div data-region="ventana"></div></div>`.valor;
  const regionLista = contenedor.querySelector<HTMLElement>('[data-region="lista"]') as HTMLElement;
  const regionVentana = contenedor.querySelector<HTMLElement>('[data-region="ventana"]') as HTMLElement;
  const fondo = contenedor.querySelector<HTMLElement>("[data-fondo]") as HTMLElement;

  // ---- lista ----
  function pintarLista(): void {
    const foco = document.activeElement instanceof HTMLElement ? document.activeElement.dataset : null;
    const ahora = reloj.ahora();
    let cuerpo: Seguro;
    switch (carga.tipo) {
      case "cargando":
        cuerpo = html`<div class="lista__cabecera"><div class="sec-head"><h2 class="t-section sin-margen" id="lista-t">Por aprobar</h2></div></div><p class="note sin-margen" role="status">${icono("rotate-cw", "16")}Cargando solicitudes por aprobar…</p>${esqueleto()}`;
        break;
      case "vacia":
        cuerpo = html`<div class="lista__cabecera"><div class="sec-head"><h2 class="t-section sin-margen" id="lista-t">Por aprobar (0)</h2></div></div>${estadoVacio("inbox", "No hay solicitudes por aprobar.")}`;
        break;
      case "error":
        cuerpo = html`<div class="lista__cabecera"><div class="sec-head"><h2 class="t-section sin-margen" id="lista-t">Por aprobar</h2></div></div>${alerta({
          tono: "error", icono: "octagon-alert", titulo: "No pudimos cargar las solicitudes por aprobar.", detalle: "Revisa tu conexión e inténtalo de nuevo.", role: "alert",
          accion: boton({ variante: "primary", texto: "Reintentar", icono: "rotate-cw", extra: { "data-accion": "reintentar" } }),
        })}`;
        break;
      case "ok": {
        const lista = ordenar(carga.lista, orden);
        const porVencer = orden.columna === "vence" && orden.sentido === "ascendente";
        cuerpo = html`<div class="lista__cabecera"><div class="sec-head"><h2 class="t-section sin-margen" id="lista-t">Por aprobar (${lista.length})</h2>${porVencer ? html`<span class="t-meta row sec-head__orden">${icono("arrow-up-down", "16")}Primero los que vencen antes</span>` : ""}</div><p class="note sin-margen">${icono("info", "16")}Abre un borrador con clic, Enter o Alt + clic.</p></div><div class="card tarjeta-recorte vista-tabla vista-tabla--mesa">${tablaSolicitudes(lista, ahora, orden, abiertaId ?? undefined)}</div>${tarjetasSolicitudes(lista, ahora)}`;
        break;
      }
    }
    regionLista.innerHTML = cuerpo.valor;
    if (foco?.orden) regionLista.querySelector<HTMLElement>(`[data-orden="${foco.orden}"]`)?.focus();
  }

  async function cargar(): Promise<void> {
    carga = { tipo: "cargando" };
    pintarLista();
    try {
      const lista = await api.listarPorAprobar();
      if (!vivo) return;
      carga = lista.length === 0 ? { tipo: "vacia" } : { tipo: "ok", lista };
    } catch {
      if (!vivo) return;
      carga = { tipo: "error" };
    }
    pintarLista();
  }

  // ---- ventana del borrador ----
  function encabezado(b: Borrador): Seguro {
    return html`<div class="row"><span class="t-id texto-apagado">${b.referencia}</span>${pastillaPorAprobar()}${slaVivo(b.venceEn, reloj.ahora())}</div><h2 id="dlg-t" class="t-title sin-margen">Revisar borrador</h2><p class="t-meta sin-margen">${b.manual ? "Llenado a mano porque Ariadna no estaba disponible." : "Preparado por Ariadna."} Cerrar esta ventana no aprueba ni rechaza.</p>`;
  }
  function pie(): Seguro {
    if (confirmando) {
      return html`<div role="group" aria-labelledby="conf-t" class="ventana__pie ventana__pie--confirmacion">${alerta({
        tono: "warning", icono: "triangle-alert", titulo: "¿Rechazar esta solicitud?", detalle: "El ticket no se registrará y avisaremos al usuario.", id: "conf-t",
      })}<div class="row ventana__acciones ventana__acciones--fin">${boton({ variante: "secondary", texto: "Volver al borrador", extra: { "data-accion": "volver-borrador" } })}${boton({ variante: "primary", texto: "Rechazar solicitud", icono: "circle-x", extra: { "data-accion": "confirmar-rechazo" } })}</div></div>`;
    }
    const transfiere = borrador?.manual ? opcionElegida(borrador, eleccion)?.transfiere === true : false;
    const aviso = transfiere ? "No nace folio: se transfiere a atención inmediata." : "Al aprobar nace el folio y el usuario recibe el aviso.";
    return html`<div class="ventana__pie">${faltaElegir ? html`<div class="ventana__nota">${alerta({ tono: "error", icono: "octagon-alert", titulo: "Elige impacto y urgencia.", role: "alert" })}</div>` : errorDeDecision ? html`<div class="ventana__nota">${alerta({ tono: "error", icono: "octagon-alert", titulo: "No pudimos registrar tu decisión.", detalle: "Revisa tu conexión e inténtalo de nuevo.", role: "alert" })}</div>` : html`<p class="note sin-margen ventana__nota">${icono("info", "16")}${aviso}</p>`}<div class="row ventana__acciones">${boton({ variante: "secondary", texto: "Rechazar", icono: "circle-x", extra: { "data-accion": "rechazar" } })}${boton({ variante: "primary", texto: transfiere ? "Marcar como transferida" : "Aprobar", icono: "check", extra: { "data-accion": "aprobar" } })}</div></div>`;
  }
  function pintarPie(): void {
    const actual = regionVentana.querySelector(".ventana__pie");
    if (!actual) return;
    const tienePrimario = document.activeElement?.closest(".ventana__pie");
    actual.outerHTML = pie().valor;
    if (tienePrimario) {
      const objetivo = confirmando ? '[data-accion="confirmar-rechazo"]' : '[data-accion="rechazar"]';
      regionVentana.querySelector<HTMLElement>(objetivo)?.focus();
    }
  }

  /** Hay un enlace por fila en la tabla y otro en las tarjetas: el foco vuelve al que se ve. */
  function enlaceVisibleDe(id: string | null): HTMLElement | null {
    if (!id) return null;
    const enlaces = contenedor.querySelectorAll<HTMLElement>(`[data-abrir="${CSS.escape(id)}"]`);
    return Array.from(enlaces).find((e) => e.getClientRects().length > 0) ?? null;
  }

  function cerrarVentanaLocal(): void {
    desactivarModal?.();
    desactivarModal = null;
    regionVentana.innerHTML = "";
  }

  function abrirVentana(b: Borrador): void {
    cerrarVentanaLocal();
    borrador = b;
    // El foco vuelve a la fila, que se identifica por el id de la ruta (no por la referencia).
    idVentana = abiertaId;
    confirmando = false;
    errorDeDecision = false;
    eleccion = { ...ELECCION_VACIA };
    faltaElegir = false;
    const cuerpo = html`${cuerpoBorrador(b, "Prioridad")}${b.manual ? decisionManual(b, eleccion) : ""}`;
    regionVentana.innerHTML = ventanaModal({ tituloId: "dlg-t", encabezado: encabezado(b), cuerpo, pie: pie() }).valor;
    const dialogo = regionVentana.querySelector<HTMLElement>('[role="dialog"]') as HTMLElement;
    desactivarModal = activarModal({
      dialogo,
      fondo,
      alCerrar: cerrar,
      // Sin abridor (enlace directo), el foco vuelve al enlace de esa fila.
      devolverFoco: () => enlaceVisibleDe(idVentana),
    });
    pintarLista();
  }

  async function sincronizarVentana(): Promise<void> {
    if (!abiertaId) {
      if (desactivarModal) {
        // Primero se repinta la lista (quita la fila activa) y luego se devuelve el foco al enlace nuevo.
        pintarLista();
        cerrarVentanaLocal();
      }
      return;
    }
    const id = abiertaId;
    let leido: Borrador | null;
    try {
      leido = await api.leerBorrador(id);
    } catch {
      if (!vivo || abiertaId !== id) return;
      carga = { tipo: "error" };
      pintarLista();
      navegar("/mesa/solicitudes", { reemplazar: true });
      return;
    }
    if (!vivo || abiertaId !== id) return;
    if (!leido) {
      // Ya no está pendiente (decidida o vencida): la lista que se ve quedó vieja.
      navegar("/mesa/solicitudes", { reemplazar: true });
      void cargar();
      return;
    }
    abrirVentana(leido);
  }

  function abrir(id: string, abridor: HTMLElement | null): void {
    idAbridor = abridor ? id : null;
    abiertaDesdeLista = true;
    navegar(`/mesa/solicitudes/${encodeURIComponent(id)}`);
  }

  function cerrar(): void {
    const id = abiertaId;
    if (!id) return;
    // Cerrar no decide nada. Si se abrió desde la lista, «atrás» deja el historial como estaba.
    if (abiertaDesdeLista && hayHistorialInterno()) volver();
    else navegar("/mesa/solicitudes", { reemplazar: true });
  }

  async function decidir(decision: "aprobar" | "rechazar"): Promise<void> {
    if (decidiendo || !abiertaId) return;
    // A manually filled draft is approved only with impact and urgency; the server checks it again.
    let ajuste: Ajuste | undefined;
    if (decision === "aprobar" && borrador?.manual) {
      if (!opcionElegida(borrador, eleccion)) {
        faltaElegir = true;
        pintarPie();
        return regionVentana.querySelector<HTMLElement>(eleccion.impacto ? "#d-urgencia" : "#d-impacto")?.focus();
      }
      const nueva = eleccion.categoria ? borrador.categorias?.[Number(eleccion.categoria)] : undefined;
      ajuste = { impacto: eleccion.impacto, urgencia: eleccion.urgencia, ...nueva };
    }
    decidiendo = true;
    errorDeDecision = false;
    const id = abiertaId;
    regionVentana.querySelector('[role="dialog"]')?.setAttribute("aria-busy", "true");
    const pulsado = regionVentana.querySelector<HTMLElement>(`[data-accion="${decision === "aprobar" ? "aprobar" : "confirmar-rechazo"}"]`);
    if (pulsado) marcarOcupado(pulsado);
    try {
      if (decision === "aprobar") await api.aprobar(id, ajuste);
      else await api.rechazar(id);
      if (!vivo) return;
      navegar(`/mesa/solicitudes/${encodeURIComponent(id)}/resultado`, { reemplazar: true });
    } catch (e) {
      decidiendo = false;
      if (!(e instanceof ErrorDeApi) || !vivo) return;
      errorDeDecision = true;
      confirmando = false;
      regionVentana.querySelector('[role="dialog"]')?.removeAttribute("aria-busy");
      pintarPie();
    }
  }

  // ---- eventos ----
  const alHacerClic = (e: MouseEvent) => {
    const destino = e.target as HTMLElement;
    const accion = destino.closest<HTMLElement>("[data-accion]")?.dataset.accion;
    if (accion === "reintentar") {
      contenedor.querySelector<HTMLElement>("#mesa-t")?.focus();
      return void cargar();
    }
    if (accion === "cerrar") return cerrar();
    if (accion === "aprobar") return void decidir("aprobar");
    if (accion === "rechazar") {
      confirmando = true;
      return pintarPie();
    }
    if (accion === "volver-borrador") {
      confirmando = false;
      return pintarPie();
    }
    if (accion === "confirmar-rechazo") return void decidir("rechazar");
    const ordenable = destino.closest<HTMLElement>("[data-orden]");
    if (ordenable) {
      const columna = ordenable.dataset.orden === "prioridad" ? "prioridad" : "vence";
      orden = { columna, sentido: orden.columna === columna && orden.sentido === "ascendente" ? "descendente" : "ascendente" };
      return pintarLista();
    }
    if (destino.closest(".ventana")) return;
    const fila = destino.closest<HTMLElement>("[data-ref]");
    if (fila?.dataset.ref && !abiertaId) {
      const enlace = fila.querySelector<HTMLElement>("[data-abrir]");
      abrir(fila.dataset.ref, enlace);
    }
  };
  contenedor.addEventListener("click", alHacerClic);

  const alElegir = (e: Event) => {
    const lista = e.target as HTMLSelectElement;
    const campo = lista.dataset?.eleccion as keyof Eleccion | undefined;
    if (!campo || !borrador) return;
    eleccion = { ...eleccion, [campo]: lista.value };
    faltaElegir = false;
    const previa = regionVentana.querySelector('[data-region="vista-previa"]');
    if (previa) previa.innerHTML = vistaPrevia(borrador, eleccion).valor;
    pintarPie();
  };
  contenedor.addEventListener("change", alElegir);

  const reloj30s = setInterval(() => refrescarSla(contenedor, reloj.ahora()), 30_000);

  // Con un borrador en la URL el foco es de la ventana; sin él, del título de la pantalla.
  if (!abiertaId) contenedor.querySelector<HTMLElement>("#mesa-t")?.focus();
  void cargar();
  if (abiertaId) void sincronizarVentana();

  return {
    // Cambia la ruta pero sigue la pantalla: abrir o cerrar el borrador no vuelve a cargar la lista.
    actualizar(nuevos) {
      const id = nuevos.id ?? null;
      if (id === abiertaId) return;
      abiertaId = id;
      if (!id) abiertaDesdeLista = false;
      decidiendo = false;
      void sincronizarVentana();
    },
    desmontar() {
      vivo = false;
      clearInterval(reloj30s);
      contenedor.removeEventListener("click", alHacerClic);
      contenedor.removeEventListener("change", alElegir);
      desactivarModal?.();
      desactivarModal = null;
    },
  };
}

export { crudo };
