// Generador del flujo del tramo C2 (patrón D-24): parcha el export CRUDO del flujo desplegado (51 nodos de C1) y escribe un JSON listo
// para `n8n import:workflow`. También genera el flujo aparte `Ariadna · Errores`, escanea secretos y saniza el export para el repo (D-19).
//
// Uso:
//   node codigo/generar_flujo_c2.js --errores [--salida <ruta>]                                   flujo `Ariadna · Errores` (3 nodos; se importa PRIMERO)
//   node codigo/generar_flujo_c2.js <export-crudo.json> <id-flujo-errores> [--salida <ruta>]      flujo principal parchado (69 nodos)
//   node codigo/generar_flujo_c2.js --verificar <export.json> <id-flujo-errores>                   valida un export (p. ej. el de después del import)
//   node codigo/generar_flujo_c2.js --verificar-errores <export.json>
//   node codigo/generar_flujo_c2.js --sanear <export.json>                                         escanea secretos (no escribe nada)
//   node codigo/generar_flujo_c2.js --exportar <export-crudo.json> <destino.json> <nombre> <descripcion>   saniza + escanea + escribe (no sobrescribe)
//
// - El export crudo lleva ids de credencial: las salidas de generación se escriben SOLO fuera del repo (por defecto `%USERPROFILE%\ariadna-respaldos\`).
// - El prompt del Redactor se lee de `codigo/prompt_redactor.txt`; el usuario lo aprueba ANTES de desplegar (regla del brief).
// - No toca el modelo de Gemini ni ningún prompt de los agentes existentes. Nunca imprime credenciales ni parámetros.
const fs = require('fs');
const os = require('os');
const path = require('path');
const crypto = require('crypto');
const { COLUMNAS_TICKET } = require('./nodo_aprobacion_registro.js');

const ID_FLUJO = '0dSZY5foxJ1mxWiv';
const NODOS_BASE = 51;
const NODOS_ESPERADOS = 69; // 51 − 1 (Fecha de prueba) + 19
const AGENTES_C1 = ['Enrutador', 'Validador', 'Clasificador'];
const GEMINIS = ['Gemini principal', 'Gemini respaldo'];
const NUEVOS = ['¿Aprobar?', 'Armar entrada Redactor', 'Redactor', 'Parser Redactor', 'Verificar formato', '¿Reintentar?', 'Borrador',
  'Leer mesa de aprobación', 'Armar correo de aprobación', 'Aprobación', 'Decisión', '¿Decisión?', 'Leer folio', 'Calcular folio',
  '¿Folio existe?', 'Actualizar folio', 'Crear folio', 'Registrar', 'Mensaje de decisión'];
const CODE_SLA = ['Años de festivos', 'Prioridad y SLA', 'Regla de modo', 'Falla de modelo']; // llevan nodo_prioridad_sla.js completo
const CODE_APROBACION = ['Armar entrada Redactor', 'Verificar formato', 'Borrador', 'Armar correo de aprobación', 'Decisión', 'Calcular folio', 'Mensaje de decisión'];
const TEMPORAL = 'Fecha de prueba';
// Data tables (docs/ENTORNO.md)
const T_MESAS = ['1GENwrzGGfMgYHJE', 'mesas'];
const T_FOLIOS = ['wUwmT8gB8lXjJXdJ', 'folios'];
const T_TICKETS = ['6z9P8dc2EK4ZQF3H', 'tickets_remedy'];
const T_ERRORES = ['DXkAArEyjiWSIjur', 'errores'];
const COLUMNAS_ERRORES = ['workflow', 'nodo', 'mensaje_error', 'hora', 'id_mensaje'];
const ESQUEMA_REDACTOR = JSON.stringify({
  type: 'object',
  properties: { resumen: { type: 'string' }, descripcion: { type: 'string' } },
  required: ['resumen', 'descripcion'],
}, null, 2);

const clon = (x) => JSON.parse(JSON.stringify(x));
const enlace = (node, tipo = 'main', index = 0) => ({ node, type: tipo, index });
// Id de nodo determinista (misma entrada => mismo JSON), con forma de UUID v4.
function idNodo(nombre) {
  const h = crypto.createHash('sha1').update('ariadna-c2:' + nombre).digest('hex');
  return h.slice(0, 8) + '-' + h.slice(8, 12) + '-4' + h.slice(13, 16) + '-8' + h.slice(17, 20) + '-' + h.slice(20, 32);
}

