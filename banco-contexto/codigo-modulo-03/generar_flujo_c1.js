// Generador del flujo del tramo C1 (patrón D-24): parcha el export CRUDO del flujo desplegado y escribe un JSON listo para `n8n import:workflow`.
//
// Uso:
//   node codigo/generar_flujo_c1.js <export-crudo.json> <id-del-modelo> [--salida <ruta>]
//   node codigo/generar_flujo_c1.js --verificar <export.json> <id-del-modelo>      (valida un export, p. ej. el de después del import)
//
// - El ID del modelo es un PARÁMETRO (no está escrito aquí). Si no empieza con `models/`, se antepone (como lo guarda n8n: `models/gemini-3-flash-preview`).
// - El export crudo lleva ids de credencial: la salida se escribe SOLO fuera del repo (por defecto `%USERPROFILE%\ariadna-respaldos\`).
// - No toca ningún prompt. No crea Redactor, Verificar formato, Aprobación, Registrar ni Errores (son del tramo C2).
// - Las credenciales y el id del flujo (`0dSZY5foxJ1mxWiv`) se conservan tal cual. Nunca se imprimen.
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');

const ID_FLUJO = '0dSZY5foxJ1mxWiv';
const NODOS_BASE = 42;
const NODOS_ESPERADOS = 51; // 42 + 9 nuevos
const AGENTES = ['Enrutador', 'Validador', 'Clasificador'];
const GEMINIS = ['Gemini principal', 'Gemini respaldo'];
const NUEVOS = ['Fecha de prueba', '¿Completo?', 'Leer matriz', 'Leer calendario', 'Años de festivos', 'Festivos Nager.Date', 'Prioridad y SLA', 'Regla de modo', 'Falla de modelo'];
const CODE_SLA = ['Años de festivos', 'Prioridad y SLA', 'Regla de modo', 'Falla de modelo']; // llevan nodo_prioridad_sla.js completo
const CODE_COMPLETITUD = ['Armar catálogo TI', 'Completitud']; // llevan nodo_completitud.js completo
const PROHIBIDOS = ['Redactor', 'Verificar formato', 'Aprobación', 'Registrar', 'Errores'];
const NOTA_TEMPORAL = 'TEMPORAL – retirar en V1';
const URL_NAGER = '=https://date.nager.at/api/v3/PublicHolidays/{{ $json.anio }}/MX';
const MATRIZ_ID = 'Hq3d888hOsfu85Nm'; // matriz_prioridad (docs/ENTORNO.md)
const CALENDARIOS_ID = 'XWZccS4md9NKMhED'; // calendarios (docs/ENTORNO.md)

function normalizarModelo(id) {
  const s = typeof id === 'string' ? id.trim() : '';
  if (!/^(models\/)?[A-Za-z0-9][A-Za-z0-9._-]*$/.test(s)) throw new Error('ID de modelo inválido (vacío o con caracteres no permitidos)');
  return s.startsWith('models/') ? s : 'models/' + s;
}

const clon = (x) => JSON.parse(JSON.stringify(x));
// Id de nodo determinista (misma entrada => mismo JSON), con forma de UUID v4.
function idNodo(nombre) {
  const h = crypto.createHash('sha1').update('ariadna-c1:' + nombre).digest('hex');
  return h.slice(0, 8) + '-' + h.slice(8, 12) + '-4' + h.slice(13, 16) + '-8' + h.slice(17, 20) + '-' + h.slice(20, 32);
}

const JS_FECHA_PRUEBA = [
  '// TEMPORAL – retirar en V1 (D-21, opción A). Desactivado por defecto; solo se activa para la corrida de T-20.',
  '// Conserva chatInput y sessionId y fija recibido_en_prueba. El valor es constante: nunca se lee del texto del usuario (BR-10).',
  "return $input.all().map((i) => ({ json: { ...i.json, recibido_en_prueba: '2026-12-24T16:00:00-06:00' } }));",
  '',
].join('\n');

