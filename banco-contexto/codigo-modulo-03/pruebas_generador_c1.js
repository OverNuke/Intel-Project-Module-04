// Pruebas del pie de `nodo_prioridad_sla.js` (los 4 papeles en n8n) y del generador `generar_flujo_c1.js` (tramo C1, Fase 3).
// Ejecutar: node codigo/pruebas_generador_c1.js
// Sin red, sin n8n, sin credenciales reales: el flujo base es `flujos/ariadna-capa1-wip-tramoB.json` (saneado) con credenciales FALSAS puestas aqui.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const { DateTime } = require('luxon');
const sla = require('./nodo_prioridad_sla.js');
const gen = require('./generar_flujo_c1.js');

let n = 0;
function t(nombre, fn) { fn(); n++; console.log('ok  ' + nombre); }
const clon = (x) => JSON.parse(JSON.stringify(x));

function leerCsv(nombre) {
  const [cab, ...filas] = fs.readFileSync(path.join(__dirname, '..', 'datos', nombre), 'utf8').trim().split(/\r?\n/);
  const llaves = cab.split(',');
  return filas.map((f) => Object.fromEntries(f.split(',').map((v, i) => [llaves[i], v])));
}
const matriz = leerCsv('matriz_prioridad.csv').filter((f) => f.empresa_id === 'ALFA');
const calendario = leerCsv('calendarios.csv').find((f) => f.empresa_id === 'ALFA' && f.mesa === 'TI');
const codigoSla = fs.readFileSync(path.join(__dirname, 'nodo_prioridad_sla.js'), 'utf8');

// ---------------------------------------------------------------------------------------------
// A. festivosDeRespuestas (Nager.Date con fullResponse): FR-16, T-18
// ---------------------------------------------------------------------------------------------
const f26 = { statusCode: 200, body: [{ date: '2026-12-25', global: true }, { date: '2026-11-16', global: true }] };
const f27 = { statusCode: 200, body: [{ date: '2027-01-01', global: true }] };

t('festivosDeRespuestas: dos respuestas 200 con lista => lista unida', () => {
  const r = sla.festivosDeRespuestas([f26, f27], 2);
  assert.deepStrictEqual(r.map((x) => x.date), ['2026-12-25', '2026-11-16', '2027-01-01']);
});
t('festivosDeRespuestas: body como texto JSON se interpreta', () => {
  const r = sla.festivosDeRespuestas([{ statusCode: 200, body: JSON.stringify(f26.body) }, f27], 2);
  assert.strictEqual(r.length, 3);
});
t('festivosDeRespuestas: cualquier fallo => null (item {error}, estado != 200, body no lista, texto invalido, menos items)', () => {
  assert.strictEqual(sla.festivosDeRespuestas([f26, { error: 'getaddrinfo ENOTFOUND host.invalid' }], 2), null);
  assert.strictEqual(sla.festivosDeRespuestas([f26, { statusCode: 500, body: [] }], 2), null);
  assert.strictEqual(sla.festivosDeRespuestas([f26, { statusCode: 200, body: { message: 'x' } }], 2), null);
  assert.strictEqual(sla.festivosDeRespuestas([f26, { statusCode: 200, body: '<html>' }], 2), null);
  assert.strictEqual(sla.festivosDeRespuestas([f26], 2), null);
  assert.strictEqual(sla.festivosDeRespuestas([], 2), null);
  assert.strictEqual(sla.festivosDeRespuestas(null, 2), null);
  assert.strictEqual(sla.festivosDeRespuestas([{ date: '2026-12-25' }, { date: '2027-01-01' }], 2), null); // forma partida (sin fullResponse)
});

