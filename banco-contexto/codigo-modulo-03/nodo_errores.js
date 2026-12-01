// Nodo `Preparar error` del flujo `Ariadna · Errores` (FR-29). Funciones puras y AUTOCONTENIDAS: un Code de n8n no puede hacer `require`.
// Recibe la salida del Error Trigger y devuelve la fila de `errores` (workflow, nodo, mensaje_error, hora, id_mensaje, nivel_escalacion).
// V2: clasifica el error con reglas deterministas (sin modelo) y arma el aviso al nivel 1 (TI). La escalación automática a niveles superiores es de largo plazo.
// Nunca copia el `stack` y enmascara correos, credenciales, teléfonos y cadenas con forma de token (BR-9, E-6).
// `id_mensaje` queda vacío: el Error Trigger no lo trae (G-4); la ejecución va como prefijo del mensaje.
const MAX_MENSAJE = 300;

function enmascararError(valor) {
  let t = valor === null || valor === undefined ? '' : typeof valor === 'string' ? valor : String(valor);
  t = t.replace(/Bearer\s+[A-Za-z0-9._~+\/=-]+/gi, 'Bearer [CLAVE]');
  t = t.replace(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g, '[CORREO]');
  t = t.replace(/(?<![A-Za-z0-9_-])(?:AIza|sk-|ya29\.|ghp_|gho_|xox[bap]-)[A-Za-z0-9._-]{8,}/g, '[CLAVE]');
  t = t.replace(/(?<![A-Za-z0-9_-])(?=[A-Za-z0-9_-]*\d)(?=[A-Za-z0-9_-]*[A-Za-z])[A-Za-z0-9_-]{24,}(?![A-Za-z0-9_-])/g, '[CLAVE]');
  t = t.replace(/(?<!\d)\d{3,4}[\s.-]\d{3,4}[\s.-]\d{4}(?!\d)/g, '[NÚMERO]');
  t = t.replace(/(?<!\d)\d{2}\s\d{4}\s\d{4}(?!\d)/g, '[NÚMERO]');
  t = t.replace(/\d{7,}/g, '[NÚMERO]');
  return t;
}

// --- V2: clasificación determinista. El NODO manda sobre el texto: un error de un agente es de modelo aunque el texto hable de correo.
const NODOS_MODELO = ['Enrutador', 'Orquestador', 'Validador', 'Clasificador', 'Redactor', 'Gemini principal', 'Gemini respaldo'];
const NODOS_TICKET = ['Registrar', 'Crear folio', 'Actualizar folio'];
const NODOS_ESCRITURA = ['Guardar conversación', 'Cerrar conversación', 'Actualizar medición', 'Medición'];
const NODOS_CORREO = ['Enviar paquete a TI', 'Enviar transferencia a TI', 'Aprobación'];
const NODOS_EXTERNO = ['Festivos Nager.Date'];

const ACCIONES = {
  MODELO_NO_DISPONIBLE: 'revisa la cuota y el estado de Gemini; el respaldo ya se intentó. Reintenta más tarde o cambia de modelo.',
  BD_NO_GUARDA_TICKETS: 'revisa la tabla de datos del nodo indicado: los tickets o folios pueden no estar guardándose. Revisa los tickets de las últimas ejecuciones.',
  BD_LECTURA: 'revisa que la tabla exista y tenga la fila esperada (empresa, criterio, contacto). Corrige el dato y reintenta.',
  CORREO_NO_ENVIADO: 'revisa la credencial de Gmail y el destinatario; el mensaje no salió. Envíalo a mano si era un paquete o una aprobación.',
  SERVICIO_EXTERNO: 'un servicio externo no respondió; el flujo usa su valor por defecto. Reintenta más tarde.',
  DESCONOCIDO: 'error no reconocido por las reglas: abre la ejecución en Executions, diagnostica y, si se repite, agrega una regla al clasificador.',
};

function clasificarError(nodo, mensaje) {
  const n = typeof nodo === 'string' ? nodo : '';
  const m = typeof mensaje === 'string' ? mensaje : '';
  if (NODOS_MODELO.includes(n)) return { tipo: 'MODELO_NO_DISPONIBLE', severidad: 'ALTA' };
  if (NODOS_TICKET.includes(n)) return { tipo: 'BD_NO_GUARDA_TICKETS', severidad: 'CRITICA' };
  if (NODOS_ESCRITURA.includes(n)) return { tipo: 'BD_NO_GUARDA_TICKETS', severidad: 'ALTA' };
  if (/^Leer /.test(n)) return { tipo: 'BD_LECTURA', severidad: 'ALTA' };
  if (NODOS_CORREO.includes(n)) return { tipo: 'CORREO_NO_ENVIADO', severidad: 'MEDIA' };
  if (NODOS_EXTERNO.includes(n)) return { tipo: 'SERVICIO_EXTERNO', severidad: 'BAJA' };
  // Nodo no reconocido: se decide por el texto.
  if (/quota|rate.?limit|resource.?exhausted|overloaded|(?<!\d)(?:429|503)(?!\d)|gemini|generativelanguage/i.test(m)) return { tipo: 'MODELO_NO_DISPONIBLE', severidad: 'ALTA' };
  if (/data ?table|database/i.test(m)) return { tipo: 'BD_LECTURA', severidad: 'ALTA' };
  if (/gmail|recipient|smtp/i.test(m)) return { tipo: 'CORREO_NO_ENVIADO', severidad: 'MEDIA' };
  return { tipo: 'DESCONOCIDO', severidad: 'ALTA' }; // lo no reconocido nunca se esconde
}