const code = (jsCode) => ({ mode: 'runOnceForAllItems', language: 'javaScript', jsCode });
const tabla = (id, nombre, condiciones, extra) => ({
  resource: 'row', operation: 'get',
  dataTableId: { __rl: true, mode: 'id', value: id, cachedResultName: nombre },
  matchType: 'allConditions',
  filters: { conditions: condiciones.map(([keyName, keyValue]) => ({ keyName, condition: 'eq', keyValue })) },
  ...extra,
});

function nuevosNodos(codigoSla) {
  const n = (name, type, typeVersion, position, parameters, extra = {}) => ({ id: idNodo(name), name, type, typeVersion, position, parameters, ...extra });
  return [
    n('Fecha de prueba', 'n8n-nodes-base.code', 2, [140, 120], code(JS_FECHA_PRUEBA), { disabled: true, notes: NOTA_TEMPORAL, notesInFlow: true }),
    n('¿Completo?', 'n8n-nodes-base.if', 2.3, [5880, 1000], {
      conditions: {
        options: { caseSensitive: true, leftValue: '', typeValidation: 'strict', version: 2 },
        conditions: [{ id: 'c1', leftValue: '={{ $json.estado }}', rightValue: 'completo', operator: { type: 'string', operation: 'equals' } }],
        combinator: 'and',
      },
      options: {},
    }),
    n('Leer matriz', 'n8n-nodes-base.dataTable', 1.1, [5880, 1360], tabla(MATRIZ_ID, 'matriz_prioridad', [['empresa_id', 'ALFA']], { returnAll: true }), { alwaysOutputData: true }),
    n('Leer calendario', 'n8n-nodes-base.dataTable', 1.1, [6160, 1360], tabla(CALENDARIOS_ID, 'calendarios', [['empresa_id', 'ALFA'], ['mesa', 'TI']], { returnAll: false, limit: 1 }), { alwaysOutputData: true, executeOnce: true }),
    n('Años de festivos', 'n8n-nodes-base.code', 2, [6440, 1360], code(codigoSla)),
    n('Festivos Nager.Date', 'n8n-nodes-base.httpRequest', 4.2, [6720, 1360], {
      method: 'GET', url: URL_NAGER,
      options: { timeout: 5000, response: { response: { fullResponse: true, responseFormat: 'json' } } },
    }, { onError: 'continueRegularOutput' }),
    n('Prioridad y SLA', 'n8n-nodes-base.code', 2, [7000, 1360], code(codigoSla)),
    n('Regla de modo', 'n8n-nodes-base.code', 2, [7280, 1360], code(codigoSla)),
    n('Falla de modelo', 'n8n-nodes-base.code', 2, [4480, 1300], code(codigoSla)),
  ];
}

const enlace = (node) => ({ node, type: 'main', index: 0 });

