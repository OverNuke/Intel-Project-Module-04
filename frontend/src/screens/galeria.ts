// Galería de componentes (`/dev/galeria`). SOLO EN DESARROLLO: `main.ts` la registra únicamente con
// `import.meta.env.DEV`, así que no entra al paquete de producción (hay una prueba que lo comprueba).
// Cada sección lleva `data-componente="<nombre>"` y muestra los estados que documenta el encabezado del componente;
// la prueba de axe corre sobre cada sección por separado.
import "../styles/galeria.css";
import type { Api } from "../api/api.ts";
import { alerta } from "../components/alerta.ts";
import { avisoFijo } from "../components/aviso-fijo.ts";
import { bandaTareas } from "../components/banda-tareas.ts";
import { boton, botonIcono } from "../components/boton.ts";
import { cuerpoBorrador } from "../components/borrador.ts";
import { campoLectura, grupoLectura } from "../components/campo.ts";
import { chip, marcaDeDato } from "../components/chip.ts";
import { compositor, type EstadoCompositor } from "../components/composer.ts";
import { estadoVacio } from "../components/estado-vacio.ts";
import { etiquetaAsistente } from "../components/etiqueta-asistente.ts";
import { filasDatos } from "../components/fila-datos.ts";
import { mensajeChat } from "../components/mensaje.ts";
import { opcionesRespuesta } from "../components/opciones-respuesta.ts";
import { pastilla, pastillaPorAprobar, pastillaPrioridad } from "../components/pastilla.ts";
import { pastillaSla } from "../components/sla.ts";
import { tablaSolicitudes, tarjetasSolicitudes } from "../components/tabla-solicitudes.ts";
import { tarjeta } from "../components/tarjeta.ts";
import { tarjetaEstado } from "../components/tarjeta-estado.ts";
import { tooltip } from "../components/tooltip.ts";
import { ventanaModal } from "../components/ventana-modal.ts";
import { html, type Seguro } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import { MINUTO_MS, HORA_MS, MARCAS, PRIORIDADES, vistaDeHilo, type Hilo, type Resultado } from "../domain/index.ts";
import { ICONOS_PENDIENTES_DE_APROBACION } from "../core/icono.ts";
import { SIMBOLOS_PENDIENTES } from "../icons/simbolos-pendientes.ts";
import { SIMBOLOS_SISTEMA } from "../icons/simbolos-sistema.ts";
import { FOLIO_DE_EJEMPLO, hilosDeEjemplo } from "../fixtures/hilos.ts";
import type { PantallaMontada } from "../core/router.ts";
import { tarjetaDeResultado } from "./mesa-resultado.ts";
import { NOMBRES_DE_COMPONENTES } from "./galeria-nombres.ts";

type Nombre = (typeof NOMBRES_DE_COMPONENTES)[number];

const seccion = (nombre: Nombre, titulo: string, cuerpo: Seguro): Seguro =>
  html`<section class="galeria__componente" data-componente="${nombre}" aria-labelledby="g-${nombre}"><h2 id="g-${nombre}" class="t-section sin-margen">${titulo}</h2>${cuerpo}</section>`;
const estado = (rotulo: string, cuerpo: Seguro): Seguro => html`<div class="galeria__estado"><span class="t-meta">${rotulo}</span>${cuerpo}</div>`;

const ESTADOS_DEL_CAMPO: ReadonlyArray<{ rotulo: string; campo: EstadoCompositor; banda?: { fase: "evaluando" | "listo"; segundos: number } }> = [
  { rotulo: "En reposo", campo: { texto: "", cerrado: false, trabajando: false, chatOculto: false } },
  { rotulo: "Con texto y adjunto", campo: { texto: "No puedo conectarme a la VPN desde ayer.", cerrado: false, trabajando: false, chatOculto: false, adjunto: "captura-vpn.png" } },
  { rotulo: "Ariadna trabajando", campo: { texto: "", cerrado: false, trabajando: true, chatOculto: false }, banda: { fase: "evaluando", segundos: 4 } },
  { rotulo: "Listo", campo: { texto: "", cerrado: false, trabajando: false, chatOculto: false }, banda: { fase: "listo", segundos: 6 } },
  { rotulo: "Hilo cerrado", campo: { texto: "", cerrado: true, trabajando: false, chatOculto: false } },
  { rotulo: "Chat oculto", campo: { texto: "", cerrado: false, trabajando: false, chatOculto: true } },
];