// <plantilla-correo>
// Esqueleto único de los correos a humanos. HTML en UNA línea con estilos inline: n8n inserta `message` SIN escapar dentro de
// un <p style="white-space:pre-line">, así que un salto de línea sería visible y todo valor externo se escapa aquí (BR-10).
// Paleta de TicketGuía AI, tema grayscale (design-system/tokens/tokens.css). Sin datos de contacto ni mensajes del sistema (BR-9).
const URL_CHAT_ARIADNA = 'http://localhost:5678/webhook/ariadna/chat'; // ANDAMIO de prototipo: sustituir por la URL pública del chat
const PIE_CORREO = 'Ariadna · Mesa de ayuda de TI · Mensaje automático (prototipo)';

function enlaceChat(idHilo) {
  const id = String(idHilo === null || idHilo === undefined ? '' : idHilo).replace(/[^\w.-]/g, '');
  return URL_CHAT_ARIADNA + (id ? '?hilo=' + id : '');
}

function fechaCorreo(valor) {
  if (valor === null || valor === undefined || valor === '') return '';
  const d = new Date(valor);
  if (Number.isNaN(d.getTime())) return String(valor);
  try {
    return d.toLocaleString('es-MX', { timeZone: 'America/Mexico_City', day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false });
  } catch (e) {
    return String(valor);
  }
}

