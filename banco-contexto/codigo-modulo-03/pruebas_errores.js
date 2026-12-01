// Pruebas del nodo `Preparar error` del flujo `Ariadna · Errores` (FR-29). Ejecutar: node codigo/pruebas_errores.js
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const { filaDeError, enmascararError, clasificarError, armarAviso } = require('./nodo_errores.js');

let n = 0;
function t(nombre, fn) { fn(); n++; console.log('ok  ' + nombre); }

const HORA = '2026-11-23T12:00:00-06:00';
// Forma del Error Trigger de n8n: { execution: { id, url, error: { message, stack }, lastNodeExecuted, mode }, workflow: { id, name } }
const evento = (extra = {}) => ({
  execution: { id: '77', url: 'http://localhost:5678/workflow/x/executions/77', mode: 'trigger', lastNodeExecuted: 'Leer criterio EM-1', error: { message: 'No hay criterio EM-1 activo para ALFA', stack: 'Error: boom\n    at Object.<anonymous> (/usr/local/lib/node_modules/n8n/dist/x.js:10:5)' }, ...extra.execution },
  workflow: { id: 'wf1', name: 'Ariadna · Capa 1', ...extra.workflow },
});

t('filaDeError: las columnas de `errores` (CSV semilla + nivel_escalacion V2) y valores', () => {
  const cab = fs.readFileSync(path.join(__dirname, '..', 'datos', 'errores.csv'), 'utf8').split(/\r?\n/)[0].split(',');
  const f = filaDeError(evento(), HORA);
  assert.deepStrictEqual(Object.keys(f), [...cab, 'nivel_escalacion']);
  assert.strictEqual(f.workflow, 'Ariadna · Capa 1');
  assert.strictEqual(f.nodo, 'Leer criterio EM-1');
  assert.strictEqual(f.mensaje_error, '[ejecución 77] [BD_LECTURA] No hay criterio EM-1 activo para ALFA');
  assert.strictEqual(f.hora, HORA);
  assert.strictEqual(f.id_mensaje, '');
  assert.strictEqual(f.nivel_escalacion, 1); // todo error nace en el nivel 1 (TI); la escalación automática es largo plazo
});

// --- V2: clasificación determinista (sin modelo) ---
const cl = (nodo, mensaje = '') => clasificarError(nodo, mensaje);
t('clasificarError: nodos de modelo => MODELO_NO_DISPONIBLE / ALTA', () => {
  for (const n of ['Enrutador', 'Orquestador', 'Validador', 'Clasificador', 'Redactor', 'Gemini principal', 'Gemini respaldo']) {
    assert.deepStrictEqual(cl(n, 'cualquier cosa'), { tipo: 'MODELO_NO_DISPONIBLE', severidad: 'ALTA' }, n);
  }
});
t('clasificarError: escritura de tickets/folios => BD_NO_GUARDA_TICKETS / CRITICA', () => {
  for (const n of ['Registrar', 'Crear folio', 'Actualizar folio']) {
    assert.deepStrictEqual(cl(n), { tipo: 'BD_NO_GUARDA_TICKETS', severidad: 'CRITICA' }, n);
  }
});
t('clasificarError: otras escrituras => BD_NO_GUARDA_TICKETS / ALTA; lecturas => BD_LECTURA / ALTA', () => {
  for (const n of ['Guardar conversación', 'Cerrar conversación', 'Actualizar medición', 'Medición']) {
    assert.deepStrictEqual(cl(n), { tipo: 'BD_NO_GUARDA_TICKETS', severidad: 'ALTA' }, n);
  }
  for (const n of ['Leer matriz', 'Leer criterio EM-1', 'Leer contacto TI']) {
    assert.deepStrictEqual(cl(n), { tipo: 'BD_LECTURA', severidad: 'ALTA' }, n);
  }
});
t('clasificarError: nodos de Gmail => CORREO_NO_ENVIADO / MEDIA; Festivos => SERVICIO_EXTERNO / BAJA', () => {
  for (const n of ['Enviar paquete a TI', 'Enviar transferencia a TI', 'Aprobación']) {
    assert.deepStrictEqual(cl(n), { tipo: 'CORREO_NO_ENVIADO', severidad: 'MEDIA' }, n);
  }
  assert.deepStrictEqual(cl('Festivos Nager.Date'), { tipo: 'SERVICIO_EXTERNO', severidad: 'BAJA' });
});
t('clasificarError: nodo desconocido se decide por el texto del error (cuota, tabla, correo)', () => {
  assert.strictEqual(cl('Nodo nuevo', 'The model is overloaded. Please try again later (503)').tipo, 'MODELO_NO_DISPONIBLE');
  assert.strictEqual(cl('Nodo nuevo', 'Quota exceeded for metric generate_content_free_tier_requests (429)').tipo, 'MODELO_NO_DISPONIBLE');
  assert.strictEqual(cl('Nodo nuevo', 'Data table not found').tipo, 'BD_LECTURA');
  assert.strictEqual(cl('Nodo nuevo', 'Invalid recipient').tipo, 'CORREO_NO_ENVIADO');
});
t('clasificarError: lo no reconocido es DESCONOCIDO / ALTA (nunca se esconde); entradas raras no lanzan', () => {
  assert.deepStrictEqual(cl('Nodo nuevo', 'algo raro'), { tipo: 'DESCONOCIDO', severidad: 'ALTA' });
  for (const [a, b] of [[undefined, undefined], [null, null], [12, {}], ['', '']]) {
    assert.strictEqual(clasificarError(a, b).tipo, 'DESCONOCIDO');
  }
});
t('clasificarError: el nodo manda sobre el texto (un agente con texto de correo sigue siendo modelo)', () => {
  assert.strictEqual(cl('Redactor', 'Invalid recipient').tipo, 'MODELO_NO_DISPONIBLE');
});

