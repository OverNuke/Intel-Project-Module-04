// TI · Seguimiento de tickets (`/ti`) y detalle de un ticket (`/ti/:folio`), spec 008.
// Cerrar es definitivo: se escribe la solución, «Cerrar ticket» solo pide confirmación (nombrando el folio) y
// únicamente «Confirmar cierre» envía. Cerrar la ventana, «Volver» o Esc no cambian nada. No envía correos.
// «Confirmar cierre» nace inactivo un momento: un doble clic o una tecla sostenida en «Cerrar ticket» no confirman.
import type { Api } from "../api/api.ts";
import { alerta } from "../components/alerta.ts";
import { lineasDeDescripcion } from "../components/borrador.ts";
import { boton, marcarOcupado } from "../components/boton.ts";
import { campoLectura, grupoLectura } from "../components/campo.ts";
import { estadoVacio } from "../components/estado-vacio.ts";
import { filasDatos } from "../components/fila-datos.ts";
import { fragmentos } from "../components/mensaje.ts";
import { pastilla, pastillaPrioridad } from "../components/pastilla.ts";
import { ventanaModal } from "../components/ventana-modal.ts";
import { html, type Seguro } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import { activarModal } from "../core/modal.ts";
import { hayHistorialInterno, navegar, volver, type PantallaMontada, type Parametros } from "../core/router.ts";
import { sesionActual } from "../core/sesion.ts";
import { formatearFechaLimite } from "../domain/fechas.ts";
import { SOLUCION_MAXIMA, solucionDiceAlgo, type EstadoDeTicket, type TicketDetalle, type TicketResumen } from "../domain/index.ts";

type Carga = { tipo: "cargando" } | { tipo: "ok"; lista: TicketResumen[] } | { tipo: "vacia" } | { tipo: "error" };
/** Lo que pasó con el último intento de cierre en la ventana abierta. */
type Aviso = null | "solucion_invalida" | "no_se_envio" | "cerrado" | "ya_cerrado";

/** Más que el doble clic estándar de Windows (500 ms). */
const ARMADO_MS = 600;

const pastillaDeEstado = (estado: EstadoDeTicket): Seguro =>
  estado === "cerrado"
    ? pastilla({ tono: "neutral", icono: "circle-check", texto: "Cerrado" })
    : pastilla({ tono: "info", icono: "file-text", texto: "Nuevo" });

const fecha = (iso: string): string => formatearFechaLimite(iso, "tarjeta");

function tabla(lista: readonly TicketResumen[]): Seguro {
  const filas = lista.map(
    (t) => html`<tr><th scope="row" class="t-id"><a href="/ti/${encodeURIComponent(t.folio)}" data-abrir="${t.folio}">${t.folio}</a></th><td>${t.resumen}</td><td>${pastillaPrioridad(t.prioridad)}</td><td>${pastillaDeEstado(t.estado)}</td><td>${fecha(t.registradoEn)}</td></tr>`,
  );
  return html`<div class="table-wrap vista-tabla"><table class="data-table" aria-labelledby="ti-seg-tabla"><caption class="t-label" id="ti-seg-tabla">Tickets registrados</caption><thead><tr><th scope="col">Folio</th><th scope="col">Resumen</th><th scope="col">Prioridad</th><th scope="col">Estado</th><th scope="col">Registrado</th></tr></thead><tbody>${filas}</tbody></table></div>${tarjetas(lista)}`;
}

/** A ≤ 767 px la tabla se sustituye por tarjetas, como en la mesa. */
function tarjetas(lista: readonly TicketResumen[]): Seguro {
  return html`<ul class="vista-tarjetas" aria-label="Tickets registrados">${lista.map(
    (t) => html`<li class="card tarjeta-borrador"><div class="row-between"><a class="id-link t-id" href="/ti/${encodeURIComponent(t.folio)}" data-abrir="${t.folio}">${t.folio}</a>${pastillaDeEstado(t.estado)}</div><p class="sin-margen">${t.resumen}</p><div class="row-between">${pastillaPrioridad(t.prioridad)}<span class="t-meta">${fecha(t.registradoEn)}</span></div></li>`,
  )}</ul>`;
}