// nivel: { texto, tono } con tono = error | warning | info | success | neutral. filas: [[etiqueta, valor | [líneas]]]. ctas: [{ texto, url }].
function plantillaCorreo({ referencia, nivel, descripcion, filas, ctas, pie }) {
  const F = 'font-family:Arial,Helvetica,sans-serif;';
  const INK = '#18181b', MUTED = '#55555f', HAIRLINE = '#e4e4e7', CONTAINER = '#ebebed', ACCENT = '#1c1c21', ON_ACCENT = '#ffffff';
  const ESTADO = { error: ['#b42318', '#fdecea'], warning: ['#8a5300', '#fff4db'], info: ['#1d5aa6', '#eaf2fc'], success: ['#1c7341', '#e9f6ee'], neutral: ['#4e4e58', '#efeff1'] };
  const lim = (s) => String(s === null || s === undefined ? '' : s).replace(/\s+/g, ' ').trim();
  const esc = (s) => lim(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const sp = (px) => '<div style="height:' + px + 'px;line-height:' + px + 'px;font-size:0;">&nbsp;</div>';
  const regla = sp(24) + '<div style="height:1px;line-height:1px;font-size:0;background:' + HAIRLINE + ';">&nbsp;</div>' + sp(24);

  const tono = nivel && ESTADO[nivel.tono] ? ESTADO[nivel.tono] : ESTADO.neutral;
  const pastilla = nivel && lim(nivel.texto)
    ? '<td align="right" style="' + F + 'vertical-align:middle;white-space:nowrap;padding-left:12px;"><span style="display:inline-block;background:' + tono[1] + ';color:' + tono[0] + ';font-size:12px;font-weight:700;padding:5px 12px;border-radius:999px;">' + esc(nivel.texto) + '</span></td>'
    : '';
  const cabecera = '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;text-align:left;"><tr>'
    + '<td style="' + F + 'font-size:17px;line-height:1.35;font-weight:700;color:' + INK + ';vertical-align:middle;">' + esc(referencia) + '</td>' + pastilla + '</tr></table>';

  const botones = (Array.isArray(ctas) ? ctas : [])
    .filter((c) => c && /^https?:\/\//i.test(lim(c.url)) && lim(c.texto))
    .map((c) => '<a href="' + esc(c.url) + '" style="display:inline-block;text-decoration:none;background:' + ACCENT + ';color:' + ON_ACCENT + ';' + F + 'font-size:14px;font-weight:700;padding:13px 26px;border-radius:6px;margin:0 8px 0 0;">' + esc(c.texto) + '</a>')
    .join('');

  const desc = '<div style="' + F + 'text-align:left;font-size:14px;line-height:1.6;color:' + INK + ';">' + esc(descripcion) + '</div>';

  // Varias líneas: un <div> por línea. Un <br> no sobrevive al envío (llega como salto de texto y el <td> lo colapsa).
  const valor = (v) => (Array.isArray(v) ? v.map(esc).filter(Boolean).map((l) => '<div style="margin:0 0 4px 0;">' + l + '</div>').join('') : esc(v));
  const lineas = (Array.isArray(filas) ? filas : []).filter((f) => Array.isArray(f) && valor(f[1]) !== '');
  const tabla = '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;text-align:left;">'
    + lineas.map(([k, v], i) => '<tr><td style="' + F + 'width:34%;font-size:13px;color:' + MUTED + ';padding:13px 12px 13px 0;' + (i ? 'border-top:1px solid ' + HAIRLINE + ';' : '') + 'vertical-align:top;">' + esc(k) + '</td><td style="' + F + 'font-size:14px;line-height:1.45;color:' + INK + ';padding:13px 0;' + (i ? 'border-top:1px solid ' + HAIRLINE + ';' : '') + 'vertical-align:top;">' + valor(v) + '</td></tr>').join('')
    + '</table>';

  const piePanel = '<div style="' + F + 'text-align:left;font-size:12px;line-height:1.6;color:' + MUTED + ';background:' + CONTAINER + ';padding:14px 16px;border-radius:6px;">' + esc(pie === undefined ? PIE_CORREO : pie) + '</div>';

  return cabecera
    + (botones ? regla + '<div style="text-align:left;">' + botones + '</div>' : '')
    + regla + desc
    + (lineas.length ? regla + tabla : '')
    + sp(24) + piePanel;
}
// </plantilla-correo>

// Aviso al nivel 1 (TI). Recibe la fila ya enmascarada, así que el asunto y el cuerpo no llevan PII ni secretos (BR-9, E-6).
// `ejecucion` = { id, url } del Error Trigger. El correo (`cuerpo_html`) NO lleva `mensaje_error` ni la acción sugerida: solo tipo, nodo y el botón a la ejecución.
function armarAviso(fila, ejecucion) {
  const f = fila && typeof fila === 'object' ? fila : {};
  const ej = ejecucion && typeof ejecucion === 'object' ? ejecucion : {};
  const c = clasificarError(f.nodo, f.mensaje_error);
  const asunto = '[Ariadna · ERROR · ' + c.severidad + '] ' + c.tipo + (f.nodo ? ' en ' + f.nodo : '');
  const cuerpo = [
    'tipo: ' + c.tipo,
    'severidad: ' + c.severidad,
    'workflow: ' + (f.workflow || ''),
    'nodo: ' + (f.nodo || ''),
    'hora: ' + (f.hora || ''),
    'mensaje: ' + (f.mensaje_error || ''),
    'nivel_escalacion: 1 (TI)',
    'acción sugerida: ' + ACCIONES[c.tipo],
  ].join('\n');
  const idEj = String(ej.id === null || ej.id === undefined ? '' : ej.id).replace(/[^\w-]/g, '');
  const tono = c.severidad === 'CRITICA' || c.severidad === 'ALTA' ? 'error' : c.severidad === 'MEDIA' ? 'warning' : 'neutral';
  const cuerpo_html = plantillaCorreo({
    referencia: idEj ? 'Error · Ejecución #' + idEj : 'Error del sistema',
    nivel: { texto: 'Severidad ' + c.severidad, tono },
    descripcion: 'Un flujo de Ariadna falló y requiere revisión de TI. Abre la ejecución para ver el detalle.',
    filas: [
      ['Ocurrió', fechaCorreo(f.hora)],
      ['Tipo', c.tipo.replace(/_/g, ' ').toLowerCase().replace(/^./, (x) => x.toUpperCase())],
      ['Nodo', f.nodo],
      ['Flujo', f.workflow],
      ['Escalamiento', 'Nivel 1 (TI)'],
    ],
    ctas: [{ texto: 'Abrir ejecución en n8n', url: ej.url }],
  });
  return { asunto, cuerpo, cuerpo_html, tipo: c.tipo, severidad: c.severidad };
}

function filaDeError(evento, hora) {
  const e = evento && typeof evento === 'object' ? evento : {};
  const ex = e.execution && typeof e.execution === 'object' ? e.execution : {};
  const wf = e.workflow && typeof e.workflow === 'object' ? e.workflow : {};
  const err = ex.error;
  const crudo = err && typeof err === 'object' ? err.message : err; // solo el mensaje; el `stack` no se lee
  const id = ex.id === null || ex.id === undefined ? '' : String(ex.id).replace(/[^\w-]/g, '');
  const prefijo = id ? '[ejecución ' + id + '] ' : '';
  const nodo = enmascararError(ex.lastNodeExecuted);
  const texto = enmascararError(crudo);
  const c = clasificarError(nodo, texto);
  const mensaje = (prefijo + '[' + c.tipo + '] ' + texto).slice(0, MAX_MENSAJE);
  return {
    workflow: enmascararError(wf.name),
    nodo: nodo,
    mensaje_error: mensaje,
    hora: hora,
    id_mensaje: '',
    nivel_escalacion: 1, // nace en el nivel 1 (TI); la escalación automática es de largo plazo
  };
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { enmascararError, filaDeError, clasificarError, armarAviso };
}

// En n8n: Code node `Preparar error` (viene de `Errores`, el Error Trigger).
if (typeof $input !== 'undefined') {
  const evento = $input.first().json;
  const fila = filaDeError(evento, new Date().toISOString());
  const ex = evento && evento.execution && typeof evento.execution === 'object' ? evento.execution : {};
  return [{ json: { ...fila, ...armarAviso(fila, { id: ex.id, url: ex.url }) } }];
}
