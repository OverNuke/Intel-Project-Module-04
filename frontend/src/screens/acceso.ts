// «Inicia sesión» (A1) con correo y contraseña, y la tarjeta «Tu sesión expiró» (A2). El inicio con la cuenta de la
// organización (SSO) no existe en esta versión: el botón se muestra desactivado y dice por qué. No hay datos de
// demostración ni selector de cuenta: las cuentas son reales y sus claves nunca salen en pantalla.
import type { Api } from "../api/api.ts";
import { ErrorDeAcceso } from "../api/api.ts";
import { boton } from "../components/boton.ts";
import { html, type Seguro } from "../core/html.ts";
import { icono } from "../core/icono.ts";
import { navegar, type PantallaMontada } from "../core/router.ts";
import { rutaPermitida } from "../core/secciones.ts";
import { fijarSesion, hayExpirada, limpiarExpirada, tomarDestino } from "../core/sesion.ts";
import { fijarTitulo } from "../core/titulo.ts";

const CORREO_COMPLETO = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MOTIVO_SSO = "No disponible en este entorno";

interface Errores {
  correo?: string;
  clave?: string;
}

type Aviso = { tipo: "campos" } | { tipo: "datos" } | { tipo: "bloqueada"; segundos?: number } | { tipo: "red" };

function esperaLegible(segundos: number | undefined): string {
  if (segundos === undefined) return "unos minutos";
  return segundos < 60 ? `${segundos} s` : `${Math.ceil(segundos / 60)} min`;
}

const lateral = (): Seguro =>
  html`<aside class="auth-aside" aria-label="Ariadna"><div class="acc-brand"><span class="acc-logo" role="img" aria-label="Espacio reservado para el logo">${icono("image")}</span><span class="wordmark">Ariadna</span><p class="t-meta sin-margen">Tu guía para solicitudes de TI</p></div><p class="t-meta sin-margen">Proyecto académico. Solo datos sintéticos.</p></aside>`;