const code = (jsCode) => ({ mode: 'runOnceForAllItems', language: 'javaScript', jsCode });
const ref = ([id, nombre]) => ({ __rl: true, mode: 'id', value: id, cachedResultName: nombre });
const condicionesTabla = (cs) => ({ conditions: cs.map(([keyName, keyValue]) => ({ keyName, condition: 'eq', keyValue })) });
const leer = (tabla, cs, extra) => ({ resource: 'row', operation: 'get', dataTableId: ref(tabla), matchType: 'allConditions', filters: condicionesTabla(cs), ...extra });
const esquemaDe = (llaves) => llaves.map((id) => ({ id, displayName: id, required: false, defaultMatch: false, display: true, type: 'string', canBeUsedToMatch: true }));
const columnas = (valores) => ({ mappingMode: 'defineBelow', value: valores, schema: esquemaDe(Object.keys(valores)) });
const insertar = (tabla, valores) => ({ dataTableId: ref(tabla), columns: columnas(valores) });
const actualizar = (tabla, cs, valores) => ({
  operation: 'update', dataTableId: ref(tabla), matchType: 'allConditions',
  filters: { conditions: cs.map(([keyName, keyValue]) => ({ keyName, keyValue })) }, columns: columnas(valores),
});
const si = (izq, der) => ({
  conditions: {
    options: { caseSensitive: true, leftValue: '', typeValidation: 'strict', version: 2 },
    conditions: [{ id: 'c1', leftValue: izq, rightValue: der, operator: { type: 'string', operation: 'equals' } }],
    combinator: 'and',
  },
  options: {},
});
const EMPRESA = "={{ $('Preparar contexto').first().json.empresa_id }}";
const MESA = "={{ $('Regla de modo').first().json.mesa }}";
const ANIO_RELOJ = "={{ $now.setZone('America/Mexico_City').toFormat('yyyy') }}";
const DE_FOLIO = (campo) => "={{ $('Calcular folio').first().json.fila." + campo + ' }}';

function validarPrompt(prompt) {
  if (typeof prompt !== 'string' || prompt.trim() === '') throw new Error('Falta el prompt del Redactor (codigo/prompt_redactor.txt)');
  if (prompt.includes('{{')) throw new Error('El prompt del Redactor no puede contener "{{": n8n lo evaluaría como expresión');
}

// ---------------------------------------------------------------- nodos nuevos del flujo principal
function nuevosNodos(base, { codigoAprobacion, promptRedactor }) {
  const porNombre = (nombre) => {
    const x = base.nodes.find((y) => y.name === nombre);
    if (!x) throw new Error('Falta el nodo base: ' + nombre);
    return x;
  };
  const agente = porNombre('Clasificador');
  const parser = porNombre('Parser Clasificador');
  const conmutador = porNombre('Acción');
  const condicional = porNombre('¿Completo?');
  const correo = porNombre('Enviar paquete a TI');
  const n = (name, type, typeVersion, position, parameters, extra = {}) => ({ id: idNodo(name), name, type, typeVersion, position, parameters, ...extra });
  const codigo = (name, position) => n(name, 'n8n-nodes-base.code', 2, position, code(codigoAprobacion));
  const si_ = (name, position, izq, der) => n(name, condicional.type, condicional.typeVersion, position, si(izq, der));
  const X = 7560, Y1 = 1700, Y2 = 2000, P = 280;

  const redactor = {
    ...clon(agente), id: idNodo('Redactor'), name: 'Redactor', position: [X + 2 * P, Y1],
    parameters: { promptType: 'define', text: '={{ $json.entrada }}', hasOutputParser: true, needsFallback: true, options: { systemMessage: '=' + promptRedactor } },
  };
  delete redactor.notes;

  const filaTicket = {};
  for (const c of COLUMNAS_TICKET) filaTicket[c] = "={{ $('Calcular folio').first().json.ticket." + c + ' }}';

  return [
    si_('¿Aprobar?', [X, Y1], '={{ $json.modo }}', 'aprobar'),
    codigo('Armar entrada Redactor', [X + P, Y1]),
    redactor,
    n('Parser Redactor', parser.type, parser.typeVersion, [X + 2 * P + 96, Y1 + 216], { schemaType: 'manual', inputSchema: ESQUEMA_REDACTOR }),
    codigo('Verificar formato', [X + 3 * P + 120, Y1]),
    si_('¿Reintentar?', [X + 4 * P + 120, Y1], '={{ String($json.reintentar) }}', 'true'),
    codigo('Borrador', [X + 5 * P + 120, Y1]),
    n('Leer mesa de aprobación', 'n8n-nodes-base.dataTable', 1.1, [X + 6 * P + 120, Y1],
      leer(T_MESAS, [['empresa_id', EMPRESA], ['mesa', MESA]], { returnAll: false, limit: 1 }), { alwaysOutputData: true }),
    codigo('Armar correo de aprobación', [X + 7 * P + 120, Y1]),
    n('Aprobación', correo.type, 2.2, [X + 8 * P + 120, Y1], {
      resource: 'message', operation: 'sendAndWait',
      sendTo: "={{ $('Leer mesa de aprobación').first().json.contacto }}",
      subject: '={{ $json.asunto }}', message: '={{ $json.cuerpo_html }}', responseType: 'approval',
      approvalOptions: { values: { approvalType: 'double', approveLabel: 'Aprobar', disapproveLabel: 'Rechazar' } },
      options: { limitWaitTime: { values: { limitType: 'afterTimeInterval', resumeAmount: 24, resumeUnit: 'hours' } }, appendAttribution: false },
    }, { credentials: clon(correo.credentials), alwaysOutputData: true }),
    codigo('Decisión', [X, Y2]),
    n('¿Decisión?', conmutador.type, conmutador.typeVersion, [X + P, Y2], {
      rules: {
        values: ['aprobado', 'rechazado'].map((v, i) => ({
          conditions: {
            options: { caseSensitive: true, leftValue: '', typeValidation: 'strict', version: 2 },
            conditions: [{ id: 'd' + i, leftValue: '={{ $json.decision }}', rightValue: v, operator: { type: 'string', operation: 'equals' } }],
            combinator: 'and',
          },
          renameOutput: true, outputKey: v,
        })),
      },
      options: { fallbackOutput: 'extra', renameFallbackOutput: 'expirado' },
    }),
    n('Leer folio', 'n8n-nodes-base.dataTable', 1.1, [X + 2 * P, Y2 - 100],
      leer(T_FOLIOS, [['empresa_id', EMPRESA], ['mesa', MESA], ['anio', ANIO_RELOJ]], { returnAll: false, limit: 1 }), { alwaysOutputData: true }),
    codigo('Calcular folio', [X + 3 * P, Y2 - 100]),
    si_('¿Folio existe?', [X + 4 * P, Y2 - 100], '={{ String($json.existe) }}', 'true'),
    n('Actualizar folio', 'n8n-nodes-base.dataTable', 1.1, [X + 5 * P, Y2 - 220],
      actualizar(T_FOLIOS, [['empresa_id', DE_FOLIO('empresa_id')], ['mesa', DE_FOLIO('mesa')], ['anio', DE_FOLIO('anio')]], { ultimo_consecutivo: DE_FOLIO('ultimo_consecutivo') })),
    n('Crear folio', 'n8n-nodes-base.dataTable', 1.1, [X + 5 * P, Y2 + 20],
      insertar(T_FOLIOS, { empresa_id: DE_FOLIO('empresa_id'), mesa: DE_FOLIO('mesa'), anio: DE_FOLIO('anio'), ultimo_consecutivo: DE_FOLIO('ultimo_consecutivo') })),
    n('Registrar', 'n8n-nodes-base.dataTable', 1.1, [X + 6 * P, Y2 - 100], insertar(T_TICKETS, filaTicket)),
    codigo('Mensaje de decisión', [X + 7 * P, Y2 - 100]),
  ];
}

