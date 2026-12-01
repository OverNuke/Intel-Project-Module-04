// Fuente CANÓNICA del esqueleto de correo a humanos (aprobación, transferencia, error).
// Un Code de n8n no puede hacer `require`: el bloque entre los marcadores se pega byte a byte en nodo_aprobacion_registro.js,
// nodo_paquete.js y nodo_errores.js. `pruebas_plantilla_correo.js` verifica que las tres copias sean idénticas a este bloque.
// Si cambias el bloque aquí, cópialo en los tres nodos (y vuelve a pegar el código del nodo en n8n).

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

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { URL_CHAT_ARIADNA, PIE_CORREO, enlaceChat, fechaCorreo, plantillaCorreo };
}