export async function montarGaleria(contenedor: HTMLElement, api: Api): Promise<PantallaMontada> {
  const [lista, borrador] = await Promise.all([api.listarPorAprobar(), api.leerBorrador("PROV-0039")]);
  const ahora = Date.now();
  const hilos: Map<string, Hilo> = hilosDeEjemplo();
  const hilo = (id: string): Hilo => hilos.get(id) as Hilo;
  const vista = (id: string) => vistaDeHilo(hilo(id));
  let n = 0;
  const idUnico = (base: string) => `${base}-${++n}`;

  const secciones: Seguro[] = [
    seccion("tooltip", "Tooltip", html`<div class="row">${estado("Al pasar el cursor o enfocar", html`<button type="button" class="btn btn-secondary"${tooltip("Texto de ayuda")}>Con tooltip</button>`)}${estado("Anclado al final", html`<button type="button" class="btn btn-secondary"${tooltip("Anclado al final", "end")}>Fin</button>`)}</div>`),
    seccion("boton", "Botón", html`<div class="row">${boton({ variante: "primary", texto: "Primario", icono: "check" })}${boton({ variante: "secondary", texto: "Secundario" })}${boton({ variante: "ghost", texto: "Fantasma", icono: "arrow-left" })}${boton({ variante: "primary", texto: "Deshabilitado", motivoDeshabilitado: "Falta un dato" })}${botonIcono({ etiqueta: "Cerrar", icono: "x" })}</div>`),
    seccion("pastilla", "Pastilla", html`<div class="row">${PRIORIDADES.map((p) => pastillaPrioridad(p))}${pastillaPorAprobar()}${pastilla({ tono: "success", icono: "circle-check", texto: "Registrada" })}${pastilla({ tono: "neutral", icono: "circle-x", texto: "Rechazada" })}</div>`),
    seccion("sla", "Vence en", html`<div class="row">${estado("Urgente", pastillaSla(30 * MINUTO_MS))}${estado("Atención", pastillaSla(2 * HORA_MS))}${estado("Resto", pastillaSla(9 * HORA_MS))}${estado("Vencido", pastillaSla(-MINUTO_MS))}</div>`),
    seccion("chip", "Chip y marcas de datos", html`<div class="row">${chip("captura-vpn.png")}${MARCAS.map((m) => marcaDeDato(m))}</div>`),
    seccion("etiqueta-asistente", "Etiqueta del asistente", html`${etiquetaAsistente()}`),
    seccion("tarjeta", "Tarjeta", tarjeta(html`<p class="t-body sin-margen">Contenido de la tarjeta</p>`, "tarjeta-estado")),
    seccion("fila-datos", "Filas de datos", filasDatos([{ icono: "ticket", etiqueta: "Folio", valor: FOLIO_DE_EJEMPLO }, { icono: "gauge", etiqueta: "Prioridad", valor: pastillaPrioridad("Alta") }])),
    seccion("campo", "Campo de lectura", html`${campoLectura({ id: idUnico("g-campo"), etiqueta: "Resumen", valor: "Carpeta compartida sin acceso", delAsistente: true })}${grupoLectura({ id: idUnico("g-grupo"), etiqueta: "Descripción", contenido: html`<p class="sin-margen">Texto de la descripción</p>` })}`),
    seccion("mensaje", "Mensaje", html`<div class="hilo">${vista("seguimiento").mensajes.map((m) => mensajeChat(m))}${mensajeChat({ id: "g1", autor: "usuario", contenido: ["Mi contraseña es ", { marca: "CLAVE" }, "."] })}${vista("confidencial").mensajes.map((m) => mensajeChat(m))}</div>`),
    seccion("aviso-fijo", "Aviso fijo", html`<div class="hilo">${avisoFijo(vista("emergencia").aviso as NonNullable<ReturnType<typeof vista>["aviso"]>)}${avisoFijo(vista("escalamiento").aviso as NonNullable<ReturnType<typeof vista>["aviso"]>)}</div>`),
    seccion("opciones-respuesta", "Opciones de respuesta", opcionesRespuesta(hilo("seguimiento").opciones)),
    seccion("tarjeta-estado", "Tarjeta de estado", html`<div class="hilo">${[vista("en-revision"), vista("rechazada"), vista("aprobada")].map((v) => (v.tarjeta ? tarjetaEstado(v.tarjeta) : ""))}</div>`),
    seccion("estado-vacio", "Estado vacío", estadoVacio("inbox", "No hay solicitudes por aprobar.")),
    seccion("alerta", "Alerta", html`<div class="hilo">${alerta({ tono: "error", icono: "octagon-alert", titulo: "No pudimos cargar las solicitudes por aprobar.", detalle: "Revisa tu conexión e inténtalo de nuevo.", accion: boton({ variante: "primary", texto: "Reintentar", icono: "rotate-cw" }) })}${alerta({ tono: "warning", icono: "triangle-alert", titulo: "¿Rechazar esta solicitud?", detalle: "El ticket no se registrará y avisaremos al usuario." })}</div>`),
    seccion("banda-tareas", "Banda de tareas", html`<div class="hilo">${estado("Evaluando", bandaTareas({ fase: "evaluando", segundos: 4 }))}${estado("Listo", bandaTareas({ fase: "listo", segundos: 6 }))}</div>`),
    // Mismo orden y mismos rótulos que el tablero B-Composer: cada estado en claro y en oscuro.
    seccion("campo-de-mensaje", "Campo de mensaje", html`<div class="galeria__celdas"><span class="t-section">Claro</span><span class="t-section">Oscuro (propuesta)</span>${ESTADOS_DEL_CAMPO.map((e, i) => {
      const celda = (oscuro: boolean) => html`<div class="galeria__celda" data-theme="azul"${oscuro ? html` data-mode="oscuro"` : ""}><span class="t-label">${e.rotulo}</span>${compositor(e.campo, idUnico(`g-mensaje-${i}`))}${e.banda ? bandaTareas(e.banda) : ""}</div>`;
      return html`${celda(false)}${celda(true)}`;
    })}</div>`),
    seccion("ventana-modal", "Ventana modal", html`<div class="galeria__modal">${ventanaModal({ tituloId: "g-dlg-t", encabezado: html`<h2 id="g-dlg-t" class="t-title sin-margen">Revisar borrador</h2>`, cuerpo: html`<p class="t-body sin-margen">Cuerpo</p>`, pie: html`<div class="ventana__pie"><div class="row ventana__acciones">${boton({ variante: "primary", texto: "Aprobar", icono: "check" })}</div></div>` })}</div>`),
    seccion("borrador", "Borrador", borrador ? cuerpoBorrador(borrador, "Prioridad") : html``),
    seccion("tabla-solicitudes", "Tabla de solicitudes", html`${tablaSolicitudes(lista, ahora, { columna: "vence", sentido: "ascendente" })}${tarjetasSolicitudes(lista, ahora)}`),
    // Mismo orden y rótulos que A3-Resultados.
    seccion("resultado-de-la-decision", "Resultado de la decisión", html`<div class="galeria__celdas">${(
      [
        ["Aprobada", { tipo: "aprobada", folio: FOLIO_DE_EJEMPLO }],
        ["Rechazada", { tipo: "rechazada" }],
        ["Llegó tarde", { tipo: "llego_tarde" }],
        ["Ya decidida", { tipo: "ya_decidida", decision: "aprobada", folio: FOLIO_DE_EJEMPLO, cuando: "Hoy · 10:42, por otra persona de la mesa" }],
      ] as ReadonlyArray<readonly [string, Resultado]>
    ).map(([rotulo, r]) => html`<section aria-label="${rotulo}" class="galeria__estado"><p class="t-label sin-margen">${rotulo}</p>${tarjetaDeResultado(r)}</section>`)}</div>`),
    seccion("iconos", "Iconos", html`<ul class="galeria__iconos">${[...Object.keys(SIMBOLOS_SISTEMA), ...Object.keys(SIMBOLOS_PENDIENTES)].map((nombre) => html`<li class="galeria__icono">${icono(nombre)}<span class="t-meta">${nombre}${ICONOS_PENDIENTES_DE_APROBACION.includes(nombre) ? " (pendiente)" : ""}</span></li>`)}</ul>`),
  ];

  contenedor.innerHTML = html`<div class="pagina"><header class="cabecera"><h1 class="t-title sin-margen">Galería de componentes</h1></header><main class="galeria"><section id="hilo" aria-label="Conversación" hidden></section>${secciones}</main></div>`.valor;
  return { desmontar() {} };
}