// Devuelve una COPIA parchada del flujo (un solo workflow, no el arreglo del export).
function parchar(wfEntrada, { codigoSla, codigoAprobacion, promptRedactor, idFlujoErrores }) {
  if (typeof codigoSla !== 'string' || codigoSla.length === 0) throw new Error('Falta el código de nodo_prioridad_sla.js');
  if (typeof codigoAprobacion !== 'string' || codigoAprobacion.length === 0) throw new Error('Falta el código de nodo_aprobacion_registro.js');
  if (typeof idFlujoErrores !== 'string' || idFlujoErrores.trim() === '') throw new Error('Falta el id del flujo de errores (settings.errorWorkflow): importa primero `Ariadna · Errores`');
  validarPrompt(promptRedactor);
  const wf = clon(wfEntrada);
  const existentes = new Set(wf.nodes.map((x) => x.name));
  for (const nombre of NUEVOS) if (existentes.has(nombre)) throw new Error('El nodo ya existe (¿flujo ya parchado?): ' + nombre);
  for (const nombre of [TEMPORAL, 'Entrada (Chat)', 'Normalizar', 'Regla de modo', 'Resultado', 'Actualizar medición', ...AGENTES_C1, ...GEMINIS, ...CODE_SLA]) {
    if (!existentes.has(nombre)) throw new Error('Falta el nodo base: ' + nombre);
  }

  const nuevos = nuevosNodos(wf, { codigoAprobacion, promptRedactor });
  // Retiro del nodo temporal (D-21, D-44): Entrada (Chat) va directo a Normalizar.
  wf.nodes = wf.nodes.filter((x) => x.name !== TEMPORAL);
  delete wf.connections[TEMPORAL];
  wf.connections['Entrada (Chat)'] = { main: [[enlace('Normalizar')]] };

  // Los 4 nodos SLA se re-pegan byte a byte (el pie ahora reconoce `Redactor`).
  for (const nombre of CODE_SLA) wf.nodes.find((x) => x.name === nombre).parameters.jsCode = codigoSla;

  // `Actualizar medición`: decisión, estado (de `estado_solicitud`, nunca de `$json.estado`) y hora de registro.
  const am = wf.nodes.find((x) => x.name === 'Actualizar medición');
  const nuevosValores = {
    decision_aprobacion: "={{ $json.decision_aprobacion || '' }}",
    estado: "={{ $json.estado_solicitud || '' }}",
    registrado_en: "={{ $json.registrado_en || $('Preparar medición').first().json.registrado_en }}",
  };
  am.parameters.columns.value = { ...am.parameters.columns.value, ...nuevosValores };
  const ids = new Set(am.parameters.columns.schema.map((s) => s.id));
  for (const s of esquemaDe(Object.keys(nuevosValores))) if (!ids.has(s.id)) am.parameters.columns.schema.push(s);

  wf.nodes.push(...nuevos);
  const c = wf.connections;
  c['Regla de modo'] = { main: [[enlace('¿Aprobar?')]] };
  c['¿Aprobar?'] = { main: [[enlace('Armar entrada Redactor')], [enlace('Resultado')]] };
  c['Armar entrada Redactor'] = { main: [[enlace('Redactor')]] };
  c['Redactor'] = { main: [[enlace('Verificar formato')], [enlace('Falla de modelo')]] };
  c['Verificar formato'] = { main: [[enlace('¿Reintentar?')]] };
  c['¿Reintentar?'] = { main: [[enlace('Armar entrada Redactor')], [enlace('Borrador')]] };
  c['Borrador'] = { main: [[enlace('Leer mesa de aprobación')]] };
  c['Leer mesa de aprobación'] = { main: [[enlace('Armar correo de aprobación')]] };
  c['Armar correo de aprobación'] = { main: [[enlace('Aprobación')]] };
  c['Aprobación'] = { main: [[enlace('Decisión')]] };
  c['Decisión'] = { main: [[enlace('¿Decisión?')]] };
  c['¿Decisión?'] = { main: [[enlace('Leer folio')], [enlace('Mensaje de decisión')], [enlace('Mensaje de decisión')]] };
  c['Leer folio'] = { main: [[enlace('Calcular folio')]] };
  c['Calcular folio'] = { main: [[enlace('¿Folio existe?')]] };
  c['¿Folio existe?'] = { main: [[enlace('Actualizar folio')], [enlace('Crear folio')]] };
  c['Actualizar folio'] = { main: [[enlace('Registrar')]] };
  c['Crear folio'] = { main: [[enlace('Registrar')]] };
  c['Registrar'] = { main: [[enlace('Mensaje de decisión')]] };
  c['Mensaje de decisión'] = { main: [[enlace('Resultado')]] };
  // Sub-nodos de IA: el Redactor comparte los dos Gemini (índice 0 = principal, 1 = respaldo) y tiene su propio parser.
  c['Gemini principal'].ai_languageModel[0].push(enlace('Redactor', 'ai_languageModel', 0));
  c['Gemini respaldo'].ai_languageModel[0].push(enlace('Redactor', 'ai_languageModel', 1));
  c['Parser Redactor'] = { ai_outputParser: [[enlace('Redactor', 'ai_outputParser', 0)]] };

  wf.settings = { ...wf.settings, errorWorkflow: idFlujoErrores };
  return wf;
}