// ---------------------------------------------------------------------------------------------
// B. El MISMO archivo corre en 4 nodos Code; cada uno distingue su papel por `$prevNode.name`
// ---------------------------------------------------------------------------------------------
// Corre el codigo como lo hace n8n: cuerpo de una funcion con los globales del Code node. Los resultados se pasan por JSON (otro realm).
function correr({ prev, items, nodos, codigo = codigoSla }) {
  const dato = (v) => (Array.isArray(v) ? v : [v]).map((json) => ({ json }));
  const $ = (nombre) => {
    if (!(nombre in nodos)) throw new Error('Nodo no ejecutado: ' + nombre);
    const a = dato(nodos[nombre]);
    return { first: () => a[0], all: () => a };
  };
  const sandbox = {
    $, $input: { all: () => dato(items), first: () => dato(items)[0] }, $prevNode: { name: prev }, DateTime,
  };
  const r = vm.runInNewContext('(function () {\n' + codigo + '\n})()', sandbox);
  return JSON.parse(JSON.stringify(r));
}
const RECIBIDO_T20 = '2026-12-24T22:00:00.000Z'; // 2026-12-24T16:00:00-06:00 como lo entrega Normalizar
const CTX = {
  empresa_id: 'ALFA', id_mensaje: 'm-1', recibido_en: RECIBIDO_T20, texto_original: 'La impresora del piso 3 no imprime',
  texto_modelo: 'La impresora del piso 3 no imprime', preguntas_hechas: 0, historial: [], categoria_candidata: '',
};
const COMPLETITUD = (impacto, urgencia) => ({
  mesa: 'TI', categoria_sugerida: 'Impresion', categoria_final: 'Impresion', campos: {}, impacto, urgencia, id_mensaje: 'm-1',
  campo: '', faltantes: [], preguntas_seguimiento: '0',
  conversacion: { texto_original: CTX.texto_original, historial: '[]', preguntas_hechas: '0', categoria_candidata: 'Impresion' },
  estado: 'completo', accion: 'responder', ruta_medicion: 'completo', cerrar: true,
});
const nodosSla = (impacto, urgencia, extra = {}) => ({
  'Completitud': COMPLETITUD(impacto, urgencia), 'Preparar contexto': CTX,
  'Leer matriz': matriz, 'Leer calendario': calendario, 'Años de festivos': [{ anio: 2026 }, { anio: 2027 }], ...extra,
});

t('papel Años de festivos (prev=Leer calendario): 2 items {anio, anio+1} desde recibido_en en UTC', () => {
  const r = correr({ prev: 'Leer calendario', items: [calendario], nodos: nodosSla('Alto', 'Media') });
  assert.deepStrictEqual(r, [{ json: { anio: 2026 } }, { json: { anio: 2027 } }]);
});
t('papel Años de festivos: 31-dic 23:00 -06:00 (ya 1-ene en UTC) sigue pidiendo 2026 y 2027', () => {
  const nodos = nodosSla('Alto', 'Media', { 'Preparar contexto': { ...CTX, recibido_en: '2027-01-01T05:00:00.000Z' } });
  const r = correr({ prev: 'Leer calendario', items: [calendario], nodos });
  assert.deepStrictEqual(r.map((x) => x.json.anio), [2026, 2027]);
});
t('papel Prioridad y SLA (prev=Festivos Nager.Date): T-20 => Alta, 8, lun 28-dic 16:00, claves exactas, sin nota', () => {
  const r = correr({ prev: 'Festivos Nager.Date', items: [f26, f27], nodos: nodosSla('Alto', 'Media') });
  assert.strictEqual(r.length, 1);
  assert.deepStrictEqual(Object.keys(r[0].json).sort(), ['fecha_limite', 'fecha_limite_texto', 'nota_sla', 'prioridad', 'sla_horas']);
  assert.deepStrictEqual(r[0].json, {
    prioridad: 'Alta', sla_horas: 8, fecha_limite: '2026-12-28T16:00:00-06:00',
    fecha_limite_texto: 'lunes 28 de diciembre de 2026 a las 16:00', nota_sla: '',
  });
});
t('papel Prioridad y SLA: Nager falla (item {error}) => calcula sin festivos y nota_sla (T-18); la fecha sale vie 25-dic', () => {
  const r = correr({ prev: 'Festivos Nager.Date', items: [{ error: 'getaddrinfo ENOTFOUND host.invalid' }, { error: 'getaddrinfo ENOTFOUND host.invalid' }], nodos: nodosSla('Alto', 'Media') });
  assert.strictEqual(r[0].json.nota_sla, 'SLA calculado sin festivos');
  assert.strictEqual(r[0].json.fecha_limite, '2026-12-25T16:00:00-06:00');
  assert.strictEqual(r[0].json.prioridad, 'Alta');
});
t('papel Prioridad y SLA: solo falla un año => tambien sin festivos (no usa festivos parciales)', () => {
  const r = correr({ prev: 'Festivos Nager.Date', items: [f26, { error: 'timeout' }], nodos: nodosSla('Alto', 'Media') });
  assert.strictEqual(r[0].json.nota_sla, 'SLA calculado sin festivos');
});
t('papel Prioridad y SLA: sin fila en la matriz (impacto nulo) => throw (BR-3)', () => {
  assert.throws(() => correr({ prev: 'Festivos Nager.Date', items: [f26, f27], nodos: nodosSla(null, 'Alta') }), /Sin fila en la matriz/);
});
t('papel Prioridad y SLA: Leer matriz vacia (alwaysOutputData deja un item {}) => throw', () => {
  assert.throws(() => correr({ prev: 'Festivos Nager.Date', items: [f26, f27], nodos: nodosSla('Alto', 'Alta', { 'Leer matriz': [{}] }) }), /Sin fila en la matriz/);
});
t('papel Prioridad y SLA: Leer calendario vacio => throw', () => {
  assert.throws(() => correr({ prev: 'Festivos Nager.Date', items: [f26, f27], nodos: nodosSla('Alto', 'Alta', { 'Leer calendario': {} }) }), /Calendario inv/);
});