function encabezado(t: TicketDetalle): Seguro {
  return html`<div class="row"><span class="t-id texto-apagado">${t.folio}</span>${pastillaDeEstado(t.estado)}</div><h2 id="dlg-t" class="t-title sin-margen">Detalle del ticket</h2><p class="t-meta sin-margen">Cerrar esta ventana no cambia el ticket.</p>`;
}

function cuerpo(t: TicketDetalle): Seguro {
  const datos = filasDatos(
    [
      { icono: "layout-grid", etiqueta: "Categoría", valor: t.categoria },
      { icono: "gauge", etiqueta: "Prioridad", valor: pastillaPrioridad(t.prioridad) },
      { icono: "calendar-clock", etiqueta: "Registrado", valor: fecha(t.registradoEn) },
      { icono: "calendar-clock", etiqueta: "Fecha límite", valor: t.fechaLimite ? fecha(t.fechaLimite) : "No indicado" },
      ...(t.cerradoEn ? [{ icono: "circle-check", etiqueta: "Cerrado", valor: fecha(t.cerradoEn) }] : []),
    ],
    "datos",
  );
  const solucion = t.estado === "cerrado"
    ? grupoLectura({ id: "campo-solucion-t", etiqueta: "Solución", contenido: html`<p class="sin-margen">${t.solucion ? fragmentos(t.solucion) : "No indicado"}</p>` })
    : html`<div class="campo"><div class="field-head"><label class="field-label" for="campo-solucion">Solución</label></div><textarea id="campo-solucion" class="input" rows="4" maxlength="${SOLUCION_MAXIMA}" aria-describedby="solucion-ayuda"></textarea><p class="note sin-margen" id="solucion-ayuda">${icono("eye-off", "16")}La verá quien pidió el ticket. No incluyas datos personales ni contraseñas.</p></div>`;
  return html`${datos}${campoLectura({ id: "campo-resumen", etiqueta: "Resumen", valor: t.resumen })}${grupoLectura({ id: "campo-descripcion", etiqueta: "Descripción", contenido: lineasDeDescripcion(t.descripcion) })}${solucion}`;
}