const destinosDe = (wf, de, salida, tipo = 'main') => ((((wf.connections || {})[de] || {})[tipo] || [])[salida] || []).map((x) => x.node);
const lista = (a) => JSON.stringify(a);

// Devuelve la lista de problemas (vacía = bien). Sirve para el JSON generado y para el export posterior al import.
function validarFlujo(wf, { codigoSla, codigoAprobacion, promptRedactor, idFlujoErrores } = {}) {
  const p = [];
  const nodos = wf.nodes || [];
  const porNombre = new Map();
  for (const x of nodos) {
    if (porNombre.has(x.name)) p.push('Nombre repetido: ' + x.name);
    porNombre.set(x.name, x);
  }
  const ids = nodos.map((x) => x.id);
  if (new Set(ids).size !== ids.length) p.push('Ids de nodo repetidos');
  if (nodos.length !== NODOS_ESPERADOS) p.push('Conteo de nodos: ' + nodos.length + ' (esperado ' + NODOS_ESPERADOS + ' = ' + NODOS_BASE + ' − 1 + ' + NUEVOS.length + ')');
  if (wf.id !== ID_FLUJO) p.push('id del flujo distinto de ' + ID_FLUJO);
  if (!wf.settings || wf.settings.availableInMCP !== true) p.push('settings.availableInMCP debe ser true');
  if (!wf.settings || !wf.settings.errorWorkflow) p.push('settings.errorWorkflow falta (FR-29)');
  else if (idFlujoErrores !== undefined && wf.settings.errorWorkflow !== idFlujoErrores) p.push('settings.errorWorkflow no es el id del flujo de errores esperado');

  for (const [de, salidas] of Object.entries(wf.connections || {})) {
    if (!porNombre.has(de)) p.push('Conexión desde nodo inexistente: ' + de);
    for (const [tipo, ramas] of Object.entries(salidas)) {
      for (const rama of ramas) for (const e of rama || []) if (!porNombre.has(e.node)) p.push('Conexión hacia nodo inexistente: ' + de + ' (' + tipo + ') -> ' + e.node);
    }
  }
  for (const nombre of NUEVOS) if (!porNombre.has(nombre)) p.push('Falta el nodo nuevo: ' + nombre);
  if (porNombre.has(TEMPORAL)) p.push('El nodo temporal "' + TEMPORAL + '" debe retirarse en V1');
  if (JSON.stringify(wf).includes(TEMPORAL)) p.push('La cadena "' + TEMPORAL + '" no debe aparecer en V1');
  if (porNombre.has('Errores')) p.push('`Errores` va en el flujo aparte, no en el principal');

  const espera = (de, salida, destino) => {
    const d = destinosDe(wf, de, salida);
    if (lista(d) !== lista(destino)) p.push(de + ' main[' + salida + ']: va a ' + lista(d) + ', esperado ' + lista(destino));
  };
  if (porNombre.size) {
    espera('Entrada (Chat)', 0, ['Normalizar']);
    espera('Completitud', 0, ['¿Completo?']);
    espera('¿Completo?', 0, ['Leer matriz']);
    espera('¿Completo?', 1, ['Resultado']);
    espera('Prioridad y SLA', 0, ['Regla de modo']);
    espera('Regla de modo', 0, ['¿Aprobar?']);
    espera('¿Aprobar?', 0, ['Armar entrada Redactor']);
    espera('¿Aprobar?', 1, ['Resultado']);
    espera('Armar entrada Redactor', 0, ['Redactor']);
    espera('Redactor', 0, ['Verificar formato']);
    espera('Redactor', 1, ['Falla de modelo']);
    espera('Verificar formato', 0, ['¿Reintentar?']);
    espera('¿Reintentar?', 0, ['Armar entrada Redactor']);
    espera('¿Reintentar?', 1, ['Borrador']);
    espera('Borrador', 0, ['Leer mesa de aprobación']);
    espera('Leer mesa de aprobación', 0, ['Armar correo de aprobación']);
    espera('Armar correo de aprobación', 0, ['Aprobación']);
    espera('Aprobación', 0, ['Decisión']);
    espera('Decisión', 0, ['¿Decisión?']);
    espera('¿Decisión?', 0, ['Leer folio']);
    espera('¿Decisión?', 1, ['Mensaje de decisión']);
    espera('¿Decisión?', 2, ['Mensaje de decisión']);
    espera('Leer folio', 0, ['Calcular folio']);
    espera('Calcular folio', 0, ['¿Folio existe?']);
    espera('¿Folio existe?', 0, ['Actualizar folio']);
    espera('¿Folio existe?', 1, ['Crear folio']);
    espera('Actualizar folio', 0, ['Registrar']);
    espera('Crear folio', 0, ['Registrar']);
    espera('Registrar', 0, ['Mensaje de decisión']);
    espera('Mensaje de decisión', 0, ['Resultado']);
    espera('Falla de modelo', 0, ['Resultado']);
    espera('Resultado', 0, ['Actualizar medición']);
    espera('Enrutador', 0, ['Interpretar ruta']);
    espera('Validador', 0, ['Clasificador']);
    espera('Clasificador', 0, ['Completitud']);
  }

  for (const a of [...AGENTES_C1, 'Redactor']) {
    const x = porNombre.get(a);
    if (!x) { p.push('Falta el agente ' + a); continue; }
    if (x.onError !== 'continueErrorOutput') p.push(a + ': onError debe ser continueErrorOutput');
    if (lista(destinosDe(wf, a, 1)) !== lista(['Falla de modelo'])) p.push(a + ': la salida de error (main[1]) debe ir a Falla de modelo');
  }
  const r = porNombre.get('Redactor');
  if (r) {
    if (!(r.retryOnFail === true && r.maxTries === 3 && r.waitBetweenTries === 5000)) p.push('Redactor: Retry On Fail debe ser 3 intentos de 5 s (D-04)');
    if (!(r.parameters && r.parameters.needsFallback === true && r.parameters.hasOutputParser === true)) p.push('Redactor: necesita modelo de respaldo y parser de salida');
    if (r.parameters && r.parameters.text !== '={{ $json.entrada }}') p.push('Redactor: el texto debe ser {{ $json.entrada }}');
    if (promptRedactor !== undefined && (!r.parameters || !r.parameters.options || r.parameters.options.systemMessage !== '=' + promptRedactor)) p.push('Redactor: el prompt de sistema no es el de codigo/prompt_redactor.txt');
  }
  const tiene = (de, tipo, destino, index) => (((wf.connections || {})[de] || {})[tipo] || [[]])[0].some((e) => e.node === destino && e.index === index);
  if (!tiene('Gemini principal', 'ai_languageModel', 'Redactor', 0)) p.push('Redactor: debe usar Gemini principal (índice 0)');
  if (!tiene('Gemini respaldo', 'ai_languageModel', 'Redactor', 1)) p.push('Redactor: debe usar Gemini respaldo (índice 1)');
  if (!tiene('Parser Redactor', 'ai_outputParser', 'Redactor', 0)) p.push('Redactor: debe usar Parser Redactor');
  for (const g of GEMINIS) {
    const x = porNombre.get(g);
    if (!x) continue;
    if (!x.parameters.options || x.parameters.options.temperature !== 0) p.push(g + ': la temperatura debe ser 0');
    if (!x.credentials || !x.credentials.googlePalmApi) p.push(g + ': sin credencial googlePalmApi');
  }

  const ap = porNombre.get('Aprobación');
  if (ap) {
    const q = ap.parameters || {};
    const o = q.options || {};
    const w = (o.limitWaitTime && o.limitWaitTime.values) || {};
    if (!(q.operation === 'sendAndWait' && q.responseType === 'approval')) p.push('Aprobación: debe ser Gmail send-and-wait con respuesta tipo aprobación');
    if (!(q.approvalOptions && q.approvalOptions.values && q.approvalOptions.values.approvalType === 'double')) p.push('Aprobación: debe tener los botones Aprobar y Rechazar (approvalType double)');
    if (!(w.limitType === 'afterTimeInterval' && w.resumeAmount === 24 && w.resumeUnit === 'hours')) p.push('Aprobación: el límite de espera debe ser 24 horas (FR-25)');
    if (o.appendAttribution !== false) p.push('Aprobación: appendAttribution debe ser false');
    if (!(ap.credentials && ap.credentials.gmailOAuth2)) p.push('Aprobación: sin credencial gmailOAuth2');
  }
  const rg = porNombre.get('Registrar');
  if (rg) {
    const v = ((rg.parameters || {}).columns || {}).value || {};
    if (lista(Object.keys(v)) !== lista(COLUMNAS_TICKET)) p.push('Registrar: las columnas no son las 26 de tickets_remedy');
    for (const col of COLUMNAS_TICKET) if (v[col] !== "={{ $('Calcular folio').first().json.ticket." + col + ' }}') p.push('Registrar: la columna ' + col + ' no sale de Calcular folio');
  }
  const am = porNombre.get('Actualizar medición');
  if (am) {
    const v = am.parameters.columns.value;
    if (v.estado !== "={{ $json.estado_solicitud || '' }}") p.push('Actualizar medición: estado debe salir de estado_solicitud');
    if (!v.decision_aprobacion || !v.registrado_en) p.push('Actualizar medición: faltan decision_aprobacion o registrado_en');
  }
  const h = porNombre.get('Festivos Nager.Date');
  if (h && h.parameters.url !== '=https://date.nager.at/api/v3/PublicHolidays/{{ $json.anio }}/MX') p.push('Festivos Nager.Date: URL distinta de la esperada (¿quedó la de prueba .invalid?)');
  if (codigoSla !== undefined) for (const nombre of CODE_SLA) { const x = porNombre.get(nombre); if (x && x.parameters.jsCode !== codigoSla) p.push(nombre + ': el código no es byte a byte el de nodo_prioridad_sla.js'); }
  if (codigoAprobacion !== undefined) for (const nombre of CODE_APROBACION) { const x = porNombre.get(nombre); if (x && x.parameters.jsCode !== codigoAprobacion) p.push(nombre + ': el código no es byte a byte el de nodo_aprobacion_registro.js'); }
  return p;
}