const slaCrit = () => correr({ prev: 'Festivos Nager.Date', items: [f26, f27], nodos: nodosSla('Alto', 'Alta') })[0].json;
t('papel Regla de modo (prev=Prioridad y SLA): Alto x Alta => transferir / prioridad_critica, conserva llaves de Completitud', () => {
  const s = slaCrit();
  assert.strictEqual(s.prioridad, 'Crítica');
  const r = correr({ prev: 'Prioridad y SLA', items: [s], nodos: nodosSla('Alto', 'Alta') });
  assert.strictEqual(r.length, 1);
  const o = r[0].json;
  assert.strictEqual(o.modo, 'transferir');
  assert.strictEqual(o.motivo, 'prioridad_critica');
  assert.strictEqual(o.accion, 'transferir');
  assert.strictEqual(o.id_mensaje, 'm-1');
  assert.deepStrictEqual(o.conversacion, COMPLETITUD('Alto', 'Alta').conversacion);
});
t('papel Regla de modo: Alto x Media => aprobar, sin mensaje provisional (C2), con Alta, 8 h y 28 de diciembre 16:00 en la salida', () => {
  const s = correr({ prev: 'Festivos Nager.Date', items: [f26, f27], nodos: nodosSla('Alto', 'Media') })[0].json;
  const o = correr({ prev: 'Prioridad y SLA', items: [s], nodos: nodosSla('Alto', 'Media') })[0].json;
  assert.strictEqual(o.modo, 'aprobar');
  assert.strictEqual(o.accion, 'responder');
  assert.ok(!('mensaje' in o));
  assert.strictEqual(o.prioridad, 'Alta');
  assert.strictEqual(o.sla_horas, 8);
  assert.strictEqual(o.fecha_limite_texto, 'lunes 28 de diciembre de 2026 a las 16:00');
});
t('papel Falla de modelo (prev=Enrutador|Validador|Clasificador): igual a fallaDeModelo(ctx); sin el texto del error (BR-9)', () => {
  for (const prev of ['Enrutador', 'Validador', 'Clasificador']) {
    const r = correr({ prev, items: [{ error: 'models/x is not found API_KEY_SECRET persona@ejemplo.invalid' }], nodos: { 'Preparar contexto': CTX } });
    assert.strictEqual(r.length, 1);
    assert.deepStrictEqual(r[0].json, JSON.parse(JSON.stringify(sla.fallaDeModelo(CTX))));
    assert.strictEqual(r[0].json.motivo, 'falla_modelo');
    assert.ok(!/API_KEY|ejemplo\.invalid|not found/i.test(JSON.stringify(r)));
  }
});
t('papel Falla de modelo tras el Redactor (prev=Redactor): usa la base de Regla de modo y conserva SLA y clasificación (C2)', () => {
  const s = correr({ prev: 'Festivos Nager.Date', items: [f26, f27], nodos: nodosSla('Alto', 'Media') })[0].json;
  const regla = correr({ prev: 'Prioridad y SLA', items: [s], nodos: nodosSla('Alto', 'Media') })[0].json;
  const r = correr({ prev: 'Redactor', items: [{ error: 'models/x not found API_KEY_SECRET' }], nodos: { 'Preparar contexto': CTX, 'Regla de modo': regla } });
  assert.strictEqual(r.length, 1);
  assert.deepStrictEqual(r[0].json, JSON.parse(JSON.stringify(sla.fallaDeModelo(CTX, regla))));
  assert.strictEqual(r[0].json.motivo, 'falla_modelo');
  assert.strictEqual(r[0].json.prioridad, 'Alta');
  assert.strictEqual(r[0].json.categoria_final, regla.categoria_final);
  assert.ok(!/API_KEY|not found/i.test(JSON.stringify(r)));
});
t('papel desconocido (otro nodo anterior o sin nodo anterior) => throw, no se asume un papel', () => {
  assert.throws(() => correr({ prev: 'Completitud', items: [{}], nodos: nodosSla('Alto', 'Alta') }), /Papel desconocido/);
  assert.throws(() => correr({ prev: undefined, items: [{}], nodos: nodosSla('Alto', 'Alta') }), /Papel desconocido/);
});
t('un {error} de Nager NUNCA se confunde con falla de modelo (el papel sale del nodo anterior, no de la forma)', () => {
  const r = correr({ prev: 'Festivos Nager.Date', items: [{ error: 'x' }, { error: 'y' }], nodos: nodosSla('Medio', 'Baja') });
  assert.strictEqual(r[0].json.motivo, undefined);
  assert.strictEqual(r[0].json.prioridad, 'Baja');
});
t('fuera de n8n (Node) el pie no corre: require() no ejecuta nada', () => {
  assert.strictEqual(typeof sla.festivosDeRespuestas, 'function');
  assert.strictEqual(typeof $input, 'undefined');
});

