// Landing pública (P1): qué hace Ariadna, cómo funciona y qué cuida. Lleva a «Inicia sesión».
// Las imágenes del producto aún no existen: se muestran espacios marcados «pendiente» (sistema v1.5, decisión 8).
import { html, type Seguro } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import type { PantallaMontada } from "../core/router.ts";
import { COMO_MEDIMOS } from "../domain/textos.ts";

const FRENAN: ReadonlyArray<[string, string]> = [
  ["signpost", "Se clasifica mal o llega al área equivocada"],
  ["file-text", "Faltan datos o hay errores en los documentos"],
  ["circle-dashed", "La solicitud está incompleta en el sistema"],
  ["key-round", "No se tienen los permisos necesarios"],
];
const PASOS: ReadonlyArray<[string, string]> = [
  ["Qué pasa", "Cuéntanos qué pasa con tus palabras"],
  ["Detalles", "Responde dos preguntas sencillas"],
  ["Adjuntos", "Agrega una captura si la tienes"],
  ["Revisión", "Revisa todo antes de enviar"],
  ["Enviado", "Queda registrado con su constancia"],
];
const CUIDA: ReadonlyArray<[string, string]> = [
  ["message-square-text", "Lenguaje claro y un paso a la vez"],
  ["list-checks", "Solo pide los datos necesarios"],
  ["shield-check", "No decide por ti ni otorga permisos"],
  ["file-check", "Deja constancia de lo que revisó"],
];
const OBSERVAMOS: ReadonlyArray<[string, string, string]> = [
  ["7 pasos", "list-checks", "en el proceso observado"],
];

const logo = (): Seguro => html`<span class="ar-logo" role="img" aria-label="Espacio reservado para el logo">${icono("image")}</span>`;
const marca = (): Seguro => html`<div class="lp-brand-row">${logo()}<div class="lp-brand"><span class="wordmark">Ariadna</span><span class="t-meta">Tu guía para solicitudes de TI</span></div></div>`;
const espacioDeImagen = (clase: string, etiqueta: string, titulo: string, ejemplo: string): Seguro =>
  html`<div class="ar-ph ${clase}" role="img" aria-label="${etiqueta}">${icono("image", "24")}<p class="t-label">${titulo}</p><p class="t-meta">${ejemplo} · pendiente</p></div>`;

export function montarLanding(contenedor: HTMLElement): PantallaMontada {
  contenedor.innerHTML = html`<div class="pagina pagina--publica"><div class="lp">
<header class="lp-head">${marca()}<nav class="lp-nav" aria-label="Principal"><a class="link" href="#como-funciona">Cómo funciona</a><a class="link" href="#que-cuida">Qué cuida</a><a class="btn btn-secondary" href="/acceso">Iniciar sesión</a></nav></header>
<main class="lp-main">
<section class="lp-hero" aria-labelledby="hero-t"><div class="lp-hero-text"><h1 class="t-greeting sin-margen" id="hero-t">Te acompañamos a preparar tu solicitud de TI</h1><p class="t-body sin-margen">Ariadna te hace preguntas breves, revisa que no falte nada y te dice a dónde va tu solicitud, antes de enviarla.</p><div class="lp-hero-actions"><a class="btn btn-primary" href="/acceso">Iniciar sesión</a><a class="link" href="#como-funciona">Ver cómo funciona</a></div></div>${espacioDeImagen("ar-ph--hero", "Espacio reservado para una imagen del producto", "Imagen del producto", "Por ejemplo, la conversación con Ariadna")}</section>
<section class="lp-sec" aria-labelledby="frena-t"><h2 class="t-section sin-margen" id="frena-t">Lo que suele frenar una solicitud</h2><ul class="grid-4 lista-limpia">${FRENAN.map(([i, t]) => html`<li class="card lp-item">${icono(i)}<span>${t}</span></li>`)}</ul><p class="t-meta sin-margen">Ariadna no reemplaza las firmas ni arregla fallas del sistema.</p></section>
<section class="lp-sec" id="como-funciona" aria-labelledby="como-t"><h2 class="t-section sin-margen" id="como-t">Cómo funciona</h2><div class="band"><ol class="stepper stepper--full lp-steps lista-limpia" aria-label="Cómo funciona, en cinco pasos">${PASOS.map(([etiqueta, texto], n) => html`<li class="step"><span class="step-node">${icono("circle")}</span><span class="step-text"><span class="step-label"><span class="step-num">${n + 1}</span> ${etiqueta}</span><span class="step-state">${texto}</span></span></li>`)}</ol></div></section>
<section class="lp-sec" id="que-cuida" aria-labelledby="cuida-t"><h2 class="t-section sin-margen" id="cuida-t">Qué cuida</h2><div class="grid-split lp-care">${espacioDeImagen("ar-ph--care", "Espacio reservado para una imagen de apoyo", "Imagen de apoyo", "Por ejemplo, la confirmación antes de enviar")}<div class="lp-care-main"><ul class="lp-grid-2 lista-limpia">${CUIDA.map(([i, t]) => html`<li class="card lp-item">${icono(i)}<span>${t}</span></li>`)}</ul><div class="inverted lp-inv">${icono("user-check")}<p class="t-section sin-margen">Antes de enviar, siempre confirmas tú. Si hay dudas, una persona de TI continúa contigo.</p></div></div></div></section>
<section class="lp-sec" aria-labelledby="obs-t"><h2 class="t-section sin-margen" id="obs-t">Lo que observamos</h2><p class="t-meta sin-margen" id="obs-nota">Estimaciones de un estudio en una sola organización; no son resultados de Ariadna</p><ul class="grid-3 lista-limpia" aria-describedby="obs-nota">${OBSERVAMOS.map(([valor, i, texto]) => html`<li class="card tile lp-obs"><span class="t-metric">${valor}</span>${icono(i)}<span class="t-meta lp-sub">${texto}</span></li>`)}</ul></section>
<section class="band lp-close" aria-labelledby="cierre-t"><h2 class="t-section sin-margen" id="cierre-t">Empieza cuando quieras</h2><a class="btn btn-secondary" href="/acceso">Iniciar sesión</a></section>
</main>
<footer class="lp-foot">${marca()}<p class="t-meta sin-margen">Proyecto académico. Solo datos sintéticos.</p><p class="t-meta sin-margen">Ariadna no está afiliada a BMC Software. Remedy es marca de BMC Software.</p><p class="sin-margen"><a class="link" href="/como-medimos">${COMO_MEDIMOS.titulo}</a></p></footer>
</div></div>`.valor;
  return { desmontar: () => undefined };
}