// ---------------------------------------------------------------- flujo aparte `Ariadna · Errores` (FR-29)
function flujoErrores({ codigoErrores }) {
  if (typeof codigoErrores !== 'string' || codigoErrores.length === 0) throw new Error('Falta el código de nodo_errores.js');
  const valores = {};
  for (const col of COLUMNAS_ERRORES) valores[col] = '={{ $json.' + col + ' }}';
  const n = (name, type, typeVersion, position, parameters) => ({ id: idNodo('errores:' + name), name, type, typeVersion, position, parameters });
  return {
    name: 'Ariadna · Errores',
    active: false,
    nodes: [
      n('Errores', 'n8n-nodes-base.errorTrigger', 1, [0, 0], {}),
      n('Preparar error', 'n8n-nodes-base.code', 2, [280, 0], code(codigoErrores)),
      n('Guardar error', 'n8n-nodes-base.dataTable', 1.1, [560, 0], insertar(T_ERRORES, valores)),
    ],
    connections: {
      Errores: { main: [[enlace('Preparar error')]] },
      'Preparar error': { main: [[enlace('Guardar error')]] },
    },
    settings: { executionOrder: 'v1' },
  };
}
function validarFlujoErrores(wf, { codigoErrores } = {}) {
  const p = [];
  const nodos = wf.nodes || [];
  if (nodos.length !== 3) p.push('El flujo de errores debe tener 3 nodos (tiene ' + nodos.length + ')');
  const por = (nombre) => nodos.find((x) => x.name === nombre);
  for (const nombre of ['Errores', 'Preparar error', 'Guardar error']) if (!por(nombre)) p.push('Falta el nodo ' + nombre);
  if (por('Errores') && por('Errores').type !== 'n8n-nodes-base.errorTrigger') p.push('`Errores` debe ser un Error Trigger');
  if (codigoErrores !== undefined && por('Preparar error') && por('Preparar error').parameters.jsCode !== codigoErrores) p.push('Preparar error: el código no es byte a byte el de nodo_errores.js');
  const g = por('Guardar error');
  if (g) {
    if (g.parameters.dataTableId.value !== T_ERRORES[0]) p.push('Guardar error: no apunta a la tabla errores');
    if (lista(Object.keys(g.parameters.columns.value)) !== lista(COLUMNAS_ERRORES)) p.push('Guardar error: columnas distintas de errores.csv');
  }
  if (lista(destinosDe(wf, 'Errores', 0)) !== lista(['Preparar error'])) p.push('Errores debe ir a Preparar error');
  if (lista(destinosDe(wf, 'Preparar error', 0)) !== lista(['Guardar error'])) p.push('Preparar error debe ir a Guardar error');
  if (nodos.some((x) => x.credentials)) p.push('El flujo de errores no lleva credenciales');
  if (wf.settings && wf.settings.errorWorkflow) p.push('El flujo de errores no puede tener errorWorkflow propio');
  return p;
}