// ---------------------------------------------------------------------------------------------
// C. Generador: parchar / validarFlujo
// ---------------------------------------------------------------------------------------------
const BASE_PATH = path.join(__dirname, '..', 'flujos', 'ariadna-capa1-wip-tramoB.json');
function baseConCredencialesFalsas() {
  // El snapshot histórico conserva el nombre anterior del nodo (D-57): se renombra al cargarlo.
  const wf = clon(JSON.parse(fs.readFileSync(BASE_PATH, 'utf8').replace(/Orquestador/g, 'Enrutador'))[0]);
  for (const nodo of wf.nodes) {
    if (['Gemini principal', 'Gemini respaldo'].includes(nodo.name)) nodo.credentials = { googlePalmApi: { id: 'FALSA-' + nodo.name, name: 'falsa ' + nodo.name } };
    if (nodo.name === 'Enviar transferencia a TI') nodo.credentials = { gmailOAuth2: { id: 'FALSA-gmail', name: 'falsa gmail' } };
  }
  wf.active = false;
  return wf;
}
const MODELO = 'gemini-3.1-flash-lite';
const NUEVOS = ['Fecha de prueba', '¿Completo?', 'Leer matriz', 'Leer calendario', 'Años de festivos', 'Festivos Nager.Date', 'Prioridad y SLA', 'Regla de modo', 'Falla de modelo'];
const AGENTES = ['Enrutador', 'Validador', 'Clasificador'];
const parchado = () => gen.parchar(baseConCredencialesFalsas(), { modelo: MODELO, codigoSla });
const nodo = (wf, nombre) => wf.nodes.find((x) => x.name === nombre);
const destinos = (wf, de, salida = 0, tipo = 'main') => ((wf.connections[de] || {})[tipo] || [])[salida].map((c) => c.node);

