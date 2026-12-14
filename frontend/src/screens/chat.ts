// Chat del usuario con Ariadna (`/chat/:hilo`): las 17 situaciones del canvas y el campo de mensaje.
// El texto lo ponen los datos (dominio + API); aquí solo se pinta y se conectan los controles.
// El aviso fijo de emergencia o escalamiento vive FUERA de `#hilo` y no se puede ocultar (BR-15).
import type { Api } from "../api/api.ts";
import { ErrorDeApi } from "../api/api.ts";
import { alerta } from "../components/alerta.ts";
import { avisoDeDatos } from "../components/aviso-datos.ts";
import { avisoFijo } from "../components/aviso-fijo.ts";
import { ANUNCIO_EVALUANDO, ANUNCIO_LISTO, bandaTareas, type FaseBanda } from "../components/banda-tareas.ts";
import { boton } from "../components/boton.ts";
import { cuerpoBorrador } from "../components/borrador.ts";
import { adjuntosCompositor, barraCompositor, compositor, type EstadoCompositor } from "../components/composer.ts";
import { mensajeChat } from "../components/mensaje.ts";
import { guiaDeChatNuevo, cargandoConversacion } from "../components/guia-de-chat.ts";
import { opcionesRespuesta } from "../components/opciones-respuesta.ts";
import { pastilla } from "../components/pastilla.ts";
import { tarjetaEstado } from "../components/tarjeta-estado.ts";
import { ventanaModal } from "../components/ventana-modal.ts";
import { avisoDeDatosVisto, recordarAvisoDeDatos } from "../core/aviso-datos.ts";
import { html, type Seguro } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import { activarModal } from "../core/modal.ts";
import type { Reloj } from "../core/reloj.ts";
import type { PantallaMontada, Parametros } from "../core/router.ts";
import { hayHistorialInterno, navegar, volver } from "../core/router.ts";
import { AVISO_INTERRUMPIDO } from "../domain/composer.ts";
import { accionDeTeclado, aplicarEvento, crearMensaje, fragmentosDeTexto, motivoEnvioDeshabilitado, validarAdjunto, vistaDeHilo, type Hilo } from "../domain/index.ts";