// Devuelve una COPIA parchada del flujo (un solo workflow, no el arreglo del export).
function parchar(wfEntrada, { modelo, codigoSla, codigoCompletitud }) {
  const nombreModelo = normalizarModelo(modelo);
  if (typeof codigoSla !== 'string' || codigoSla.length === 0) throw new Error('Falta el código de nodo_prioridad_sla.js');
  const wf = clon(wfEntrada);
  const existentes = new Set(wf.nodes.map((x) => x.name));
  for (const nombre of NUEVOS) if (existentes.has(nombre)) throw new Error('El nodo ya existe (¿flujo ya parchado?): ' + nombre);
  for (const nombre of ['Entrada (Chat)', 'Normalizar', 'Completitud', 'Resultado', ...AGENTES, ...GEMINIS]) {
    if (!existentes.has(nombre)) throw new Error('Falta el nodo base: ' + nombre);
  }

  // Modelo de prueba (D-33) en ambos Gemini; la temperatura y lo demás no se tocan.
  for (const g of GEMINIS) wf.nodes.find((x) => x.name === g).parameters.modelName = nombreModelo;
  // Falla de modelo (D-27b): salida de error en los 3 agentes (ajuste del nodo, no de parameters).
  for (const a of AGENTES) wf.nodes.find((x) => x.name === a).onError = 'continueErrorOutput';

  // Atajo Alto x Alta (T-07): el export crudo trae el código anterior de `Completitud`; el mismo archivo va en `Armar catálogo TI`.
  if (codigoCompletitud !== undefined) {
    if (typeof codigoCompletitud !== 'string' || codigoCompletitud.length === 0) throw new Error('Falta el código de nodo_completitud.js');
    for (const nombre of CODE_COMPLETITUD) {
      const x = wf.nodes.find((y) => y.name === nombre);
      if (!x) throw new Error('Falta el nodo base: ' + nombre);
      x.parameters.jsCode = codigoCompletitud;
    }
  }

  wf.nodes.push(...nuevosNodos(codigoSla));

  const c = wf.connections;
  c['Entrada (Chat)'] = { main: [[enlace('Fecha de prueba')]] };
  c['Fecha de prueba'] = { main: [[enlace('Normalizar')]] };
  c['Completitud'] = { main: [[enlace('¿Completo?')]] };
  c['¿Completo?'] = { main: [[enlace('Leer matriz')], [enlace('Resultado')]] };
  c['Leer matriz'] = { main: [[enlace('Leer calendario')]] };
  c['Leer calendario'] = { main: [[enlace('Años de festivos')]] };
  c['Años de festivos'] = { main: [[enlace('Festivos Nager.Date')]] };
  c['Festivos Nager.Date'] = { main: [[enlace('Prioridad y SLA')]] };
  c['Prioridad y SLA'] = { main: [[enlace('Regla de modo')]] };
  c['Regla de modo'] = { main: [[enlace('Resultado')]] };
  c['Falla de modelo'] = { main: [[enlace('Resultado')]] };
  for (const a of AGENTES) c[a] = { ...c[a], main: [(c[a].main || [[]])[0], [enlace('Falla de modelo')]] };
  return wf;
}

const destinosDe = (wf, de, salida) => (((wf.connections[de] || {}).main || [])[salida] || []).map((x) => x.node);
const lista = (a) => JSON.stringify(a);

