// Pruebas del esqueleto de correo a humanos y de sus tres usos (aprobación, transferencia, error). Ejecutar: node codigo/pruebas_plantilla_correo.js
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const { plantillaCorreo, enlaceChat, fechaCorreo, PIE_CORREO } = require('./plantilla_correo.js');
const { armarCorreo } = require('./nodo_aprobacion_registro.js');
const { armarPaquete } = require('./nodo_paquete.js');
const { filaDeError, armarAviso } = require('./nodo_errores.js');

let n = 0;
function t(nombre, fn) { fn(); n++; console.log('ok  ' + nombre); }

const leer = (f) => fs.readFileSync(path.join(__dirname, f), 'utf8');
const bloque = (src) => { const a = src.indexOf('// <plantilla-correo>'); const b = src.indexOf('// </plantilla-correo>'); return a < 0 || b < 0 ? null : src.slice(a, b + '// </plantilla-correo>'.length); };
const CONTACTO = 'usuario.demo@alfa.example';

// ---------------------------------------------------------------- las copias del bloque
t('el bloque de plantilla es byte a byte el mismo en los tres nodos', () => {
  const canonico = bloque(leer('plantilla_correo.js'));
  assert.ok(canonico && canonico.length > 500);
  for (const f of ['nodo_aprobacion_registro.js', 'nodo_paquete.js', 'nodo_errores.js']) assert.strictEqual(bloque(leer(f)), canonico, 'copia distinta en ' + f);
});
t('el bloque no usa `require` ni `module` (un Code de n8n no puede)', () => {
  const b = bloque(leer('plantilla_correo.js'));
  assert.ok(!/\brequire\s*\(/.test(b) && !/\bmodule\b/.test(b));
});

// ---------------------------------------------------------------- esqueleto
const base = { referencia: 'Solicitud h-1 · ALFA-TI', nivel: { texto: 'Prioridad Alta', tono: 'warning' }, descripcion: 'Texto.', filas: [['Vence', 'hoy'], ['Resumen', 'algo']], ctas: [{ texto: 'Abrir conversación', url: 'http://localhost:5678/x' }] };
t('plantillaCorreo: una sola línea, con referencia, pastilla, botón, tabla y pie', () => {
  const h = plantillaCorreo(base);
  assert.ok(!/[\r\n]/.test(h), 'n8n lo inserta con white-space:pre-line: un salto sería visible');
  for (const frag of ['Solicitud h-1 · ALFA-TI', 'Prioridad Alta', 'Abrir conversación', 'href="http://localhost:5678/x"', 'Vence', 'algo', PIE_CORREO]) assert.ok(h.includes(frag), 'falta ' + frag);
});
t('plantillaCorreo: sin nivel no hay pastilla', () => {
  const h = plantillaCorreo({ ...base, nivel: null });
  assert.ok(!h.includes('border-radius:999px'));
});
t('plantillaCorreo: escapa HTML en todos los campos (BR-10)', () => {
  const h = plantillaCorreo({ referencia: '<b>x</b>', nivel: { texto: '<i>y</i>', tono: 'error' }, descripcion: '<script>alert(1)</script>', filas: [['<u>k</u>', '"><img src=x onerror=1>']], ctas: [{ texto: '<a>', url: 'http://a/"><script>' }] });
  assert.ok(!/<script|<img|<b>|<i>|<u>/.test(h), h);
  assert.ok(h.includes('&lt;script&gt;'));
});
t('plantillaCorreo: solo enlaces http(s); javascript: y vacíos no generan botón', () => {
  for (const url of ['javascript:alert(1)', 'data:text/html,x', '', undefined, 'ftp://x']) assert.ok(!plantillaCorreo({ ...base, ctas: [{ texto: 'Ir', url }] }).includes('<a href'), String(url));
});
t('plantillaCorreo: omite filas vacías, admite varias líneas y no lanza con entradas raras', () => {
  const h = plantillaCorreo({ ...base, filas: [['Vacía', ''], ['Nula', null], ['Multi', ['uno', 'dos']]] });
  assert.ok(!h.includes('Vacía') && !h.includes('Nula'));
  assert.ok(h.includes('<div style="margin:0 0 4px 0;">uno</div><div style="margin:0 0 4px 0;">dos</div>') && !h.includes('<br>'), 'un <br> no sobrevive al envío: se usa un div por línea');
  for (const e of [{}, { filas: 'x', ctas: 'y' }, { referencia: 5, filas: [null, 3, ['a']] }]) assert.strictEqual(typeof plantillaCorreo(e), 'string');
});
t('enlaceChat: andamio con ?hilo= saneado', () => {
  assert.ok(enlaceChat('h-20261125-0042').endsWith('?hilo=h-20261125-0042'));
  assert.ok(!enlaceChat('h-1&x=<script>').includes('<') && !enlaceChat('h-1&x=<script>').includes('&'));
  assert.ok(!enlaceChat('').includes('?'));
});
t('fechaCorreo: legible, y devuelve el original si no es fecha', () => {
  assert.ok(/2026/.test(fechaCorreo('2026-11-23T09:12:00-06:00')) && /noviembre/.test(fechaCorreo('2026-11-23T09:12:00-06:00')));
  assert.strictEqual(fechaCorreo('no es fecha'), 'no es fecha');
  assert.strictEqual(fechaCorreo(''), '');
});

// ---------------------------------------------------------------- aprobación
const ctxCorreo = {
  empresa_id: 'ALFA', mesa: 'TI', mesa_nombre: 'Tecnologías de la Información (TI)', canal: 'chat',
  resumen: '[Red y VPN] Sin acceso a la VPN', descripcion: 'Qué ocurre: No conecta la VPN.\nDónde: Casa.', categoria_final: 'Red y VPN / VPN',
  impacto: 'Bajo', urgencia: 'Media', prioridad: 'Alta', sla_horas: 40, fecha_limite_texto: 'lunes 30 de noviembre de 2026 a las 12:00', nota_sla: '',
  id_hilo: 'h-1', recibido_en: '2026-11-23T09:12:00-06:00', origen: 'modelo',
};
t('aprobación: referencia hilo+mesa, prioridad, vence y recibido dentro de la tabla', () => {
  const h = armarCorreo(ctxCorreo).cuerpo_html;
  for (const frag of ['Solicitud h-1 · ALFA-TI', 'Prioridad Alta', 'Vence', 'lunes 30 de noviembre de 2026 a las 12:00', 'Recibido', '2026', 'Red y VPN / VPN', 'Bajo · Media', '40 h hábiles', 'Qué ocurre: No conecta la VPN.</div><div style="margin:0 0 4px 0;">Dónde: Casa.', 'Abrir conversación', 'al final de este correo']) assert.ok(h.includes(frag), 'falta ' + frag);
  assert.ok(!/[\r\n]/.test(h));
  assert.ok(h.indexOf('lunes 30') > h.indexOf('Vence'), 'la fecha va en la tabla, no bajo el encabezado');
});
t('aprobación: sin contacto (BR-9); aviso de plantilla solo si el borrador salió de la plantilla', () => {
  const h = armarCorreo({ ...ctxCorreo, contacto: CONTACTO, contacto_solicitante: CONTACTO }).cuerpo_html;
  assert.ok(!h.includes(CONTACTO) && !h.includes('alfa.example'));
  assert.ok(!h.includes('Generado con plantilla'));
  assert.ok(armarCorreo({ ...ctxCorreo, origen: 'plantilla' }).cuerpo_html.includes('Generado con plantilla'));
});
t('aprobación: escapa el texto del usuario/Redactor', () => {
  const h = armarCorreo({ ...ctxCorreo, resumen: '<script>alert(1)</script>', descripcion: '<img src=x onerror=1>' }).cuerpo_html;
  assert.ok(!/<script|<img/.test(h));
});

// ---------------------------------------------------------------- transferencia
const res = { motivo: 'preguntas_agotadas', campos: { sistema_operativo: null, tipo_conexion: 'casa' }, categoria_final: 'Red y VPN / VPN', conversacion: { historial: JSON.stringify([{ pregunta: '¿SO?', respuesta: 'no sé' }]) } };
const ctxT = { empresa_id: 'ALFA', id_hilo: 'h1', recibido_en: '2026-11-23T09:12:00-06:00', texto_original: 'No me conecta la VPN', texto_modelo: 'No me conecta la VPN\nPregunta: ¿SO?\nRespuesta: no sé' };
t('transferencia: sin etiqueta de nivel, con motivo legible y fecha en la tabla', () => {
  const p = armarPaquete({ res, ctx: ctxT, contactoTI: 'ti@x.com' });
  const h = p.cuerpo_html;
  assert.ok(!h.includes('border-radius:999px'), 'sin pastilla en el encabezado');
  for (const frag of ['Solicitud h1 · ALFA-TI', 'No se completaron los datos tras las preguntas de seguimiento', 'Recibido', 'No me conecta la VPN', 'Red y VPN / VPN', 'tipo conexion: casa', 'Abrir conversación', '?hilo=h1']) assert.ok(h.includes(frag), 'falta ' + frag);
  assert.ok(!h.includes('preguntas_agotadas') && !h.includes('sistema operativo'), 'ni el código interno ni campos vacíos');
  assert.ok(!/[\r\n]/.test(h));
});
t('transferencia: el correo no lleva contacto, transcripción ni preguntas y respuestas', () => {
  const p = armarPaquete({ res, ctx: ctxT, contactoSolicitante: CONTACTO, contactoTI: 'ti@x.com' });
  for (const campo of ['cuerpo', 'cuerpo_html', 'asunto']) assert.ok(!p[campo].includes(CONTACTO), campo);
  for (const frag of ['Pregunta:', 'Respuesta:', '¿SO?', 'no sé', 'transcripcion']) assert.ok(!p.cuerpo_html.includes(frag), 'sobra ' + frag);
});
t('transferencia: un resumen largo se corta en palabra completa y con puntos suspensivos (≤ 100)', () => {
  const largo = 'La VPN está caída para toda la empresa: nadie puede conectarse, sale el error "tiempo de espera agotado". Todos estamos en la oficina';
  const h = armarPaquete({ res, ctx: { ...ctxT, texto_modelo: largo }, contactoTI: '' }).cuerpo_html;
  const celda = h.match(/Resumen<\/td><td[^>]*>([^<]*)</)[1].replace(/&quot;/g, '"');
  assert.ok(celda.endsWith('…') && celda.length <= 100, celda);
  assert.ok(largo.startsWith(celda.slice(0, -1)) && /\s/.test(largo[celda.length - 1] || ' ') || largo.startsWith(celda.slice(0, -1) + ' '), 'cortó dentro de una palabra: ' + celda);
  assert.ok(!armarPaquete({ res, ctx: ctxT, contactoTI: '' }).cuerpo_html.includes('…'), 'un texto corto no lleva puntos suspensivos');
});
t('transferencia: cada motivo conocido tiene texto propio y uno desconocido no se oculta', () => {
  const textos = ['preguntas_agotadas', 'categoria_sensible', 'prioridad_critica', 'falla_modelo'].map((motivo) => armarPaquete({ res: { ...res, motivo }, ctx: ctxT, contactoTI: '' }).cuerpo_html.match(/Motivo<\/td><td[^>]*>([^<]*)</)[1]);
  assert.strictEqual(new Set(textos).size, 4);
  assert.ok(armarPaquete({ res: { ...res, motivo: 'otro_motivo' }, ctx: ctxT, contactoTI: '' }).cuerpo_html.includes('Motivo no reconocido: otro_motivo'));
});

// ---------------------------------------------------------------- error
const HORA = '2026-11-23T18:00:00Z';
const evento = (msg, nodo = 'Clasificador') => ({ execution: { id: '1482', url: 'http://localhost:5678/workflow/x/executions/1482', lastNodeExecuted: nodo, error: { message: msg, stack: 'secreto@x.com' } }, workflow: { name: 'Ariadna · Capa 2' } });
t('error: referencia con la ejecución, severidad, botón a la ejecución y datos en tabla', () => {
  const a = armarAviso(filaDeError(evento('429 quota exceeded'), HORA), { id: '1482', url: 'http://localhost:5678/workflow/x/executions/1482' });
  const h = a.cuerpo_html;
  for (const frag of ['Error · Ejecución #1482', 'Severidad ALTA', 'Modelo no disponible', 'Clasificador', 'Ariadna · Capa 2', 'Nivel 1 (TI)', 'Ocurrió', '2026', 'Abrir ejecución en n8n', 'href="http://localhost:5678/workflow/x/executions/1482"']) assert.ok(h.includes(frag), 'falta ' + frag);
  assert.ok(!/[\r\n]/.test(h));
});
t('error: el correo NO lleva el mensaje del sistema ni la acción sugerida, aunque traiga PII o secretos', () => {
  const msg = 'Invalid recipient persona.real@gmail.com token AIza' + 'SyA1234567890abcdefghijklmnopqrstuv quota';
  const f = filaDeError(evento(msg), HORA);
  const a = armarAviso(f, { id: '1482', url: 'http://localhost:5678/x' });
  assert.ok(f.mensaje_error.length > 0, 'el mensaje (enmascarado) sigue yendo a la tabla `errores`');
  for (const frag of ['persona.real', 'gmail', 'AIza', '[CORREO]', '[CLAVE]', 'secreto@x.com', 'Invalid recipient', 'revisa la cuota']) assert.ok(!a.cuerpo_html.includes(frag), 'sobra ' + frag);
  assert.ok(a.cuerpo.includes('acción sugerida'), 'el texto plano conserva la acción');
});
t('error: sin ejecución ni URL válida no hay botón ni número, y no lanza', () => {
  const f = filaDeError(evento('x'), HORA);
  for (const ej of [undefined, {}, { id: '1', url: 'javascript:alert(1)' }]) {
    const h = armarAviso(f, ej).cuerpo_html;
    assert.ok(!h.includes('<a href'));
  }
  assert.ok(armarAviso(f).cuerpo_html.includes('Error del sistema'));
  for (const e of [undefined, null, {}, 'x']) assert.strictEqual(typeof armarAviso(e).cuerpo_html, 'string');
});
t('error: la severidad cambia el tono de la pastilla', () => {
  const critica = armarAviso(filaDeError(evento('x', 'Registrar'), HORA)).cuerpo_html;
  const baja = armarAviso(filaDeError(evento('x', 'Festivos Nager.Date'), HORA)).cuerpo_html;
  assert.ok(critica.includes('Severidad CRITICA') && critica.includes('#b42318'));
  assert.ok(baja.includes('Severidad BAJA') && !baja.includes('#b42318'));
});

console.log('\n' + n + ' pruebas de la plantilla de correo pasan');