export function montarChat(contenedor: HTMLElement, params: Parametros, api: Api, reloj: Reloj): PantallaMontada {
  const idHilo = params.hilo ?? "nuevo";
  let hilo: Hilo | null = null;
  let texto = "";
  let adjunto: string | undefined;
  let fase: FaseBanda | null = null;
  let segundos = 0;
  let temporizador: ReturnType<typeof setInterval> | null = null;
  let control: AbortController | null = null;
  /** Qué fallo mostrar bajo el hilo: el genérico o «hilo interrumpido» (409). */
  let errorDeEnvio: false | "generico" | "interrumpido" = false;
  let desactivarModal: (() => void) | null = null;
  let vivo = true;
  let avisoDeDatosCerrado = false;

  contenedor.innerHTML = html`<div class="pagina"><main class="fondo" data-fondo><header class="cabecera cabecera--chat">${boton({ variante: "ghost", texto: "Volver", icono: "arrow-left", extra: { "data-accion": "volver" } })}<h1 class="t-title sin-margen" id="chat-t" tabindex="-1">Tu solicitud con Ariadna</h1></header><div class="columna-chat"><div data-region="aviso"></div><div data-region="aviso-datos"></div><div data-region="guia"></div><section id="hilo" aria-label="Conversación" aria-live="polite" class="hilo" data-region="hilo"></section><div data-region="compositor"></div></div></main><div data-region="ventana"></div></div>`.valor;
  const q = <T extends HTMLElement>(sel: string): T => contenedor.querySelector(sel) as T;
  const regionAviso = q('[data-region="aviso"]');
  const regionAvisoDatos = q('[data-region="aviso-datos"]');
  const regionGuia = q('[data-region="guia"]');
  const regionHilo = q<HTMLElement>('[data-region="hilo"]');
  const regionCompositor = q('[data-region="compositor"]');
  const regionVentana = q('[data-region="ventana"]');
  const fondo = q("[data-fondo]");

  const trabajando = (): boolean => (hilo ? vistaDeHilo(hilo).trabajando : false);
  const estadoCompositor = (): EstadoCompositor => {
    const v = hilo ? vistaDeHilo(hilo) : null;
    const { adjuntar: puedeAdjuntar, detener: puedeDetener } = api.capacidades;
    return { texto, cerrado: v?.cerrado ?? false, trabajando: v?.trabajando ?? false, adjunto, puedeAdjuntar, puedeDetener };
  };

  // El hilo es una región en vivo: reescribirlo entero haría que el lector de pantalla vuelva a leer todo. Se guarda lo
  // pintado y solo se reemplaza desde la primera parte que cambió; lo anterior queda intacto (WCAG 4.1.3).
  let hiloPintado: Array<{ html: string; nodos: Node[] }> = [];
  let avisoPintado = "";
  let guiaPintada = "";
  /** Cuántos mensajes hay ya en pantalla: solo los que pasen de ahí entran con el fundido del sistema. */
  let mensajesPintados = 0;

  /** La guía vive fuera de `#hilo` (que es una región en vivo): no se anuncia en cada carga, y se repinta solo si cambia. */
  function pintarGuia(contenido: string): void {
    if (contenido === guiaPintada) return;
    regionGuia.innerHTML = contenido;
    guiaPintada = contenido;
  }

  /** Las primeras `mensajes` partes son mensajes; el resto (borrador, tarjeta, error, opciones) no se anima. */
  function pintarPartes(region: HTMLElement, partes: string[], mensajes: number): void {
    let i = 0;
    while (i < partes.length && i < hiloPintado.length && hiloPintado[i]?.html === partes[i]) i += 1;
    for (const vieja of hiloPintado.splice(i)) for (const nodo of vieja.nodos) nodo.parentNode?.removeChild(nodo);
    for (const [desde, nueva] of partes.slice(i).entries()) {
      const plantilla = document.createElement("template");
      plantilla.innerHTML = nueva;
      const nodos = Array.from(plantilla.content.childNodes);
      region.append(plantilla.content);
      hiloPintado.push({ html: nueva, nodos });
      // La clase va al nodo ya insertado, nunca al HTML guardado: si no, el siguiente repintado vería una diferencia,
      // volvería a dibujar el mensaje y el lector de pantalla lo anunciaría otra vez.
      const indice = i + desde;
      if (indice >= mensajesPintados && indice < mensajes) for (const nodo of nodos) if (nodo instanceof Element) nodo.classList.add("is-new");
    }
    mensajesPintados = mensajes;
  }

  /** Vacía el hilo (p. ej. al cargarlo o al fallar la carga) y olvida lo pintado. */
  function vaciarHilo(): void {
    regionHilo.innerHTML = "";
    hiloPintado = [];
    mensajesPintados = 0;
  }

  function pintarHilo(): void {
    if (!hilo) return;
    const v = vistaDeHilo(hilo);
    // El aviso de emergencia es `role="alert"`: se vuelve a pintar solo si cambió, para que no se reanuncie en cada envío.
    const aviso = v.aviso ? avisoFijo(v.aviso).valor : "";
    if (aviso !== avisoPintado) {
      regionAviso.innerHTML = aviso;
      avisoPintado = aviso;
    }
    const partes: Seguro[] = v.mensajes.map((m) => mensajeChat(m));
    if (v.borrador) {
      partes.push(
        html`<div class="card tarjeta-borrador-chat"><div class="row tarjeta-estado__fila">${icono("file-text")}<span class="t-strong">Borrador de tu solicitud</span><span class="t-id texto-apagado">${v.borrador.referencia}</span></div><div class="row tarjeta-borrador-chat__pie">${pastilla({ tono: "info", icono: "clock", texto: "Esperando a la mesa de TI" })}<button type="button" class="link" aria-haspopup="dialog" data-accion="abrir-borrador">Abrir borrador</button></div></div>`,
      );
    } else if (v.tarjeta) partes.push(tarjetaEstado(v.tarjeta));
    // SDD 015: offered only when the server says the model failed.
    if (hilo.datos.formularioDisponible) partes.push(html`<p class="note sin-margen aviso-formulario">${icono("file-text", "16")}<span>Ariadna no está disponible. <a class="link" href="/formulario/${idHilo}">Llenar la solicitud a mano</a></span></p>`);
    if (errorDeEnvio) partes.push(html`<p class="note sin-margen" role="alert">${icono("octagon-alert", "16")}${errorDeEnvio === "interrumpido" ? AVISO_INTERRUMPIDO : "No pudimos enviar tu mensaje. Inténtalo de nuevo."}</p>`);
    partes.push(opcionesRespuesta(v.cerrado || v.trabajando ? [] : v.opciones));
    pintarGuia(v.mensajes.length === 0 && !v.cerrado ? guiaDeChatNuevo().valor : "");
    pintarPartes(regionHilo, partes.map((p) => p.valor), v.mensajes.length);
  }

  /** El bloque del campo se desliza desde donde estaba en vez de saltar (desviación aprobada, SDD 014 Q-7b). */
  function deslizando(repintar: () => void): void {
    const antes = regionCompositor.getBoundingClientRect().top;
    repintar();
    const salto = antes - regionCompositor.getBoundingClientRect().top;
    if (salto === 0 || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const sistema = getComputedStyle(document.documentElement);
    regionCompositor.animate([{ transform: `translateY(${salto}px)` }, { transform: "none" }], {
      duration: parseFloat(sistema.getPropertyValue("--duration-micro")),
      easing: sistema.getPropertyValue("--easing-out").trim(),
    });
  }

  function pintarCompositorCompleto(): void {
    const foco = document.activeElement?.id === "mensaje";
    // La región que anuncia el estado de Ariadna se conserva: si se recreara justo antes de escribir en ella,
    // el lector de pantalla podría no anunciar el cambio.
    const salidaVieja = regionCompositor.querySelector("output");
    // La banda se vuelve a crear en cada repintado: se respeta si la persona la plegó y solo se funde al aparecer.
    const bandaVieja = regionCompositor.querySelector<HTMLDetailsElement>("details.banda");
    const abierta = bandaVieja?.open ?? true;
    regionCompositor.innerHTML = html`${compositor(estadoCompositor())}${fase ? bandaTareas({ fase, segundos, abierta }) : ""}`.valor;
    if (!bandaVieja) regionCompositor.querySelector(".banda")?.classList.add("is-new");
    if (salidaVieja) regionCompositor.querySelector("output")?.replaceWith(salidaVieja);
    if (foco) q<HTMLTextAreaElement>("#mensaje").focus();
  }

  /** Repinta solo la barra y los adjuntos: el textarea conserva el foco y el cursor mientras se escribe. */
  function pintarBarra(): void {
    const e = estadoCompositor();
    const barra = regionCompositor.querySelector('[data-region="barra"]');
    const adj = regionCompositor.querySelector('[data-region="adjuntos"]');
    if (barra) barra.innerHTML = barraCompositor(e).valor;
    if (adj) adj.innerHTML = adjuntosCompositor(e).valor;
  }

  function anunciar(mensaje: string): void {
    const salida = regionCompositor.querySelector("output");
    if (salida) salida.textContent = mensaje;
  }

  function iniciarReloj(): void {
    segundos = 0;
    fase = "evaluando";
    temporizador && clearInterval(temporizador);
    temporizador = setInterval(() => {
      segundos += 1;
      const el = regionCompositor.querySelector("[data-segundos]");
      if (el) el.textContent = String(segundos);
    }, 1000);
  }
  function detenerReloj(): void {
    if (temporizador) clearInterval(temporizador);
    temporizador = null;
  }

  // Al repintar el hilo o el compositor desaparece el botón o la opción que tenía el foco: sin esto cae a «body».
  const focoEnHiloOCompositor = (): boolean => regionHilo.contains(document.activeElement) || regionCompositor.contains(document.activeElement);
  function devolverFocoAlCampo(estaba: boolean): void {
    const campo = q<HTMLTextAreaElement>("#mensaje");
    if (estaba && (document.activeElement === document.body || document.activeElement === null) && !campo.disabled) campo.focus();
  }

  async function enviar(contenido: string): Promise<void> {
    if (!hilo || trabajando()) return;
    const limpio = contenido.trim();
    if (motivoEnvioDeshabilitado({ texto: limpio, cerrado: vistaDeHilo(hilo).cerrado })) return;
    const focoAlEnviar = focoEnHiloOCompositor();
    errorDeEnvio = false;
    const adjuntos = adjunto ? [adjunto] : undefined;
    // El mensaje del usuario aparece al instante; la respuesta del servicio reemplaza el hilo completo.
    const antes = hilo;
    hilo = aplicarEvento({ ...hilo, mensajes: [...hilo.mensajes, crearMensaje("usuario", fragmentosDeTexto(limpio))], opciones: [] }, { tipo: "mensaje_enviado" });
    texto = "";
    adjunto = undefined;
    control = new AbortController();
    iniciarReloj();
    deslizando(() => {
      pintarHilo();
      pintarCompositorCompleto();
    });
    devolverFocoAlCampo(focoAlEnviar);
    anunciar(ANUNCIO_EVALUANDO);
    const mio = control;
    try {
      const respuesta = await api.enviarMensaje(idHilo, limpio, { adjuntos, signal: mio.signal });
      if (!vivo || control !== mio) return;
      hilo = aplicarEvento(hilo, { tipo: "respuesta", hilo: respuesta });
      fase = "listo";
    } catch (e) {
      if (!vivo || control !== mio) return;
      // Detener o fallar devuelve el hilo al estado anterior; el texto del usuario no se pierde.
      hilo = aplicarEvento(antes, { tipo: "detenido" });
      fase = null;
      if (!(e instanceof DOMException && e.name === "AbortError") && e instanceof ErrorDeApi) {
        errorDeEnvio = e.codigoServidor === "hilo_interrumpido" ? "interrumpido" : "generico";
        // Lo que se escribió durante la espera no se reemplaza (Q-35): el mensaje fallido va antes, para no perderlo.
        texto = texto.trim() === "" ? limpio : `${limpio}\n${texto}`;
      }
    }
    detenerReloj();
    control = null;
    const focoAlTerminar = focoEnHiloOCompositor();
    deslizando(() => {
      pintarHilo();
      pintarCompositorCompleto();
    });
    devolverFocoAlCampo(focoAlTerminar);
    if (fase === "listo") anunciar(ANUNCIO_LISTO);
  }

  function detener(): void {
    if (!api.capacidades.detener || !trabajando() || !control) return;
    const c = control;
    control = null;
    c.abort();
    void api.detener(idHilo);
    if (hilo) hilo = aplicarEvento({ ...hilo, mensajes: hilo.mensajes }, { tipo: "detenido" });
    fase = null;
    detenerReloj();
    pintarHilo();
    pintarCompositorCompleto();
    q<HTMLTextAreaElement>("#mensaje").focus();
  }

  // ---- ventana de solo lectura (A2-Usuario) ----
  async function abrirBorrador(): Promise<void> {
    const referencia = hilo?.datos.referencia;
    if (!referencia) return;
    const b = await api.leerBorrador(referencia);
    if (!b || !vivo) return;
    regionVentana.innerHTML = ventanaModal({
      tituloId: "dlg-t",
      encabezado: html`<div class="row">${pastilla({ tono: "info", icono: "clock", texto: "Esperando a la mesa de TI" })}</div><h2 id="dlg-t" class="t-title sin-margen">Tu borrador</h2><p class="t-meta sin-margen">Solo lectura. La mesa de TI decide si se registra, en un máximo de 24 h.</p>`,
      cuerpo: cuerpoBorrador(b, "Prioridad estimada"),
      pie: html`<div class="ventana__pie"><p class="note sin-margen ventana__nota">${icono("info", "16")}Te avisaremos cuando la mesa decida.</p><div class="row ventana__acciones">${boton({ variante: "secondary", texto: "Cerrar", extra: { "data-accion": "cerrar" } })}</div></div>`,
    }).valor;
    desactivarModal = activarModal({
      dialogo: q('[role="dialog"]'),
      fondo,
      alCerrar: cerrarBorrador,
      devolverFoco: () => contenedor.querySelector<HTMLElement>('[data-accion="abrir-borrador"]'),
    });
  }
  function cerrarBorrador(): void {
    desactivarModal?.();
    desactivarModal = null;
    regionVentana.innerHTML = "";
  }

  // ---- eventos ----
  const alHacerClic = (e: MouseEvent) => {
    const objetivo = e.target as HTMLElement;
    const opcion = objetivo.closest<HTMLElement>("[data-opcion]")?.dataset.opcion;
    // Las pastillas de respuesta usan la MISMA ruta de envío que el texto escrito.
    if (opcion) return void enviar(opcion);
    const accion = objetivo.closest<HTMLElement>("[data-accion]");
    switch (accion?.dataset.accion) {
      case "entender-aviso":
        // Se recuerda solo al cerrarlo: si no se puede guardar, la próxima visita se muestra otra vez.
        recordarAvisoDeDatos(reloj);
        avisoDeDatosCerrado = true; // aunque no se pueda guardar, «Reintentar» no lo vuelve a mostrar en esta visita
        regionAvisoDatos.innerHTML = "";
        return q<HTMLTextAreaElement>("#mensaje").focus();
      case "reintentar-hilo":
        q("#chat-t").focus();
        return void cargarHilo();
      case "volver":
        // Q-29: a la pantalla anterior de la app; sin historial interno, al inicio (la mesa ya es solo del rol TI).
        return hayHistorialInterno() ? volver() : navegar("/inicio");
      case "abrir-borrador":
        return void abrirBorrador();
      case "cerrar":
        return cerrarBorrador();
      case "enviar":
        if (accion.getAttribute("aria-disabled") === "true") return;
        return void enviar(texto);
      case "detener":
        return detener();
      case "adjuntar":
        if (accion.getAttribute("aria-disabled") === "true") return;
        return q<HTMLInputElement>("#archivo").click();
      case "quitar-adjunto":
        adjunto = undefined;
        pintarBarra();
        return q('[data-accion="adjuntar"]').focus();
    }
  };
  const alEscribir = (e: Event) => {
    if ((e.target as HTMLElement).id !== "mensaje") return;
    texto = (e.target as HTMLTextAreaElement).value;
    pintarBarra();
  };
  const alTeclear = (e: KeyboardEvent) => {
    if ((e.target as HTMLElement).id !== "mensaje" && e.key !== "Escape") return;
    const accion = accionDeTeclado({ key: e.key, shiftKey: e.shiftKey, isComposing: e.isComposing }, trabajando());
    if (accion === "enviar") {
      e.preventDefault();
      void enviar(texto);
    } else if (accion === "detener") {
      e.preventDefault();
      detener();
    }
  };
  const alElegirArchivo = (e: Event) => {
    const entrada = e.target as HTMLInputElement;
    if (entrada.id !== "archivo") return;
    const archivo = entrada.files?.[0];
    entrada.value = "";
    if (!archivo || !api.capacidades.adjuntar) return;
    const r = validarAdjunto(archivo);
    if (!r.ok) return anunciar(r.motivo);
    void api.adjuntar(idHilo, archivo).then((a) => {
      if (!vivo) return;
      adjunto = a.nombre;
      pintarBarra();
    });
  };
  contenedor.addEventListener("click", alHacerClic);
  contenedor.addEventListener("input", alEscribir);
  contenedor.addEventListener("keydown", alTeclear);
  contenedor.addEventListener("change", alElegirArchivo);
  // El archivo se elige con un input oculto fuera del flujo visual.
  contenedor.insertAdjacentHTML("beforeend", '<input id="archivo" type="file" accept="image/png,image/jpeg" hidden tabindex="-1">');

  async function cargarHilo(): Promise<void> {
    vaciarHilo();
    pintarGuia(cargandoConversacion().valor);
    try {
      const h = await api.leerHilo(idHilo);
      if (!vivo) return;
      hilo = h;
    } catch {
      if (!vivo) return;
      // Texto del título fuera del canvas, aprobado por Keff (preguntas abiertas del frontend, Q-33; fuera del repo).
      vaciarHilo();
      pintarGuia("");
      regionHilo.innerHTML = alerta({
        tono: "error", icono: "octagon-alert", titulo: "No pudimos cargar la conversación.", detalle: "Revisa tu conexión e inténtalo de nuevo.", role: "alert",
        accion: boton({ variante: "primary", texto: "Reintentar", icono: "rotate-cw", extra: { "data-accion": "reintentar-hilo" } }),
      }).valor;
      return;
    }
    // Un hilo que llega «procesando» muestra la banda de tareas desde el principio.
    if (vistaDeHilo(hilo).trabajando) iniciarReloj();
    pintarHilo();
    pintarCompositorCompleto();
    // Una vez al día, y junto con el campo de mensaje (así «Entendido» siempre tiene a dónde devolver el foco).
    // Si hoy ya se pulsó, o en esta visita, no vuelve; si no se puede saber, se muestra (Q-44).
    if (!avisoDeDatosCerrado && !avisoDeDatosVisto(reloj)) regionAvisoDatos.innerHTML = avisoDeDatos().valor;
  }
  q("#chat-t").focus();
  void cargarHilo();

  return {
    desmontar() {
      vivo = false;
      detenerReloj();
      control?.abort();
      desactivarModal?.();
      contenedor.removeEventListener("click", alHacerClic);
      contenedor.removeEventListener("input", alEscribir);
      contenedor.removeEventListener("keydown", alTeclear);
      contenedor.removeEventListener("change", alElegirArchivo);
    },
  };
}