// Devuelve la lista de problemas (vacía = bien). Sirve para el JSON generado y para el export posterior al import.
function validarFlujo(wf, { modelo, codigoSla, codigoCompletitud } = {}) {
  const p = [];
  const nodos = wf.nodes || [];
  const porNombre = new Map();
  for (const x of nodos) {
    if (porNombre.has(x.name)) p.push('Nombre repetido: ' + x.name);
    porNombre.set(x.name, x);
  }
  const ids = nodos.map((x) => x.id);
  if (new Set(ids).size !== ids.length) p.push('Ids de nodo repetidos');
  if (nodos.length !== NODOS_ESPERADOS) p.push('Conteo de nodos: ' + nodos.length + ' (esperado ' + NODOS_ESPERADOS + ' = ' + NODOS_BASE + ' + ' + NUEVOS.length + ')');
  if (wf.id !== ID_FLUJO) p.push('id del flujo distinto de ' + ID_FLUJO);
  if (!wf.settings || wf.settings.availableInMCP !== true) p.push('settings.availableInMCP debe ser true');

  for (const [de, salidas] of Object.entries(wf.connections || {})) {
    if (!porNombre.has(de)) p.push('Conexión desde nodo inexistente: ' + de);
    for (const [tipo, ramas] of Object.entries(salidas)) {
      for (const rama of ramas) for (const e of rama || []) if (!porNombre.has(e.node)) p.push('Conexión hacia nodo inexistente: ' + de + ' (' + tipo + ') -> ' + e.node);
    }
  }
  for (const nombre of NUEVOS) if (!porNombre.has(nombre)) p.push('Falta el nodo nuevo: ' + nombre);
  for (const nombre of PROHIBIDOS) if (porNombre.has(nombre)) p.push('Nodo prohibido en C1 (es de C2): ' + nombre);

  const esperaDestino = (de, salida, destino, etiqueta) => {
    const d = destinosDe(wf, de, salida);
    if (lista(d) !== lista(destino)) p.push((etiqueta || de + ' main[' + salida + ']') + ': va a ' + lista(d) + ', esperado ' + lista(destino));
  };
  if (porNombre.size) {
    esperaDestino('Entrada (Chat)', 0, ['Fecha de prueba']);
    esperaDestino('Fecha de prueba', 0, ['Normalizar']);
    esperaDestino('Completitud', 0, ['¿Completo?']);
    esperaDestino('¿Completo?', 0, ['Leer matriz']);
    esperaDestino('¿Completo?', 1, ['Resultado']);
    esperaDestino('Leer matriz', 0, ['Leer calendario']);
    esperaDestino('Leer calendario', 0, ['Años de festivos']);
    esperaDestino('Años de festivos', 0, ['Festivos Nager.Date']);
    esperaDestino('Festivos Nager.Date', 0, ['Prioridad y SLA']);
    esperaDestino('Prioridad y SLA', 0, ['Regla de modo']);
    esperaDestino('Regla de modo', 0, ['Resultado']);
    esperaDestino('Falla de modelo', 0, ['Resultado']);
    esperaDestino('Resultado', 0, ['Actualizar medición']);
    esperaDestino('Enrutador', 0, ['Interpretar ruta']);
    esperaDestino('Validador', 0, ['Clasificador']);
    esperaDestino('Clasificador', 0, ['Completitud']);
  }

  const f = porNombre.get('Fecha de prueba');
  if (f) {
    if (f.disabled !== true) p.push('Fecha de prueba: disabled debe ser true');
    if (!String(f.notes || '').includes(NOTA_TEMPORAL)) p.push('Fecha de prueba: la nota debe contener "' + NOTA_TEMPORAL + '"');
  }
  for (const a of AGENTES) {
    const x = porNombre.get(a);
    if (!x) { p.push('Falta el agente ' + a); continue; }
    if (x.onError !== 'continueErrorOutput') p.push(a + ': onError debe ser continueErrorOutput');
    const d = destinosDe(wf, a, 1);
    if (lista(d) !== lista(['Falla de modelo'])) p.push(a + ': la salida de error (main[1]) debe ir a Falla de modelo, va a ' + lista(d));
  }
  if (modelo !== undefined) {
    const esperado = normalizarModelo(modelo);
    for (const g of GEMINIS) {
      const x = porNombre.get(g);
      const actual = x && x.parameters ? x.parameters.modelName : undefined;
      if (actual !== esperado) p.push(g + ': modelo es ' + actual + ', esperado ' + esperado);
      if (x && (!x.parameters.options || x.parameters.options.temperature !== 0)) p.push(g + ': la temperatura debe ser 0');
      if (x && (!x.credentials || !x.credentials.googlePalmApi)) p.push(g + ': sin credencial googlePalmApi');
    }
  }
  const h = porNombre.get('Festivos Nager.Date');
  if (h) {
    const o = (h.parameters && h.parameters.options) || {};
    if (h.parameters.url !== URL_NAGER) p.push('Festivos Nager.Date: URL distinta de la esperada');
    if (o.timeout !== 5000) p.push('Festivos Nager.Date: timeout debe ser 5000');
    if (!(o.response && o.response.response && o.response.response.fullResponse === true)) p.push('Festivos Nager.Date: fullResponse debe ser true');
    if (h.onError !== 'continueRegularOutput') p.push('Festivos Nager.Date: onError debe ser continueRegularOutput');
  }
  const lm = porNombre.get('Leer matriz');
  if (lm && !(lm.alwaysOutputData === true)) p.push('Leer matriz: alwaysOutputData debe ser true');
  const lc = porNombre.get('Leer calendario');
  if (lc && !(lc.alwaysOutputData === true && lc.executeOnce === true)) p.push('Leer calendario: alwaysOutputData y executeOnce deben ser true');
  if (codigoSla !== undefined) {
    for (const nombre of CODE_SLA) {
      const x = porNombre.get(nombre);
      if (x && x.parameters.jsCode !== codigoSla) p.push(nombre + ': el código no es byte a byte el de nodo_prioridad_sla.js');
    }
  }
  if (codigoCompletitud !== undefined) {
    for (const nombre of CODE_COMPLETITUD) {
      const x = porNombre.get(nombre);
      if (x && x.parameters.jsCode !== codigoCompletitud) p.push(nombre + ': el código no es byte a byte el de nodo_completitud.js');
    }
  }
  return p;
}