export function montarTi(contenedor: HTMLElement, params: Parametros, api: Api): PantallaMontada {
  let carga: Carga = { tipo: "cargando" };
  let abierto = params.folio ?? null;
  let ticket: TicketDetalle | null = null;
  let solucion = "";
  let confirmando = false;
  /** «Confirmar cierre» ya admite el clic. */
  let armado = false;
  let temporizador: ReturnType<typeof setTimeout> | undefined;
  let aviso: Aviso = null;
  /** Folio cuyo cierre está en camino: un segundo clic no manda otra petición. */
  let enviando: string | null = null;
  let abiertaDesdeLista = false;
  let desactivarModal: (() => void) | null = null;
  let vivo = true;

  const nombre = (sesionActual()?.nombre ?? "").trim().split(/\s+/)[0] ?? "";
  contenedor.innerHTML = html`<div class="pagina"><main class="fondo" data-fondo><div class="greet"><div class="greet-text"><h1 class="t-greeting" id="ti-t" tabindex="-1">${nombre ? `Hola, ${nombre}` : "Hola"}</h1><p class="t-meta sin-margen">Seguimiento de tickets de la mesa de ayuda.</p></div><div class="row"><a class="btn btn-primary" href="/mesa/solicitudes">${icono("inbox")}Ir a Por aprobar</a></div></div><section class="section" aria-labelledby="ti-seg"><div class="sec-head"><h2 class="t-section sin-margen" id="ti-seg">Seguimiento de tickets</h2></div><div data-region="lista"></div></section></main><div data-region="ventana"></div></div>`.valor;
  const regionLista = contenedor.querySelector<HTMLElement>('[data-region="lista"]') as HTMLElement;
  const regionVentana = contenedor.querySelector<HTMLElement>('[data-region="ventana"]') as HTMLElement;
  const fondo = contenedor.querySelector<HTMLElement>("[data-fondo]") as HTMLElement;
  const enVentana = <T extends HTMLElement>(selector: string): T | null => regionVentana.querySelector<T>(selector);

  // ---- lista ----
  function pintarLista(): void {
    let contenido: Seguro;
    switch (carga.tipo) {
      case "cargando":
        contenido = html`<p class="note sin-margen" role="status">${icono("rotate-cw", "16")}Cargando tickets…</p>`;
        break;
      case "vacia":
        contenido = estadoVacio("inbox", "Todavía no hay tickets registrados.");
        break;
      case "error":
        contenido = alerta({
          tono: "error", icono: "octagon-alert", titulo: "No pudimos cargar los tickets.", detalle: "Revisa tu conexión e inténtalo de nuevo.", role: "alert",
          accion: boton({ variante: "primary", texto: "Reintentar", icono: "rotate-cw", extra: { "data-accion": "reintentar" } }),
        });
        break;
      case "ok":
        contenido = tabla(carga.lista);
        break;
    }
    regionLista.innerHTML = contenido.valor;
  }

  /** `silenciosa`: tras un cierre se actualiza la lista sin volver al estado de carga. */
  async function cargar(silenciosa = false): Promise<void> {
    if (!silenciosa) {
      carga = { tipo: "cargando" };
      pintarLista();
    }
    try {
      const lista = await api.listarTickets();
      if (!vivo) return;
      carga = lista.length === 0 ? { tipo: "vacia" } : { tipo: "ok", lista };
    } catch {
      if (!vivo || silenciosa) return;
      carga = { tipo: "error" };
    }
    pintarLista();
  }

  // ---- ventana del ticket ----
  function pie(t: TicketDetalle): Seguro {
    if (t.estado === "cerrado") {
      const nota = aviso === "cerrado"
        ? html`<p class="note sin-margen ventana__nota" role="status" tabindex="-1" data-aviso>${icono("circle-check", "16")}Ticket ${t.folio} cerrado.</p>`
        : aviso === "ya_cerrado"
          ? html`<div class="ventana__nota" tabindex="-1" data-aviso>${alerta({ tono: "warning", icono: "triangle-alert", titulo: "Este ticket ya estaba cerrado. No se cambió nada.", role: "alert" })}</div>`
          : html`<p class="note sin-margen ventana__nota">${icono("lock", "16")}El cierre es definitivo: este ticket no se puede reabrir.</p>`;
      return html`<div class="ventana__pie">${nota}</div>`;
    }
    if (confirmando) {
      return html`<div role="group" aria-labelledby="conf-t" class="ventana__pie ventana__pie--confirmacion">${alerta({
        tono: "warning", icono: "triangle-alert", titulo: `¿Cerrar ${t.folio}? No se puede reabrir.`, detalle: "La solución quedará visible para quien pidió el ticket.", id: "conf-t",
      })}<div class="row ventana__acciones ventana__acciones--fin">${boton({ variante: "secondary", texto: "Volver", extra: { "data-accion": "volver" } })}${boton({ variante: "primary", texto: "Confirmar cierre", icono: "check", extra: { "data-accion": "confirmar", "aria-disabled": armado ? undefined : "true" } })}</div></div>`;
    }
    const nota = aviso === "solucion_invalida"
      ? html`<div class="ventana__nota">${alerta({ tono: "error", icono: "octagon-alert", titulo: "Escribe qué se hizo para resolver el ticket.", role: "alert", id: "solucion-error" })}</div>`
      : aviso === "no_se_envio"
        ? html`<div class="ventana__nota">${alerta({ tono: "error", icono: "octagon-alert", titulo: "No pudimos cerrar el ticket.", detalle: "Revisa tu conexión e inténtalo de nuevo.", role: "alert" })}</div>`
        : html`<p class="note sin-margen ventana__nota">${icono("info", "16")}El cierre es definitivo.</p>`;
    return html`<div class="ventana__pie">${nota}<div class="row ventana__acciones">${boton({ variante: "primary", texto: "Cerrar ticket", icono: "check", extra: { "data-accion": "pedir-cierre" } })}</div></div>`;
  }

  /** Repinta el pie y deja el campo como corresponde, sin perder lo escrito. */
  function pintarPie(): void {
    const actual = enVentana(".ventana__pie");
    if (!actual || !ticket) return;
    actual.outerHTML = pie(ticket).valor;
    const campo = enVentana<HTMLTextAreaElement>("#campo-solucion");
    if (!campo) return;
    campo.readOnly = confirmando;
    if (aviso === "solucion_invalida") campo.setAttribute("aria-invalid", "true");
    else campo.removeAttribute("aria-invalid");
    campo.setAttribute("aria-describedby", aviso === "solucion_invalida" ? "solucion-ayuda solucion-error" : "solucion-ayuda");
  }

  /** El ticket cambió (se cerró): se repinta la misma ventana, sin abrir otra, y el foco va al aviso. */
  function pintarTicketCerrado(nuevo: TicketDetalle): void {
    ticket = nuevo;
    confirmando = false;
    const titulos = enVentana(".ventana__titulos");
    const contenido = enVentana(".ventana__cuerpo");
    const actual = enVentana(".ventana__pie");
    if (!titulos || !contenido || !actual) return;
    titulos.innerHTML = encabezado(nuevo).valor;
    contenido.innerHTML = cuerpo(nuevo).valor;
    actual.outerHTML = pie(nuevo).valor;
    enVentana("[data-aviso]")?.focus();
  }

  /** Deja «Confirmar cierre» inactivo y lo activa después de `ARMADO_MS`. */
  function desarmar(): void {
    clearTimeout(temporizador);
    armado = false;
  }
  function armarDespues(): void {
    temporizador = setTimeout(() => {
      armado = true;
      enVentana('[data-accion="confirmar"]')?.removeAttribute("aria-disabled");
    }, ARMADO_MS);
  }

  function cerrarVentanaLocal(): void {
    desarmar();
    desactivarModal?.();
    desactivarModal = null;
    regionVentana.innerHTML = "";
  }

  function abrirVentana(t: TicketDetalle): void {
    cerrarVentanaLocal();
    ticket = t;
    solucion = "";
    confirmando = false;
    aviso = null;
    regionVentana.innerHTML = ventanaModal({ tituloId: "dlg-t", encabezado: encabezado(t), cuerpo: cuerpo(t), pie: pie(t) }).valor;
    desactivarModal = activarModal({
      dialogo: enVentana('[role="dialog"]') as HTMLElement,
      fondo,
      alCerrar: cerrarVentana,
      // Hay un enlace en la tabla y otro en las tarjetas: el foco vuelve al que se ve.
      devolverFoco: () => Array.from(regionLista.querySelectorAll<HTMLElement>(`[data-abrir="${CSS.escape(t.folio)}"]`)).find((e) => e.getClientRects().length > 0) ?? null,
    });
  }

  async function sincronizarVentana(): Promise<void> {
    if (!abierto) {
      cerrarVentanaLocal();
      return;
    }
    const folio = abierto;
    let leido: TicketDetalle | null = null;
    try {
      leido = await api.leerTicket(folio);
    } catch {
      if (!vivo || abierto !== folio) return;
      carga = { tipo: "error" };
      pintarLista();
      navegar("/ti", { reemplazar: true });
      return;
    }
    if (!vivo || abierto !== folio) return;
    if (!leido) {
      navegar("/ti", { reemplazar: true });
      return;
    }
    abrirVentana(leido);
  }

  function cerrarVentana(): void {
    if (!abierto) return;
    if (abiertaDesdeLista && hayHistorialInterno()) volver();
    else navegar("/ti", { reemplazar: true });
  }

  // ---- cierre del ticket ----
  function pedirCierre(): void {
    desarmar();
    confirmando = solucionDiceAlgo(solucion);
    aviso = confirmando ? null : "solucion_invalida";
    pintarPie();
    if (!confirmando) {
      enVentana("#campo-solucion")?.focus();
      return;
    }
    enVentana('[data-accion="confirmar"]')?.focus();
    armarDespues();
  }

  async function enviarCierre(): Promise<void> {
    if (!ticket || !confirmando || !armado || enviando === ticket.folio) return;
    const folio = ticket.folio;
    enviando = folio;
    enVentana('[role="dialog"]')?.setAttribute("aria-busy", "true");
    const pulsado = enVentana('[data-accion="confirmar"]');
    if (pulsado) marcarOcupado(pulsado);
    try {
      const resultado = await api.cerrarTicket(folio, solucion);
      if (!vivo) return;
      if (resultado.tipo === "solucion_invalida") {
        if (abierto !== folio) return;
        confirmando = false;
        aviso = "solucion_invalida";
        pintarPie();
        enVentana("#campo-solucion")?.focus();
        return;
      }
      void cargar(true);
      const actual = resultado.tipo === "cerrado" ? resultado.ticket : await api.leerTicket(folio);
      if (!vivo || abierto !== folio || !actual) return;
      aviso = resultado.tipo;
      pintarTicketCerrado(actual);
    } catch {
      if (!vivo || abierto !== folio) return;
      confirmando = false;
      aviso = "no_se_envio";
      pintarPie();
      enVentana('[data-accion="pedir-cierre"]')?.focus();
    } finally {
      if (enviando === folio) enviando = null;
      enVentana('[role="dialog"]')?.removeAttribute("aria-busy");
    }
  }

  // ---- eventos ----
  const alHacerClic = (e: MouseEvent) => {
    const destino = e.target as HTMLElement;
    if (destino.closest("[data-abrir]")) abiertaDesdeLista = true; // el enlace lo navega el router
    const accion = destino.closest<HTMLElement>("[data-accion]")?.dataset.accion;
    if (accion === "reintentar") {
      contenedor.querySelector<HTMLElement>("#ti-t")?.focus();
      return void cargar();
    }
    if (accion === "cerrar") return cerrarVentana();
    if (accion === "pedir-cierre") return pedirCierre();
    if (accion === "confirmar") return void enviarCierre();
    if (accion === "volver" && enviando !== ticket?.folio) {
      confirmando = false;
      pintarPie();
      enVentana('[data-accion="pedir-cierre"]')?.focus();
    }
  };
  const alTeclear = (e: KeyboardEvent) => {
    // Una tecla sostenida repite el clic sobre lo que quede enfocado: solo vale la primera pulsación.
    if (e.repeat && e.key === "Enter" && (e.target as HTMLElement).closest("[data-accion]")) e.preventDefault();
  };
  const alEscribir = (e: Event) => {
    if (e.target instanceof HTMLTextAreaElement) solucion = e.target.value;
  };
  contenedor.addEventListener("click", alHacerClic);
  contenedor.addEventListener("input", alEscribir);
  contenedor.addEventListener("keydown", alTeclear);

  contenedor.querySelector<HTMLElement>("#ti-t")?.focus();
  void cargar();
  if (abierto) void sincronizarVentana();

  return {
    // Abrir o cerrar un ticket cambia la ruta pero no vuelve a cargar la lista.
    actualizar(nuevos) {
      const folio = nuevos.folio ?? null;
      if (folio === abierto) return;
      abierto = folio;
      if (!folio) abiertaDesdeLista = false;
      void sincronizarVentana();
    },
    desmontar() {
      vivo = false;
      contenedor.removeEventListener("click", alHacerClic);
      contenedor.removeEventListener("input", alEscribir);
      contenedor.removeEventListener("keydown", alTeclear);
      desarmar();
      desactivarModal?.();
      desactivarModal = null;
    },
  };
}