export function montarAcceso(contenedor: HTMLElement, api: Api): PantallaMontada {
  let expirada = hayExpirada();
  let correo = "";
  let clave = "";
  let mostrar = false;
  let olvido = false;
  let errores: Errores = {};
  let aviso: Aviso | null = null;
  let ocupado = false;
  let vivo = true;

  function tarjetaExpirada(): Seguro {
    return html`<div class="state-page"><main class="state-card" aria-labelledby="exp-t"><span class="wordmark">Ariadna</span><span class="estado-icono" aria-hidden="true">${icono("clock-alert", "24")}</span><h1 class="t-title sin-margen" id="exp-t" tabindex="-1">Tu sesión expiró</h1><p class="sin-margen">Por seguridad cerramos la sesión cuando pasa un rato sin actividad. Inicia sesión de nuevo para seguir.</p><p class="sin-margen">Lo que no habías enviado no se guardó.</p><button type="button" class="btn btn-primary" data-accion="continuar">${icono("log-in")}Iniciar sesión</button></main></div>`;
  }

  function resumen(): Seguro {
    if (!aviso) return html``;
    if (aviso.tipo === "campos") {
      const items: Seguro[] = [];
      if (errores.correo) items.push(html`<li><a class="link" href="#f-correo" data-ir="f-correo">${errores.correo}</a></li>`);
      if (errores.clave) items.push(html`<li><a class="link" href="#f-clave" data-ir="f-clave">${errores.clave}</a></li>`);
      return html`<div class="alert tone-error acc-alert" role="alert" tabindex="-1" id="resumen-errores">${icono("circle-alert")}<div class="acc-alert-body"><p class="t-strong sin-margen">Revisa lo siguiente:</p><ul>${items}</ul></div></div>`;
    }
    const texto =
      aviso.tipo === "datos"
        ? "No pudimos iniciar sesión con esos datos. Revisa el correo y la contraseña."
        : aviso.tipo === "bloqueada"
          ? `Demasiados intentos. Espera ${esperaLegible(aviso.segundos)} para volver a intentar.`
          : "No pudimos conectar con el servidor. Inténtalo de nuevo.";
    return html`<div class="alert tone-error acc-alert" role="alert" tabindex="-1" id="resumen-errores">${icono("circle-alert")}<div class="acc-alert-body"><p class="sin-margen">${texto}</p></div></div>`;
  }

  function campoCorreo(): Seguro {
    return html`<div class="field"><div class="field-head"><label class="field-label" for="f-correo">Correo institucional</label></div><div class="input-wrap">${icono("mail")}<input class="input" id="f-correo" name="correo" type="email" autocomplete="username" value="${correo}"${errores.correo ? html` aria-invalid="true" aria-describedby="f-correo-err"` : ""}></div>${errores.correo ? html`<p class="field-msg is-error" id="f-correo-err">${icono("circle-alert", "16")}${errores.correo}</p>` : ""}</div>`;
  }
  function campoClave(): Seguro {
    return html`<div class="field"><div class="field-head"><label class="field-label" for="f-clave">Contraseña</label></div><div class="acc-pass"><div class="input-wrap">${icono("lock")}<input class="input" id="f-clave" name="clave" type="${mostrar ? "text" : "password"}" autocomplete="current-password" value="${clave}"${errores.clave ? html` aria-invalid="true" aria-describedby="f-clave-err"` : ""}></div><button type="button" class="btn btn-ghost" aria-pressed="${mostrar}" aria-controls="f-clave" data-accion="mostrar">${icono(mostrar ? "eye-off" : "eye")}Mostrar</button></div>${errores.clave ? html`<p class="field-msg is-error" id="f-clave-err">${icono("circle-alert", "16")}${errores.clave}</p>` : ""}</div>`;
  }

  function pintar(): void {
    if (expirada) {
      fijarTitulo("Tu sesión expiró");
      contenedor.innerHTML = tarjetaExpirada().valor;
      contenedor.querySelector<HTMLElement>("#exp-t")?.focus();
      return;
    }
    fijarTitulo("Inicia sesión");
    contenedor.innerHTML = html`<div class="auth">${lateral()}<main class="auth-main"><a class="btn btn-ghost acc-back" href="/">${icono("arrow-left")}Volver al inicio</a><div class="auth-card"><div class="acc-head"><h1 class="t-title sin-margen" id="acceso-t" tabindex="-1">Inicia sesión</h1><p class="t-meta sin-margen">Usa tu correo institucional.</p></div>${resumen()}<div class="alert tone-info acc-alert" role="note">${icono("info")}<p class="sin-margen">Este es un entorno de práctica. No escribas datos reales.</p></div><div class="acc-sso">${boton({ variante: "secondary", texto: "Entrar con la cuenta de la organización", icono: "building-2", clase: "btn-block", motivoDeshabilitado: MOTIVO_SSO })}<p class="t-meta sin-margen">${MOTIVO_SSO}.</p></div><div class="or-divider" role="separator" aria-label="o">o</div><form class="acc-form" novalidate aria-labelledby="acceso-t">${campoCorreo()}${campoClave()}<button type="button" class="btn btn-ghost acc-forgot" aria-expanded="${olvido ? "true" : "false"}" aria-controls="olvido-nota" data-accion="olvido">¿Olvidaste tu contraseña?</button><p class="acc-note sin-margen" id="olvido-nota" role="status"${olvido ? "" : " hidden"}>Aquí no se restablecen contraseñas. Pide el cambio a la mesa de ayuda (Soporte TI).</p><button type="submit" class="btn btn-primary btn-block" aria-busy="${ocupado}">${ocupado ? "Entrando…" : "Iniciar sesión"}</button></form></div></main></div>`.valor;
  }

  function enfocar(selector: string): void {
    contenedor.querySelector<HTMLElement>(selector)?.focus();
  }

  /** Lo que escribió la persona se conserva entre repintados (sin guardarlo en ningún almacenamiento). */
  function leerCampos(): void {
    correo = contenedor.querySelector<HTMLInputElement>("#f-correo")?.value ?? correo;
    clave = contenedor.querySelector<HTMLInputElement>("#f-clave")?.value ?? clave;
  }

  function validar(): Errores {
    const e: Errores = {};
    const c = correo.trim();
    if (!c) e.correo = "Falta tu correo. Escríbelo así: nombre@alfa.example";
    else if (!CORREO_COMPLETO.test(c)) e.correo = "El correo no parece completo. Revisa que tenga @ y el dominio.";
    if (!clave) e.clave = "Falta tu contraseña. Escríbela para continuar.";
    return e;
  }

  async function enviar(): Promise<void> {
    if (ocupado) return;
    leerCampos();
    errores = validar();
    if (errores.correo || errores.clave) {
      aviso = { tipo: "campos" };
      pintar();
      enfocar("#resumen-errores");
      return;
    }
    errores = {};
    aviso = null;
    ocupado = true;
    pintar();
    try {
      const sesion = await api.iniciarSesion(correo.trim(), clave);
      if (!vivo) return;
      clave = "";
      fijarSesion(sesion);
      const destino = tomarDestino();
      navegar(destino && rutaPermitida(sesion.rol, destino) ? destino : "/inicio");
    } catch (error) {
      if (!vivo) return;
      ocupado = false;
      clave = "";
      aviso =
        error instanceof ErrorDeAcceso && error.codigo === "demasiados_intentos"
          ? { tipo: "bloqueada", ...(error.esperaSegundos !== undefined ? { segundos: error.esperaSegundos } : {}) }
          : error instanceof ErrorDeAcceso
            ? { tipo: "datos" }
            : { tipo: "red" };
      pintar();
      enfocar("#resumen-errores");
    }
  }

  contenedor.addEventListener("click", (e) => {
    const destino = e.target as HTMLElement;
    const accion = destino.closest<HTMLElement>("[data-accion]")?.dataset.accion;
    const ir = destino.closest<HTMLElement>("[data-ir]")?.dataset.ir;
    if (ir) {
      e.preventDefault();
      enfocar(`#${ir}`);
    } else if (accion === "continuar") {
      expirada = false;
      limpiarExpirada();
      pintar();
      enfocar("#acceso-t");
    } else if (accion === "mostrar") {
      leerCampos();
      mostrar = !mostrar;
      pintar();
      enfocar('[data-accion="mostrar"]');
    } else if (accion === "olvido") {
      leerCampos();
      olvido = !olvido;
      pintar();
      enfocar('[data-accion="olvido"]');
    }
  });
  contenedor.addEventListener("submit", (e) => {
    e.preventDefault();
    void enviar();
  });

  pintar();
  if (!expirada) enfocar("#acceso-t");
  return {
    desmontar: () => {
      vivo = false;
      // Si la pantalla se vuelve a montar enseguida (misma tarea), ya leyó la marca; si no, no debe quedar pendiente.
      setTimeout(limpiarExpirada, 0);
    },
  };
}