const norm = (r) => path.resolve(r).replace(/[\\/]+$/, '').toLowerCase();
function rutaDentroDelRepo(ruta) {
  const repo = norm(path.join(__dirname, '..'));
  const r = norm(ruta);
  return r === repo || r.startsWith(repo + path.sep);
}

const leerFlujo = (archivo) => {
  const j = JSON.parse(fs.readFileSync(archivo, 'utf8'));
  return Array.isArray(j) ? { arreglo: true, wf: j[0] } : { arreglo: false, wf: j };
};

function main(argv) {
  const codigoSla = fs.readFileSync(path.join(__dirname, 'nodo_prioridad_sla.js'), 'utf8');
  const codigoCompletitud = fs.readFileSync(path.join(__dirname, 'nodo_completitud.js'), 'utf8');
  if (argv[0] === '--verificar') {
    const [, archivo, modelo] = argv;
    if (!archivo || !modelo) throw new Error('Uso: --verificar <export.json> <id-del-modelo>');
    const { wf } = leerFlujo(archivo);
    const problemas = validarFlujo(wf, { modelo, codigoSla, codigoCompletitud });
    resumen(wf, problemas);
    return problemas.length === 0 ? 0 : 1;
  }
  const i = argv.indexOf('--salida');
  const salidaArg = i >= 0 ? argv.splice(i, 2)[1] : undefined;
  const [crudo, modelo] = argv;
  if (!crudo || !modelo) throw new Error('Uso: node codigo/generar_flujo_c1.js <export-crudo.json> <id-del-modelo> [--salida <ruta>]');
  const marca = new Date().toISOString().replace(/[-:]/g, '').replace(/\..*/, '').replace('T', '-');
  const salida = path.resolve(salidaArg || path.join(os.homedir(), 'ariadna-respaldos', 'ariadna-capa1-c1-' + marca + '.json'));
  if (rutaDentroDelRepo(salida)) throw new Error('La salida no puede estar dentro del repo (lleva ids de credencial): ' + salida);
  if (norm(salida) === norm(crudo)) throw new Error('La salida no puede ser el export crudo (es la copia de reversión)');
  if (fs.existsSync(salida)) throw new Error('La salida ya existe; no se sobrescribe: ' + salida);
  const { arreglo, wf } = leerFlujo(crudo);
  const parchado = parchar(wf, { modelo, codigoSla, codigoCompletitud });
  const problemas = validarFlujo(parchado, { modelo, codigoSla, codigoCompletitud });
  resumen(parchado, problemas);
  if (problemas.length) return 1;
  fs.mkdirSync(path.dirname(salida), { recursive: true });
  fs.writeFileSync(salida, JSON.stringify(arreglo ? [parchado] : parchado, null, 2) + '\n', 'utf8');
  console.log('Escrito: ' + salida);
  return 0;
}

// Resumen sin secretos: nunca imprime credenciales ni parámetros.
function resumen(wf, problemas) {
  const nodos = wf.nodes || [];
  const por = (nombre) => nodos.find((x) => x.name === nombre);
  console.log('nodos: ' + nodos.length + ' | active: ' + wf.active + ' | id coincide: ' + (wf.id === ID_FLUJO));
  console.log('modelos: ' + GEMINIS.map((g) => g + '=' + (por(g) && por(g).parameters.modelName)).join(' | '));
  console.log('onError agentes: ' + AGENTES.map((a) => a + '=' + (por(a) && por(a).onError)).join(' | '));
  console.log('Fecha de prueba disabled: ' + (por('Fecha de prueba') && por('Fecha de prueba').disabled));
  console.log(problemas.length ? 'PROBLEMAS (' + problemas.length + '):\n- ' + problemas.join('\n- ') : 'validación: sin problemas');
}

module.exports = { normalizarModelo, parchar, validarFlujo, rutaDentroDelRepo, NUEVOS, NODOS_ESPERADOS };

if (require.main === module) {
  try {
    process.exitCode = main(process.argv.slice(2));
  } catch (e) {
    console.error('Error: ' + e.message);
    process.exitCode = 1;
  }
}