// --- V2: aviso al nivel 1 (TI) ---
t('armarAviso: asunto con severidad/tipo/nodo, cuerpo con datos, acción sugerida y nivel 1', () => {
  const f = filaDeError(evento({ execution: { lastNodeExecuted: 'Registrar' } }), HORA);
  const a = armarAviso(f);
  assert.ok(a.asunto.startsWith('[Ariadna · ERROR · CRITICA] BD_NO_GUARDA_TICKETS en Registrar'), a.asunto);
  for (const frag of ['workflow: Ariadna · Capa 1', 'nodo: Registrar', 'hora: ' + HORA, 'nivel_escalacion: 1 (TI)', 'acción sugerida:', '[ejecución 77]']) {
    assert.ok(a.cuerpo.includes(frag), frag + '\n' + a.cuerpo);
  }
});
t('armarAviso: sin PII ni secretos aunque el error original los traiga (BR-9, E-6)', () => {
  const f = filaDeError(evento({ execution: { error: { message: 'Invalid recipient persona.real@gmail.com token AIza' + 'SyA1234567890abcdefghijklmnopqrstuv' } } }), HORA);
  const a = armarAviso(f);
  assert.ok(!/@|AIza|persona\.real/.test(a.asunto + a.cuerpo), a.cuerpo);
});
t('armarAviso: cada tipo tiene una acción sugerida distinta y no vacía', () => {
  const acciones = new Set();
  for (const n of ['Redactor', 'Registrar', 'Leer matriz', 'Aprobación', 'Festivos Nager.Date', 'Nodo nuevo']) {
    const a = armarAviso(filaDeError(evento({ execution: { lastNodeExecuted: n, error: { message: 'x' } } }), HORA));
    const linea = a.cuerpo.split('\n').find((l) => l.startsWith('acción sugerida:'));
    assert.ok(linea && linea.length > 20, n);
    acciones.add(linea);
  }
  assert.strictEqual(acciones.size, 6);
});
t('armarAviso: entradas raras no lanzan', () => {
  for (const e of [undefined, null, {}, 'x']) assert.strictEqual(typeof armarAviso(e).asunto, 'string');
});
t('filaDeError: nunca incluye el stack ni rutas del servidor', () => {
  const f = filaDeError(evento(), HORA);
  const todo = JSON.stringify(f);
  assert.ok(!todo.includes('Object.<anonymous>') && !todo.includes('node_modules') && !todo.includes('boom'));
});
t('filaDeError: error de Gmail con correo y token => sin PII ni credenciales', () => {
  const msg = 'Invalid recipient persona.real@gmail.com; token AIza' + 'SyA1234567890abcdefghijklmnopqrstuv y ya29' + '.a0AfH6SMBxxxxxxxxxxxxxxxx; Bearer abc.DEF-123_xyz';
  const f = filaDeError(evento({ execution: { error: { message: msg, stack: 'secreto@x.com' } } }), HORA);
  assert.ok(!f.mensaje_error.includes('@'), f.mensaje_error);
  assert.ok(!f.mensaje_error.includes('persona.real'));
  assert.ok(!/AIza|ya29|abc\.DEF/.test(f.mensaje_error), f.mensaje_error);
  assert.ok(f.mensaje_error.includes('[CORREO]') && f.mensaje_error.includes('[CLAVE]'));
});
t('filaDeError: valores con forma de token (24+ caracteres con letras y dígitos) se enmascaran', () => {
  const f = filaDeError(evento({ execution: { error: { message: 'credencial a1B2c3D4e5F6g7H8i9J0k1L2m3N4 inválida' } } }), HORA);
  assert.ok(!f.mensaje_error.includes('a1B2c3D4e5F6g7H8i9J0k1L2m3N4'));
});
t('filaDeError: cadenas de 7 o más dígitos y teléfonos con separadores se enmascaran; fechas y horas no', () => {
  const f = filaDeError(evento({ execution: { error: { message: 'Fila 123456789 y tel 55 1234 5678 y 551-123-4567 el 2026-11-23 a las 09:12' } } }), HORA);
  assert.ok(!/123456789|1234 5678|551-123-4567/.test(f.mensaje_error), f.mensaje_error);
  assert.ok(f.mensaje_error.includes('2026-11-23') && f.mensaje_error.includes('09:12'));
});
t('filaDeError: recorta el mensaje a 300 caracteres en total (con el prefijo)', () => {
  const f = filaDeError(evento({ execution: { error: { message: 'x'.repeat(1000) } } }), HORA);
  assert.ok(f.mensaje_error.length <= 300, f.mensaje_error.length);
  assert.ok(f.mensaje_error.startsWith('[ejecución 77] '));
});
t('filaDeError: entradas incompletas o raras no lanzan', () => {
  for (const e of [undefined, null, {}, { execution: {} }, { workflow: {} }, { execution: { error: 'texto suelto' } }, { execution: { error: { message: 12345 } } }, 'cadena']) {
    const f = filaDeError(e, HORA);
    assert.strictEqual(typeof f.mensaje_error, 'string');
    assert.strictEqual(f.id_mensaje, '');
    assert.strictEqual(f.hora, HORA);
  }
});
t('filaDeError: sin id de ejecución no pone prefijo vacío', () => {
  const f = filaDeError({ execution: { error: { message: 'falló' } }, workflow: { name: 'W' } }, HORA);
  assert.strictEqual(f.mensaje_error, '[DESCONOCIDO] falló');
  assert.strictEqual(f.nodo, '');
});
t('filaDeError: el nombre del nodo y del flujo también se enmascaran', () => {
  const f = filaDeError(evento({ workflow: { name: 'Flujo de persona@x.com' } }), HORA);
  assert.ok(!f.workflow.includes('@'));
});
t('enmascararError: texto normal no cambia', () => {
  assert.strictEqual(enmascararError('El nodo Responder falló en la ejecución'), 'El nodo Responder falló en la ejecución');
});
t('autocontenido: sin `require` dentro del archivo (un Code de n8n no puede hacerlo)', () => {
  const src = fs.readFileSync(path.join(__dirname, 'nodo_errores.js'), 'utf8').replace(/^\s*\/\/.*$/gm, '');
  assert.ok(!/\brequire\s*\(/.test(src));
});
t('pie de despacho: ejecutado como Code node devuelve una fila lista para insertar', () => {
  const src = fs.readFileSync(path.join(__dirname, 'nodo_errores.js'), 'utf8');
  const $input = { first: () => ({ json: evento() }) };
  const [{ json }] = new Function('$input', src)($input);
  assert.strictEqual(json.nodo, 'Leer criterio EM-1');
  assert.strictEqual(json.id_mensaje, '');
  assert.ok(/^\d{4}-\d{2}-\d{2}T/.test(json.hora));
});

console.log('\n' + n + ' pruebas de Errores pasan');