// ---------------------------------------------------------------- escaneo de secretos y export saneado (D-19)
// Revisa: `shared`, credenciales con id, correos que no sean `*.example`, llaves con forma de token, las palabras key/token/secret/password/bearer
// FUERA del código de los nodos (el Guardian trae una regex con "password" y es código), y la cadena "Fecha de prueba".
function escanear(wf) {
  const p = [];
  if (wf.shared !== undefined) p.push('El export trae el bloque `shared` (lleva el correo del dueño): hay que quitarlo (D-19)');
  for (const x of wf.nodes || []) {
    for (const [tipo, c] of Object.entries(x.credentials || {})) if (c && c.id !== undefined) p.push('Credencial con id en el nodo ' + x.name + ' (' + tipo + ')');
  }
  const completo = JSON.stringify(wf);
  const correos = (completo.match(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g) || []).filter((m) => !/\.example$/i.test(m));
  if (correos.length) p.push('Correo no sintético (' + correos.length + '): ' + correos.map((m) => m.replace(/^[^@]{1,3}[^@]*/, '***')).join(', '));
  if (/(AIza[\w-]{20,}|sk-[\w-]{20,}|ya29\.[\w-]+|gh[po]_[\w]{20,})/.test(completo)) p.push('Hay una llave con forma de token (AIza…, sk-…, ya29…, ghp_…)');
  const sinCodigo = JSON.stringify(wf, (k, v) => (k === 'jsCode' ? undefined : v)).replace(/keyName|keyValue/g, '');
  for (const palabra of ['bearer', 'password', 'secret', 'token', 'api[_-]?key']) {
    if (new RegExp('(?<![A-Za-z])' + palabra + '(?![A-Za-z])', 'i').test(sinCodigo)) p.push('La palabra "' + palabra.replace('[_-]?', '_') + '" aparece fuera del código de los nodos');
  }
  if (/(?<![A-Za-z])key(?![A-Za-z])/i.test(sinCodigo)) p.push('La palabra "key" aparece fuera del código de los nodos');
  if (completo.includes(TEMPORAL)) p.push('Aparece la cadena "' + TEMPORAL + '"');
  return p;
}