t('normalizarModelo: antepone models/ si falta, respeta si existe, rechaza ids raros', () => {
  assert.strictEqual(gen.normalizarModelo('gemini-3.1-flash-lite'), 'models/gemini-3.1-flash-lite');
  assert.strictEqual(gen.normalizarModelo('models/gemini-3.1-flash-lite'), 'models/gemini-3.1-flash-lite');
  assert.strictEqual(gen.normalizarModelo('  gemini-3.1-flash-lite \n'), 'models/gemini-3.1-flash-lite');
  for (const malo of ['', '   ', undefined, 'gemini 3', 'a/b/c', '../x', 'gemini;rm', 'gemini-pro-x\nmas']) assert.throws(() => gen.normalizarModelo(malo), /modelo/i);
});
t('parchar: 42 + 9 = 51 nodos, nombres unicos y canonicos exactos', () => {
  const wf = parchado();
  assert.strictEqual(wf.nodes.length, 51);
  assert.strictEqual(new Set(wf.nodes.map((x) => x.name)).size, 51);
  for (const nom of NUEVOS) assert.ok(nodo(wf, nom), 'falta ' + nom);
});
t('parchar: no toca el flujo de entrada (copia profunda) y no se puede aplicar dos veces', () => {
  const base = baseConCredencialesFalsas();
  const antes = JSON.stringify(base);
  const r = gen.parchar(base, { modelo: MODELO, codigoSla });
  assert.strictEqual(JSON.stringify(base), antes);
  assert.throws(() => gen.parchar(r, { modelo: MODELO, codigoSla }), /ya existe/i);
});
t('parchar: conserva id, availableInMCP, active y el resto de claves del flujo', () => {
  const base = baseConCredencialesFalsas();
  const r = gen.parchar(base, { modelo: MODELO, codigoSla });
  assert.strictEqual(r.id, '0dSZY5foxJ1mxWiv');
  assert.strictEqual(r.settings.availableInMCP, true);
  assert.strictEqual(r.active, false);
  assert.deepStrictEqual(Object.keys(r), Object.keys(base));
});
t('parchar: los 42 nodos originales quedan IGUALES salvo modelName (2 Gemini) y onError (3 agentes); ningun prompt cambia', () => {
  const base = baseConCredencialesFalsas();
  const r = gen.parchar(base, { modelo: MODELO, codigoSla });
  for (const orig of base.nodes) {
    const nuevo = clon(nodo(r, orig.name));
    const esperado = clon(orig);
    if (orig.name.startsWith('Gemini ')) esperado.parameters.modelName = 'models/' + MODELO;
    if (AGENTES.includes(orig.name)) esperado.onError = 'continueErrorOutput';
    assert.deepStrictEqual(nuevo, esperado, 'cambio inesperado en ' + orig.name);
  }
});
t('parchar: credenciales de los nodos originales intactas (comparacion booleana, sin imprimirlas)', () => {
  const base = baseConCredencialesFalsas();
  const r = gen.parchar(base, { modelo: MODELO, codigoSla });
  for (const orig of base.nodes.filter((x) => x.credentials)) {
    assert.ok(JSON.stringify(nodo(r, orig.name).credentials) === JSON.stringify(orig.credentials), 'credenciales cambiaron en ' + orig.name);
  }
});
t('parchar: ambos Gemini con models/<id>, temperatura 0 intacta', () => {
  const wf = parchado();
  for (const g of ['Gemini principal', 'Gemini respaldo']) {
    assert.strictEqual(nodo(wf, g).parameters.modelName, 'models/gemini-3.1-flash-lite');
    assert.strictEqual(nodo(wf, g).parameters.options.temperature, 0);
  }
});
t('parchar: onError continueErrorOutput a nivel de nodo (no en parameters) en los 3 agentes; conservan reintentos', () => {
  const wf = parchado();
  for (const a of AGENTES) {
    const x = nodo(wf, a);
    assert.strictEqual(x.onError, 'continueErrorOutput');
    assert.strictEqual(x.parameters.onError, undefined);
    assert.strictEqual(x.retryOnFail, true);
    assert.strictEqual(x.maxTries, 3);
    assert.deepStrictEqual(destinos(wf, a, 1), ['Falla de modelo']);
  }
  assert.deepStrictEqual(destinos(wf, 'Enrutador', 0), ['Interpretar ruta']);
  assert.deepStrictEqual(destinos(wf, 'Validador', 0), ['Clasificador']);
  assert.deepStrictEqual(destinos(wf, 'Clasificador', 0), ['Completitud']);
});
t('parchar: Fecha de prueba DESACTIVADA, nota TEMPORAL – retirar en V1 (raya larga), entre Entrada (Chat) y Normalizar', () => {
  const wf = parchado();
  const f = nodo(wf, 'Fecha de prueba');
  assert.strictEqual(f.disabled, true);
  assert.ok(f.notes.includes('TEMPORAL – retirar en V1'));
  assert.strictEqual(f.notesInFlow, true);
  assert.strictEqual(f.type, 'n8n-nodes-base.code');
  assert.strictEqual(f.parameters.mode, 'runOnceForAllItems');
  assert.deepStrictEqual(destinos(wf, 'Entrada (Chat)'), ['Fecha de prueba']);
  assert.deepStrictEqual(destinos(wf, 'Fecha de prueba'), ['Normalizar']);
});
t('Fecha de prueba (codigo): conserva chatInput y sessionId, fija recibido_en_prueba; Normalizar lo lee y recibido_en sale en UTC', () => {
  const wf = parchado();
  const entrada = [{ json: { chatInput: 'hola', sessionId: 's-1', action: 'sendMessage' } }];
  const r = vm.runInNewContext('(function(){' + nodo(wf, 'Fecha de prueba').parameters.jsCode + '\n})()', { $input: { all: () => entrada } });
  const j = JSON.parse(JSON.stringify(r))[0].json;
  assert.strictEqual(j.chatInput, 'hola');
  assert.strictEqual(j.sessionId, 's-1');
  assert.strictEqual(j.recibido_en_prueba, '2026-12-24T16:00:00-06:00');
  const norm = vm.runInNewContext('(function(){' + nodo(wf, 'Normalizar').parameters.jsCode + '\n})()', { $input: { first: () => ({ json: j }) }, Math, Date });
  assert.strictEqual(JSON.parse(JSON.stringify(norm))[0].json.recibido_en, '2026-12-24T22:00:00.000Z');
});
t('parchar: ¿Completo? es IF estricto estado==="completo"; no => Resultado, si => Leer matriz; Completitud solo va a ¿Completo?', () => {
  const wf = parchado();
  const c = nodo(wf, '¿Completo?');
  assert.strictEqual(c.type, 'n8n-nodes-base.if');
  const cond = c.parameters.conditions;
  assert.strictEqual(cond.options.typeValidation, 'strict');
  assert.strictEqual(cond.conditions.length, 1);
  assert.strictEqual(cond.conditions[0].leftValue, '={{ $json.estado }}');
  assert.strictEqual(cond.conditions[0].rightValue, 'completo');
  assert.deepStrictEqual(cond.conditions[0].operator, { type: 'string', operation: 'equals' });
  assert.deepStrictEqual(destinos(wf, 'Completitud'), ['¿Completo?']);
  assert.deepStrictEqual(destinos(wf, '¿Completo?', 0), ['Leer matriz']);
  assert.deepStrictEqual(destinos(wf, '¿Completo?', 1), ['Resultado']);
});
t('parchar: Leer matriz (solo empresa_id=ALFA, todas las filas) y Leer calendario (ALFA/TI, executeOnce, limit 1), con alwaysOutputData', () => {
  const wf = parchado();
  const m = nodo(wf, 'Leer matriz');
  assert.strictEqual(m.type, 'n8n-nodes-base.dataTable');
  assert.strictEqual(m.alwaysOutputData, true);
  assert.strictEqual(m.parameters.dataTableId.value, 'Hq3d888hOsfu85Nm');
  assert.deepStrictEqual(m.parameters.filters.conditions.map((c) => [c.keyName, c.condition, c.keyValue]), [['empresa_id', 'eq', 'ALFA']]);
  assert.strictEqual(m.parameters.returnAll, true);
  const c = nodo(wf, 'Leer calendario');
  assert.strictEqual(c.alwaysOutputData, true);
  assert.strictEqual(c.executeOnce, true);
  assert.strictEqual(c.parameters.dataTableId.value, 'XWZccS4md9NKMhED');
  assert.deepStrictEqual(c.parameters.filters.conditions.map((x) => [x.keyName, x.condition, x.keyValue]), [['empresa_id', 'eq', 'ALFA'], ['mesa', 'eq', 'TI']]);
  assert.strictEqual(c.parameters.returnAll, false);
  assert.strictEqual(c.parameters.limit, 1);
});
t('parchar: Festivos Nager.Date: GET, url por año sin llaves, fullResponse json, timeout 5000, continueRegularOutput', () => {
  const wf = parchado();
  const h = nodo(wf, 'Festivos Nager.Date');
  assert.strictEqual(h.type, 'n8n-nodes-base.httpRequest');
  assert.strictEqual(h.parameters.method, 'GET');
  assert.strictEqual(h.parameters.url, '=https://date.nager.at/api/v3/PublicHolidays/{{ $json.anio }}/MX');
  assert.strictEqual(h.parameters.options.timeout, 5000);
  assert.strictEqual(h.parameters.options.response.response.fullResponse, true);
  assert.strictEqual(h.parameters.options.response.response.responseFormat, 'json');
  assert.notStrictEqual(h.parameters.options.response.response.neverError, true);
  assert.strictEqual(h.onError, 'continueRegularOutput');
  assert.ok(!/key|token|secret|password|bearer|authorization/i.test(JSON.stringify(h.parameters)));
  assert.strictEqual(h.credentials, undefined);
});
t('parchar: cadena Leer matriz > Leer calendario > Años de festivos > Festivos Nager.Date > Prioridad y SLA > Regla de modo > Resultado', () => {
  const wf = parchado();
  const cadena = ['Leer matriz', 'Leer calendario', 'Años de festivos', 'Festivos Nager.Date', 'Prioridad y SLA', 'Regla de modo', 'Resultado'];
  for (let i = 0; i < cadena.length - 1; i++) assert.deepStrictEqual(destinos(wf, cadena[i]), [cadena[i + 1]], cadena[i]);
  assert.deepStrictEqual(destinos(wf, 'Falla de modelo'), ['Resultado']);
  assert.deepStrictEqual(destinos(wf, 'Resultado'), ['Actualizar medición']);
});
t('parchar: los 4 Code de la rama SLA/falla llevan el archivo nodo_prioridad_sla.js BYTE A BYTE; el Code es runOnceForAllItems', () => {
  const wf = parchado();
  for (const nom of ['Años de festivos', 'Prioridad y SLA', 'Regla de modo', 'Falla de modelo']) {
    const x = nodo(wf, nom);
    assert.strictEqual(x.type, 'n8n-nodes-base.code');
    assert.strictEqual(x.typeVersion, 2);
    assert.strictEqual(x.parameters.mode, 'runOnceForAllItems');
    assert.strictEqual(x.parameters.language, 'javaScript');
    assert.ok(x.parameters.jsCode === codigoSla, nom + ' no es byte a byte el archivo');
  }
});
t('parchar: no crea Redactor, Verificar formato, Aprobación, Registrar ni Errores', () => {
  const nombres = parchado().nodes.map((x) => x.name);
  for (const prohibido of ['Redactor', 'Verificar formato', 'Aprobación', 'Registrar', 'Errores']) assert.ok(!nombres.includes(prohibido), prohibido);
});
t('parchar: ids de nodo nuevos unicos y deterministas (mismo resultado dos veces)', () => {
  const a = parchado();
  const b = parchado();
  assert.deepStrictEqual(a, b);
  assert.strictEqual(new Set(a.nodes.map((x) => x.id)).size, 51);
});
t('validarFlujo: el flujo parchado no tiene problemas (con y sin el codigo de referencia)', () => {
  assert.deepStrictEqual(gen.validarFlujo(parchado(), { modelo: MODELO, codigoSla }), []);
  assert.deepStrictEqual(gen.validarFlujo(parchado(), { modelo: MODELO }), []);
});
t('validarFlujo: detecta conexiones a nodos inexistentes, nombres repetidos, Fecha de prueba activa, agente sin onError, modelo distinto, codigo alterado, nodo prohibido, id cambiado', () => {
  const base = parchado();
  const prueba = (mut, esperado) => {
    const wf = clon(base);
    mut(wf);
    const p = gen.validarFlujo(wf, { modelo: MODELO, codigoSla });
    assert.ok(p.some((x) => esperado.test(x)), 'no detecto ' + esperado + ' en: ' + JSON.stringify(p));
  };
  prueba((wf) => { wf.connections['Leer matriz'].main[0][0].node = 'No existe'; }, /conexi.n.*No existe|No existe/);
  prueba((wf) => { wf.nodes.push(clon(nodo(wf, 'Resultado'))); }, /repetid|duplicad/i);
  prueba((wf) => { nodo(wf, 'Fecha de prueba').disabled = false; }, /Fecha de prueba.*disabled/i);
  prueba((wf) => { delete nodo(wf, 'Validador').onError; }, /Validador.*onError/);
  prueba((wf) => { nodo(wf, 'Gemini respaldo').parameters.modelName = 'models/gemini-3-flash-preview'; }, /Gemini respaldo.*modelo/i);
  prueba((wf) => { nodo(wf, 'Regla de modo').parameters.jsCode += '\n//x'; }, /Regla de modo.*byte/i);
  prueba((wf) => { wf.nodes.push({ name: 'Registrar', type: 'n8n-nodes-base.code', typeVersion: 2, position: [0, 0], parameters: {} }); }, /prohibido.*Registrar|Registrar.*prohibido/i);
  prueba((wf) => { wf.id = 'otro'; }, /id del flujo/i);
  prueba((wf) => { wf.connections.Validador.main = [wf.connections.Validador.main[0]]; }, /Validador.*Falla de modelo/);
  prueba((wf) => { nodo(wf, 'Festivos Nager.Date').parameters.options.timeout = 30000; }, /Nager.*timeout/i);
});