// Forma del export del repo (como `flujos/ariadna-capa1-wip-*.json`): un arreglo con un flujo, credenciales solo con nombre, sin ids de versión.
function sanearParaRepo(wf, { nombre, descripcion }) {
  const nodes = clon(wf.nodes).map((x) => {
    if (x.credentials) for (const k of Object.keys(x.credentials)) x.credentials[k] = { name: x.credentials[k].name };
    return x;
  });
  return [{
    id: wf.id, name: wf.name, description: wf.description === undefined ? null : wf.description, active: false, nodes,
    connections: clon(wf.connections), settings: clon(wf.settings), nodeGroups: wf.nodeGroups || [], sourceWorkflowId: null,
    versionMetadata: { name: nombre, description: descripcion },
  }];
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
const fuentes = () => ({
  codigoSla: fs.readFileSync(path.join(__dirname, 'nodo_prioridad_sla.js'), 'utf8'),
  codigoAprobacion: fs.readFileSync(path.join(__dirname, 'nodo_aprobacion_registro.js'), 'utf8'),
  codigoErrores: fs.readFileSync(path.join(__dirname, 'nodo_errores.js'), 'utf8'),
  promptRedactor: fs.readFileSync(path.join(__dirname, 'prompt_redactor.txt'), 'utf8'),
});
const marca = () => new Date().toISOString().replace(/[-:]/g, '').replace(/\..*/, '').replace('T', '-');
function salidaSegura(salidaArg, crudo, prefijo) {
  const salida = path.resolve(salidaArg || path.join(os.homedir(), 'ariadna-respaldos', prefijo + marca() + '.json'));
  if (rutaDentroDelRepo(salida)) throw new Error('La salida no puede estar dentro del repo (lleva ids de credencial): ' + salida);
  if (crudo && norm(salida) === norm(crudo)) throw new Error('La salida no puede ser el export crudo (es la copia de reversión)');
  if (fs.existsSync(salida)) throw new Error('La salida ya existe; no se sobrescribe: ' + salida);
  return salida;
}
function escribir(salida, contenido) {
  fs.mkdirSync(path.dirname(salida), { recursive: true });
  fs.writeFileSync(salida, JSON.stringify(contenido, null, 2) + '\n', 'utf8');
  console.log('Escrito: ' + salida);
}
function informe(titulo, problemas) {
  console.log(titulo + ': ' + (problemas.length ? 'PROBLEMAS (' + problemas.length + '):\n- ' + problemas.join('\n- ') : 'sin problemas'));
  return problemas.length === 0 ? 0 : 1;
}
const quitarOpcion = (argv, nombre) => { const i = argv.indexOf(nombre); return i >= 0 ? argv.splice(i, 2)[1] : undefined; };

function main(argv) {
  const f = fuentes();
  if (argv[0] === '--errores') {
    const salida = salidaSegura(quitarOpcion(argv, '--salida'), null, 'ariadna-capa1-v1-errores-gen-');
    const fe = flujoErrores({ codigoErrores: f.codigoErrores });
    const problemas = validarFlujoErrores(fe, { codigoErrores: f.codigoErrores });
    if (informe('flujo de errores (' + fe.nodes.length + ' nodos)', problemas)) return 1;
    escribir(salida, [fe]);
    return 0;
  }
  if (argv[0] === '--verificar') {
    const [, archivo, idErr] = argv;
    if (!archivo || !idErr) throw new Error('Uso: --verificar <export.json> <id-flujo-errores>');
    const { wf } = leerFlujo(archivo);
    console.log('nodos: ' + wf.nodes.length + ' | id coincide: ' + (wf.id === ID_FLUJO));
    return informe('validación', validarFlujo(wf, { ...f, idFlujoErrores: idErr }));
  }
  if (argv[0] === '--verificar-errores') {
    const { wf } = leerFlujo(argv[1]);
    return informe('validación del flujo de errores', validarFlujoErrores(wf, { codigoErrores: f.codigoErrores }));
  }
  if (argv[0] === '--sanear') {
    const { wf } = leerFlujo(argv[1]);
    return informe('escaneo de secretos (' + wf.nodes.length + ' nodos)', escanear(wf));
  }
  if (argv[0] === '--exportar') {
    const [, crudo, destino, nombre, descripcion] = argv;
    if (!crudo || !destino || !nombre || !descripcion) throw new Error('Uso: --exportar <export-crudo.json> <destino.json> <nombre> <descripcion>');
    const dest = path.resolve(destino);
    if (fs.existsSync(dest)) throw new Error('El destino ya existe; los export versionados no se sobrescriben: ' + dest);
    const sano = sanearParaRepo(leerFlujo(crudo).wf, { nombre, descripcion });
    const problemas = escanear(sano[0]);
    console.log('nodos del export: ' + sano[0].nodes.length);
    if (informe('escaneo de secretos', problemas)) { console.log('NO se guardó el archivo.'); return 1; }
    escribir(dest, sano);
    return 0;
  }
  const salidaArg = quitarOpcion(argv, '--salida');
  const [crudo, idErr] = argv;
  if (!crudo || !idErr) throw new Error('Uso: node codigo/generar_flujo_c2.js <export-crudo.json> <id-flujo-errores> [--salida <ruta>]');
  const salida = salidaSegura(salidaArg, crudo, 'ariadna-capa1-c2-');
  const { arreglo, wf } = leerFlujo(crudo);
  const parchado = parchar(wf, { ...f, idFlujoErrores: idErr });
  console.log('nodos: ' + parchado.nodes.length + ' | Redactor presente: ' + parchado.nodes.some((x) => x.name === 'Redactor'));
  if (informe('validación', validarFlujo(parchado, { ...f, idFlujoErrores: idErr }))) return 1;
  escribir(salida, arreglo ? [parchado] : parchado);
  return 0;
}

module.exports = {
  parchar, validarFlujo, flujoErrores, validarFlujoErrores, escanear, sanearParaRepo, rutaDentroDelRepo,
  NUEVOS, NODOS_ESPERADOS, CODE_SLA, CODE_APROBACION,
};

if (require.main === module) {
  try {
    process.exitCode = main(process.argv.slice(2));
  } catch (e) {
    console.error('Error: ' + e.message);
    process.exitCode = 1;
  }
}