// 3.1h: la forma de datos de `Resultado` (D-25, D-26) y el paquete G.3 con las salidas NUEVAS (prioridad_critica y falla_modelo).
const { armarPaquete } = require('./nodo_paquete.js');
t('compatibilidad: Regla de modo (transferir) y Falla de modelo alimentan Armar paquete de transferencia y Actualizar medición', () => {
  const s = slaCrit();
  const critica = correr({ prev: 'Prioridad y SLA', items: [s], nodos: nodosSla('Alto', 'Alta') })[0].json;
  const falla = correr({ prev: 'Enrutador', items: [{ error: 'x' }], nodos: { 'Preparar contexto': CTX } })[0].json;
  const wf = parchado();
  const cols = nodo(wf, 'Actualizar medición').parameters.columns.value;
  const usadas = Object.values(cols).map((v) => /\$json\.(\w+)/.exec(v)[1]).concat(['id_mensaje']);
  const ctxPaquete = { ...CTX, id_hilo: 'h-1', texto_modelo: 'texto ya enmascarado' };
  for (const [res, motivo] of [[critica, 'prioridad_critica'], [falla, 'falla_modelo']]) {
    for (const k of usadas) assert.ok(k in res, 'Actualizar medición lee ' + k + ' y falta en ' + motivo);
    assert.strictEqual(res.ruta_medicion, 'transferencia');
    assert.strictEqual(res.modo_registro, 'transferido');
    const p = armarPaquete({ res, ctx: ctxPaquete, contactoSolicitante: 'contacto@ejemplo.invalid', contactoTI: 'ti@ejemplo.invalid' });
    assert.ok(p.cuerpo.includes('motivo: ' + motivo));
    assert.ok(p.cuerpo.includes('transcripcion_enmascarada: texto ya enmascarado'));
    assert.ok(typeof res.mensaje === 'string' && typeof res.mensaje_sin_aviso === 'string');
  }
  // La rama aprobar tambien trae todas las llaves que lee Actualizar medición (motivo ausente = igual que "completo" antes de C1).
  const aprobar = correr({ prev: 'Prioridad y SLA', items: [correr({ prev: 'Festivos Nager.Date', items: [f26, f27], nodos: nodosSla('Medio', 'Baja') })[0].json], nodos: nodosSla('Medio', 'Baja') })[0].json;
  for (const k of usadas.filter((x) => x !== 'motivo')) assert.ok(k in aprobar, 'aprobar sin ' + k);
  assert.strictEqual(aprobar.ruta_medicion, 'completo');
  assert.strictEqual(aprobar.accion, 'responder');
});
t('rutaDentroDelRepo: el repo y sus subcarpetas SI; el directorio de respaldos fuera del repo NO', () => {
  const repo = path.join(__dirname, '..');
  assert.strictEqual(gen.rutaDentroDelRepo(repo), true);
  assert.strictEqual(gen.rutaDentroDelRepo(path.join(repo, 'flujos', 'x.json')), true);
  assert.strictEqual(gen.rutaDentroDelRepo(path.join(repo, '..', '3.4-PROJECT-otro', 'x.json')), false);
  assert.strictEqual(gen.rutaDentroDelRepo(path.join(require('os').homedir(), 'ariadna-respaldos', 'x.json')), false);
});

// Atajo Alto x Alta (T-07): el export crudo trae el codigo ANTERIOR de `Completitud`; el generador lo reemplaza por nodo_completitud.js.
const codigoCompletitud = fs.readFileSync(path.join(__dirname, 'nodo_completitud.js'), 'utf8');
t('parchar con codigoCompletitud: Completitud y Armar catalogo TI llevan el archivo byte a byte; validarFlujo lo exige', () => {
  const r = gen.parchar(baseConCredencialesFalsas(), { modelo: MODELO, codigoSla, codigoCompletitud });
  assert.strictEqual(nodo(r, 'Completitud').parameters.jsCode, codigoCompletitud);
  assert.strictEqual(nodo(r, 'Armar catálogo TI').parameters.jsCode, codigoCompletitud);
  assert.deepStrictEqual(gen.validarFlujo(r, { modelo: MODELO, codigoSla, codigoCompletitud }), []);
  nodo(r, 'Completitud').parameters.jsCode += '\n// x';
  assert.ok(gen.validarFlujo(r, { modelo: MODELO, codigoSla, codigoCompletitud }).some((p) => /Completitud.*byte/.test(p)));
});
t('parchar sin codigoCompletitud: no toca el codigo de Completitud (compatibilidad)', () => {
  const base = baseConCredencialesFalsas();
  const r = gen.parchar(base, { modelo: MODELO, codigoSla });
  assert.strictEqual(nodo(r, 'Completitud').parameters.jsCode, nodo(base, 'Completitud').parameters.jsCode);
});

console.log('\n' + n + ' pruebas del generador C1 pasan');
