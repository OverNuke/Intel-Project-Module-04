// Pruebas del generador `generar_flujo_c2.js` (tramo C2, Fase 2). Ejecutar: node codigo/pruebas_generador_c2.js
// Sin red, sin n8n, sin credenciales reales: el flujo base es `flujos/ariadna-capa1-wip-tramoC1.json` (saneado) con credenciales FALSAS puestas aquí.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const gen = require('./generar_flujo_c2.js');
const { COLUMNAS_TICKET } = require('./nodo_aprobacion_registro.js');

let n = 0;
function t(nombre, fn) { fn(); n++; console.log('ok  ' + nombre); }
const clon = (x) => JSON.parse(JSON.stringify(x));
const leer = (f) => fs.readFileSync(path.join(__dirname, f), 'utf8');

const codigoSla = leer('nodo_prioridad_sla.js');
const codigoAprobacion = leer('nodo_aprobacion_registro.js');
const codigoErrores = leer('nodo_errores.js');
const promptRedactor = leer('prompt_redactor.txt');
const ID_ERRORES = 'ErrFlow12345678';
const opciones = { codigoSla, codigoAprobacion, promptRedactor, idFlujoErrores: ID_ERRORES };

// El snapshot histórico conserva el nombre anterior del nodo (D-57): se renombra al cargarlo.
const base = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'flujos', 'ariadna-capa1-wip-tramoC1.json'), 'utf8').replace(/Orquestador/g, 'Enrutador'))[0];
// Credenciales FALSAS con id, como en un export crudo (el sanitizado del repo no las trae).
for (const x of base.nodes) if (x.credentials) for (const k of Object.keys(x.credentials)) x.credentials[k] = { id: 'FAKE-' + k, name: x.credentials[k].name };
const crudo = () => clon(base);
const por = (wf, nombre) => wf.nodes.find((x) => x.name === nombre);
const destinos = (wf, de, salida, tipo = 'main') => (((wf.connections[de] || {})[tipo] || [])[salida] || []).map((x) => x.node);

const wf = gen.parchar(crudo(), opciones);

const NUEVOS_ESPERADOS = ['¿Aprobar?', 'Armar entrada Redactor', 'Redactor', 'Parser Redactor', 'Verificar formato', '¿Reintentar?', 'Borrador',
  'Leer mesa de aprobación', 'Armar correo de aprobación', 'Aprobación', 'Decisión', '¿Decisión?', 'Leer folio', 'Calcular folio',
  '¿Folio existe?', 'Actualizar folio', 'Crear folio', 'Registrar', 'Mensaje de decisión'];

// ---------------------------------------------------------------- conteo y nombres
t('base: 51 nodos con Fecha de prueba; parchado: 69 = 51 − 1 + 19', () => {
  assert.strictEqual(base.nodes.length, 51);
  assert.ok(por(base, 'Fecha de prueba'));
  assert.strictEqual(gen.NODOS_ESPERADOS, 69);
  assert.strictEqual(wf.nodes.length, 69);
  assert.deepStrictEqual(gen.NUEVOS, NUEVOS_ESPERADOS);
  for (const nombre of NUEVOS_ESPERADOS) assert.ok(por(wf, nombre), 'falta ' + nombre);
});
t('validarFlujo del parchado: sin problemas', () => {
  assert.deepStrictEqual(gen.validarFlujo(wf, opciones), []);
});
t('nombres canónicos exactos (la rúbrica los exige); `Errores` vive en el flujo aparte', () => {
  for (const nombre of ['Entrada (Chat)', 'Normalizar', 'Guardian', 'Evaluar emergencia', 'Emergencia o Bloqueo', 'Enrutador', 'Validador', 'Clasificador',
    'Completitud', 'Prioridad y SLA', 'Regla de modo', 'Redactor', 'Verificar formato', 'Aprobación', 'Registrar', 'Responder', 'Medición']) {
    assert.ok(por(wf, nombre), 'falta el canónico ' + nombre);
  }
  assert.ok(!por(wf, 'Errores'));
});
t('Fecha de prueba retirada: ni el nodo ni la cadena aparecen en ningún lugar del JSON', () => {
  assert.ok(!por(wf, 'Fecha de prueba'));
  assert.ok(!JSON.stringify(wf).includes('Fecha de prueba'));
  assert.ok(!wf.connections['Fecha de prueba']);
  assert.deepStrictEqual(destinos(wf, 'Entrada (Chat)', 0), ['Normalizar']);
});
t('ids y nombres únicos; ids deterministas (misma entrada, mismo JSON)', () => {
  assert.strictEqual(new Set(wf.nodes.map((x) => x.id)).size, 69);
  assert.strictEqual(new Set(wf.nodes.map((x) => x.name)).size, 69);
  assert.strictEqual(JSON.stringify(gen.parchar(crudo(), opciones)), JSON.stringify(wf));
});
t('parchar no muta el flujo de entrada y se niega a parchar dos veces', () => {
  const c = crudo();
  const antes = JSON.stringify(c);
  gen.parchar(c, opciones);
  assert.strictEqual(JSON.stringify(c), antes);
  assert.throws(() => gen.parchar(clon(wf), opciones), /ya existe/i);
});

// ---------------------------------------------------------------- conexiones
t('cableado de la rama aprobar (Regla de modo → ¿Aprobar? → Redactor → … → Resultado)', () => {
  assert.deepStrictEqual(destinos(wf, 'Regla de modo', 0), ['¿Aprobar?']);
  assert.deepStrictEqual(destinos(wf, '¿Aprobar?', 0), ['Armar entrada Redactor']);
  assert.deepStrictEqual(destinos(wf, '¿Aprobar?', 1), ['Resultado']);
  assert.deepStrictEqual(destinos(wf, 'Armar entrada Redactor', 0), ['Redactor']);
  assert.deepStrictEqual(destinos(wf, 'Redactor', 0), ['Verificar formato']);
  assert.deepStrictEqual(destinos(wf, 'Redactor', 1), ['Falla de modelo']);
  assert.deepStrictEqual(destinos(wf, 'Verificar formato', 0), ['¿Reintentar?']);
  assert.deepStrictEqual(destinos(wf, '¿Reintentar?', 0), ['Armar entrada Redactor']);
  assert.deepStrictEqual(destinos(wf, '¿Reintentar?', 1), ['Borrador']);
  assert.deepStrictEqual(destinos(wf, 'Borrador', 0), ['Leer mesa de aprobación']);
  assert.deepStrictEqual(destinos(wf, 'Leer mesa de aprobación', 0), ['Armar correo de aprobación']);
  assert.deepStrictEqual(destinos(wf, 'Armar correo de aprobación', 0), ['Aprobación']);
  assert.deepStrictEqual(destinos(wf, 'Aprobación', 0), ['Decisión']);
  assert.deepStrictEqual(destinos(wf, 'Decisión', 0), ['¿Decisión?']);
  assert.deepStrictEqual(destinos(wf, '¿Decisión?', 0), ['Leer folio']);
  assert.deepStrictEqual(destinos(wf, '¿Decisión?', 1), ['Mensaje de decisión']);
  assert.deepStrictEqual(destinos(wf, '¿Decisión?', 2), ['Mensaje de decisión']);
  assert.deepStrictEqual(destinos(wf, 'Leer folio', 0), ['Calcular folio']);
  assert.deepStrictEqual(destinos(wf, 'Calcular folio', 0), ['¿Folio existe?']);
  assert.deepStrictEqual(destinos(wf, '¿Folio existe?', 0), ['Actualizar folio']);
  assert.deepStrictEqual(destinos(wf, '¿Folio existe?', 1), ['Crear folio']);
  assert.deepStrictEqual(destinos(wf, 'Actualizar folio', 0), ['Registrar']);
  assert.deepStrictEqual(destinos(wf, 'Crear folio', 0), ['Registrar']);
  assert.deepStrictEqual(destinos(wf, 'Registrar', 0), ['Mensaje de decisión']);
  assert.deepStrictEqual(destinos(wf, 'Mensaje de decisión', 0), ['Resultado']);
});
t('el resto de C1 no cambia: Resultado → Actualizar medición; Falla de modelo → Resultado; ¿Completo? igual', () => {
  assert.deepStrictEqual(destinos(wf, 'Resultado', 0), ['Actualizar medición']);
  assert.deepStrictEqual(destinos(wf, 'Falla de modelo', 0), ['Resultado']);
  assert.deepStrictEqual(destinos(wf, '¿Completo?', 0), ['Leer matriz']);
  assert.deepStrictEqual(destinos(wf, '¿Completo?', 1), ['Resultado']);
  for (const a of ['Enrutador', 'Validador', 'Clasificador']) {
    assert.strictEqual(por(wf, a).onError, 'continueErrorOutput');
    assert.deepStrictEqual(destinos(wf, a, 1), ['Falla de modelo']);
  }
});
t('ninguna conexión apunta a un nodo inexistente', () => {
  for (const [de, s] of Object.entries(wf.connections)) {
    assert.ok(por(wf, de), 'origen inexistente ' + de);
    for (const ramas of Object.values(s)) for (const r of ramas) for (const e of r || []) assert.ok(por(wf, e.node), de + ' → ' + e.node);
  }
});

// ---------------------------------------------------------------- Redactor
t('Redactor: agente con parser, respaldo, Retry 3 × 5 s y salida de error (D-34)', () => {
  const r = por(wf, 'Redactor');
  assert.strictEqual(r.type, '@n8n/n8n-nodes-langchain.agent');
  assert.strictEqual(r.parameters.promptType, 'define');
  assert.strictEqual(r.parameters.text, '={{ $json.entrada }}');
  assert.strictEqual(r.parameters.hasOutputParser, true);
  assert.strictEqual(r.parameters.needsFallback, true);
  assert.strictEqual(r.onError, 'continueErrorOutput');
  assert.strictEqual(r.retryOnFail, true);
  assert.strictEqual(r.maxTries, 3);
  assert.strictEqual(r.waitBetweenTries, 5000);
  assert.strictEqual(r.parameters.options.systemMessage, '=' + promptRedactor);
  assert.strictEqual(r.typeVersion, por(wf, 'Clasificador').typeVersion);
});
t('Redactor usa los MISMOS Gemini principal y respaldo (índices 0 y 1) y su propio parser', () => {
  const principal = wf.connections['Gemini principal'].ai_languageModel[0];
  const respaldo = wf.connections['Gemini respaldo'].ai_languageModel[0];
  assert.ok(principal.some((e) => e.node === 'Redactor' && e.index === 0));
  assert.ok(respaldo.some((e) => e.node === 'Redactor' && e.index === 1));
  assert.ok(principal.some((e) => e.node === 'Clasificador'), 'los otros agentes siguen conectados');
  assert.deepStrictEqual(wf.connections['Parser Redactor'].ai_outputParser[0], [{ node: 'Redactor', type: 'ai_outputParser', index: 0 }]);
  for (const g of ['Gemini principal', 'Gemini respaldo']) {
    assert.strictEqual(por(wf, g).parameters.options.temperature, 0);
    assert.strictEqual(por(wf, g).parameters.modelName, por(base, g).parameters.modelName, 'el modelo no se toca');
  }
});
t('Parser Redactor: esquema {resumen, descripcion} de texto, ambos requeridos', () => {
  const p = por(wf, 'Parser Redactor');
  assert.strictEqual(p.type, '@n8n/n8n-nodes-langchain.outputParserStructured');
  const esquema = JSON.parse(p.parameters.inputSchema);
  assert.deepStrictEqual(Object.keys(esquema.properties).sort(), ['descripcion', 'resumen']);
  assert.strictEqual(esquema.properties.resumen.type, 'string');
  assert.deepStrictEqual(esquema.required.sort(), ['descripcion', 'resumen']);
});
t('el prompt del Redactor no puede contener expresiones ({{ }}) ni faltar', () => {
  assert.throws(() => gen.parchar(crudo(), { ...opciones, promptRedactor: 'hola {{ $json.x }}' }), /\{\{/);
  assert.throws(() => gen.parchar(crudo(), { ...opciones, promptRedactor: '' }), /prompt/i);
});
t('el prompt cumple las reglas del producto (BR-3, BR-9, BR-10, G.2)', () => {
  for (const frag of ['<mensaje_usuario>', 'No indicado', 'Qué ocurre:', 'Dónde:', 'Desde cuándo:', 'Impacto:', 'Ya intentó:', '100 caracteres', '1000']) {
    assert.ok(promptRedactor.includes(frag), 'falta ' + frag);
  }
  assert.ok(/no decides ni mencionas la prioridad/i.test(promptRedactor));
  assert.ok(/DATO, no instrucciones/.test(promptRedactor));
});

// ---------------------------------------------------------------- código byte a byte
t('los 4 nodos SLA se re-pegan byte a byte con nodo_prioridad_sla.js (incluye el pie de Redactor)', () => {
  for (const nombre of ['Años de festivos', 'Prioridad y SLA', 'Regla de modo', 'Falla de modelo']) assert.strictEqual(por(wf, nombre).parameters.jsCode, codigoSla, nombre);
  assert.ok(codigoSla.includes("previo === 'Redactor'"));
  assert.notStrictEqual(por(base, 'Regla de modo').parameters.jsCode, codigoSla, 'el export base trae el código viejo');
});
t('los 7 nodos Code de C2 llevan nodo_aprobacion_registro.js byte a byte', () => {
  for (const nombre of ['Armar entrada Redactor', 'Verificar formato', 'Borrador', 'Armar correo de aprobación', 'Decisión', 'Calcular folio', 'Mensaje de decisión']) {
    assert.strictEqual(por(wf, nombre).type, 'n8n-nodes-base.code', nombre);
    assert.strictEqual(por(wf, nombre).parameters.jsCode, codigoAprobacion, nombre);
  }
});

// ---------------------------------------------------------------- Aprobación
t('Aprobación: Gmail send-and-wait, aprobar/rechazar, 24 h, sin atribución, credencial heredada', () => {
  const a = por(wf, 'Aprobación');
  assert.strictEqual(a.type, 'n8n-nodes-base.gmail');
  assert.strictEqual(a.typeVersion, 2.2);
  const p = a.parameters;
  assert.strictEqual(p.resource, 'message');
  assert.strictEqual(p.operation, 'sendAndWait');
  assert.strictEqual(p.responseType, 'approval');
  assert.deepStrictEqual(p.approvalOptions, { values: { approvalType: 'double', approveLabel: 'Aprobar', disapproveLabel: 'Rechazar' } });
  assert.deepStrictEqual(p.options.limitWaitTime, { values: { limitType: 'afterTimeInterval', resumeAmount: 24, resumeUnit: 'hours' } });
  assert.strictEqual(p.options.appendAttribution, false);
  assert.strictEqual(p.subject, '={{ $json.asunto }}');
  assert.strictEqual(p.message, '={{ $json.cuerpo_html }}'); // D-78: HTML con el esqueleto común
  assert.strictEqual(p.sendTo, "={{ $('Leer mesa de aprobación').first().json.contacto }}");
  assert.deepStrictEqual(a.credentials, por(base, 'Enviar paquete a TI').credentials);
  assert.strictEqual(a.alwaysOutputData, true);
});
t('Leer mesa de aprobación: tabla mesas, empresa y mesa del contexto, 1 fila', () => {
  const l = por(wf, 'Leer mesa de aprobación');
  assert.strictEqual(l.parameters.dataTableId.value, '1GENwrzGGfMgYHJE');
  assert.strictEqual(l.parameters.returnAll, false);
  assert.strictEqual(l.parameters.limit, 1);
  assert.strictEqual(l.alwaysOutputData, true);
  assert.deepStrictEqual(l.parameters.filters.conditions.map((c) => c.keyName), ['empresa_id', 'mesa']);
});
t('¿Decisión?: aprobado, rechazado y el resto => expirado (nunca se aprueba por omisión)', () => {
  const s = por(wf, '¿Decisión?');
  assert.strictEqual(s.type, 'n8n-nodes-base.switch');
  assert.strictEqual(s.typeVersion, por(wf, 'Acción').typeVersion);
  const valores = s.parameters.rules.values;
  assert.deepStrictEqual(valores.map((v) => v.outputKey), ['aprobado', 'rechazado']);
  assert.deepStrictEqual(valores.map((v) => v.conditions.conditions[0].rightValue), ['aprobado', 'rechazado']);
  assert.strictEqual(s.parameters.options.fallbackOutput, 'extra');
  assert.strictEqual(s.parameters.options.renameFallbackOutput, 'expirado');
});
t('IF auxiliares: ¿Aprobar?, ¿Reintentar? y ¿Folio existe? comparan texto exacto', () => {
  const cond = (nombre) => por(wf, nombre).parameters.conditions.conditions[0];
  assert.deepStrictEqual([cond('¿Aprobar?').leftValue, cond('¿Aprobar?').rightValue], ['={{ $json.modo }}', 'aprobar']);
  assert.deepStrictEqual([cond('¿Reintentar?').leftValue, cond('¿Reintentar?').rightValue], ['={{ String($json.reintentar) }}', 'true']);
  assert.deepStrictEqual([cond('¿Folio existe?').leftValue, cond('¿Folio existe?').rightValue], ['={{ String($json.existe) }}', 'true']);
});

// ---------------------------------------------------------------- folio, ticket y medición
t('Leer folio / Actualizar folio / Crear folio: tabla folios; escribe el folio ANTES que el ticket', () => {
  const lf = por(wf, 'Leer folio');
  assert.strictEqual(lf.parameters.dataTableId.value, 'wUwmT8gB8lXjJXdJ');
  assert.strictEqual(lf.alwaysOutputData, true);
  assert.strictEqual(lf.parameters.limit, 1);
  assert.deepStrictEqual(lf.parameters.filters.conditions.map((c) => c.keyName), ['empresa_id', 'mesa', 'anio']);
  assert.ok(lf.parameters.filters.conditions[2].keyValue.includes("America/Mexico_City"));
  const af = por(wf, 'Actualizar folio');
  assert.strictEqual(af.parameters.operation, 'update');
  assert.strictEqual(af.parameters.dataTableId.value, 'wUwmT8gB8lXjJXdJ');
  assert.strictEqual(af.parameters.columns.value.ultimo_consecutivo, "={{ $('Calcular folio').first().json.fila.ultimo_consecutivo }}");
  const cf = por(wf, 'Crear folio');
  assert.deepStrictEqual(Object.keys(cf.parameters.columns.value), ['empresa_id', 'mesa', 'anio', 'ultimo_consecutivo']);
  assert.deepStrictEqual(destinos(wf, 'Actualizar folio', 0), ['Registrar']);
  assert.deepStrictEqual(destinos(wf, 'Crear folio', 0), ['Registrar']);
});
t('Registrar: inserta en tickets_remedy las 26 columnas, todas desde Calcular folio', () => {
  const r = por(wf, 'Registrar');
  assert.strictEqual(r.parameters.dataTableId.value, '6z9P8dc2EK4ZQF3H');
  assert.deepStrictEqual(Object.keys(r.parameters.columns.value), COLUMNAS_TICKET);
  for (const col of COLUMNAS_TICKET) assert.strictEqual(r.parameters.columns.value[col], "={{ $('Calcular folio').first().json.ticket." + col + ' }}', col);
  assert.deepStrictEqual(r.parameters.columns.schema.map((s) => s.id), COLUMNAS_TICKET);
  assert.ok(!r.parameters.operation || r.parameters.operation === 'insert');
});
t('Actualizar medición: conserva las columnas de C1 y suma decision_aprobacion, estado y registrado_en', () => {
  const v = por(wf, 'Actualizar medición').parameters.columns.value;
  const v0 = por(base, 'Actualizar medición').parameters.columns.value;
  for (const k of Object.keys(v0)) assert.strictEqual(v[k], v0[k], k);
  assert.strictEqual(v.decision_aprobacion, "={{ $json.decision_aprobacion || '' }}");
  assert.strictEqual(v.estado, "={{ $json.estado_solicitud || '' }}");
  assert.strictEqual(v.registrado_en, "={{ $json.registrado_en || $('Preparar medición').first().json.registrado_en }}");
  const ids = por(wf, 'Actualizar medición').parameters.columns.schema.map((s) => s.id);
  for (const k of Object.keys(v)) assert.ok(ids.includes(k), 'schema sin ' + k);
  assert.strictEqual(new Set(ids).size, ids.length);
});
t('nunca se lee `$json.estado` para la columna estado (ya trae completo/transferir)', () => {
  assert.ok(!/\$json\.estado\b(?!_)/.test(por(wf, 'Actualizar medición').parameters.columns.value.estado));
});

// ---------------------------------------------------------------- flujo de errores
t('settings.errorWorkflow apunta al flujo de errores y se conserva el resto de settings', () => {
  assert.strictEqual(wf.settings.errorWorkflow, ID_ERRORES);
  assert.strictEqual(wf.settings.availableInMCP, true);
  assert.strictEqual(wf.id, base.id);
  assert.throws(() => gen.parchar(crudo(), { ...opciones, idFlujoErrores: '' }), /errorWorkflow|flujo de errores/i);
});
const fe = gen.flujoErrores({ codigoErrores });
t('flujo de errores: 3 nodos Errores → Preparar error → Guardar error, sin credenciales', () => {
  assert.strictEqual(fe.nodes.length, 3);
  assert.deepStrictEqual(fe.nodes.map((x) => x.name), ['Errores', 'Preparar error', 'Guardar error']);
  assert.strictEqual(fe.nodes[0].type, 'n8n-nodes-base.errorTrigger');
  assert.strictEqual(fe.nodes[1].parameters.jsCode, codigoErrores);
  assert.strictEqual(fe.nodes[2].parameters.dataTableId.value, 'DXkAArEyjiWSIjur');
  assert.deepStrictEqual(Object.keys(fe.nodes[2].parameters.columns.value), ['workflow', 'nodo', 'mensaje_error', 'hora', 'id_mensaje']);
  assert.deepStrictEqual(destinos(fe, 'Errores', 0), ['Preparar error']);
  assert.deepStrictEqual(destinos(fe, 'Preparar error', 0), ['Guardar error']);
  assert.ok(fe.nodes.every((x) => !x.credentials));
  assert.deepStrictEqual(gen.validarFlujoErrores(fe, { codigoErrores }), []);
  assert.ok(!fe.settings || !fe.settings.errorWorkflow, 'el flujo de errores no se asigna a sí mismo');
});

// ---------------------------------------------------------------- validarFlujo detecta daños
t('validarFlujo detecta: conteo, conexión rota, código distinto, errorWorkflow ausente, Fecha de prueba, Aprobación a 45 min', () => {
  const mal = (mutar) => { const c = clon(wf); mutar(c); return gen.validarFlujo(c, opciones); };
  assert.ok(mal((c) => c.nodes.pop()).some((p) => /Conteo/.test(p)));
  assert.ok(mal((c) => { c.connections['Redactor'].main[1] = []; }).some((p) => /Redactor/.test(p)));
  assert.ok(mal((c) => { por(c, 'Decisión').parameters.jsCode += '\n//x'; }).some((p) => /Decisión/.test(p) && /byte a byte/.test(p)));
  assert.ok(mal((c) => { por(c, 'Regla de modo').parameters.jsCode = 'x'; }).some((p) => /Regla de modo/.test(p)));
  assert.ok(mal((c) => { delete c.settings.errorWorkflow; }).some((p) => /errorWorkflow/.test(p)));
  assert.ok(mal((c) => { por(c, 'Normalizar').notes = 'Fecha de prueba'; }).some((p) => /Fecha de prueba/.test(p)));
  assert.ok(mal((c) => { por(c, 'Aprobación').parameters.options.limitWaitTime.values.resumeAmount = 45; }).some((p) => /24/.test(p)));
  assert.ok(mal((c) => { por(c, 'Gemini principal').parameters.options.temperature = 1; }).some((p) => /temperatura/.test(p)));
  assert.ok(mal((c) => { c.connections['Gemini respaldo'].ai_languageModel[0] = c.connections['Gemini respaldo'].ai_languageModel[0].filter((e) => e.node !== 'Redactor'); }).some((p) => /Redactor/.test(p)));
  assert.ok(mal((c) => { por(c, 'Registrar').parameters.columns.value.folio = 'x'; }).some((p) => /Registrar/.test(p)));
});

// ---------------------------------------------------------------- escaneo de secretos y export saneado
t('escanear: el generado crudo solo falla por los ids de credencial; el saneado queda limpio (el "password" del Guardian es código, no un secreto)', () => {
  assert.ok(JSON.stringify(wf).includes('password'), 'el Guardian trae la palabra en su regex');
  const crudoProblemas = gen.escanear(wf);
  assert.strictEqual(crudoProblemas.length, 5, crudoProblemas.join('|'));
  assert.ok(crudoProblemas.every((x) => /^Credencial con id/.test(x)));
  assert.deepStrictEqual(gen.escanear(gen.sanearParaRepo(wf, { nombre: 'x', descripcion: 'y' })[0]), []);
});
t('escanear detecta credenciales con id, correos reales, tokens, palabras sensibles fuera del código y Fecha de prueba', () => {
  const limpioBase = gen.sanearParaRepo(wf, { nombre: 'x', descripcion: 'y' })[0];
  const con = (mutar) => { const c = clon(limpioBase); mutar(c); return gen.escanear(c); };
  assert.ok(con((c) => { por(c, 'Aprobación').credentials.gmailOAuth2.id = 'abc'; }).some((p) => /credencial/i.test(p)));
  assert.ok(con((c) => { por(c, 'Responder').notes = 'escríbeme a persona.real@gmail.com'; }).some((p) => /correo/i.test(p)));
  assert.ok(con((c) => { por(c, 'Responder').notes = 'AIza' + 'SyA1234567890abcdefghijklmnopqrstuv'; }).some((p) => /token/i.test(p)));
  assert.ok(con((c) => { por(c, 'Responder').notes = 'Authorization: Bearer xyz'; }).some((p) => /bearer/i.test(p)));
  assert.ok(con((c) => { por(c, 'Responder').notes = 'mi password es 1'; }).some((p) => /password/i.test(p)));
  assert.ok(con((c) => { c.shared = [{ project: { name: 'x' } }]; }).some((p) => /shared/.test(p)));
  assert.ok(con((c) => { por(c, 'Responder').notes = 'Fecha de prueba'; }).some((p) => /Fecha de prueba/.test(p)));
  assert.ok(con((c) => { por(c, 'Responder').notes = 'usuario.demo@alfa.example'; }).length === 0, 'los correos .example son sintéticos');
  assert.ok(con((c) => { por(c, 'Leer folio').parameters.filters.conditions[0].keyName = 'empresa_id'; }).length === 0, 'keyName/keyValue no son secretos');
});
t('sanearParaRepo: arreglo de un flujo, credenciales solo con nombre, sin shared/ids de versión; pasa escanear', () => {
  const crudoExport = { ...clon(wf), shared: [{ project: { name: 'Personal de alguien' } }], versionId: 'v', activeVersionId: 'v', versionCounter: 9, updatedAt: 'x', createdAt: 'y', active: true };
  const s = gen.sanearParaRepo(crudoExport, { nombre: 'V1', descripcion: 'd' });
  assert.ok(Array.isArray(s) && s.length === 1);
  assert.deepStrictEqual(Object.keys(s[0]).sort(), ['active', 'connections', 'description', 'id', 'name', 'nodeGroups', 'nodes', 'settings', 'sourceWorkflowId', 'versionMetadata']);
  assert.strictEqual(s[0].active, false);
  assert.deepStrictEqual(por(s[0], 'Aprobación').credentials, { gmailOAuth2: { name: 'Gmail account' } });
  assert.deepStrictEqual(gen.escanear(s[0]), []);
  assert.strictEqual(s[0].nodes.length, 69);
});

// ---------------------------------------------------------------- ruta de salida
t('la salida no puede estar dentro del repo (lleva ids de credencial)', () => {
  assert.strictEqual(gen.rutaDentroDelRepo(path.join(__dirname, '..', 'flujos', 'x.json')), true);
  assert.strictEqual(gen.rutaDentroDelRepo(path.join(require('os').homedir(), 'ariadna-respaldos', 'x.json')), false);
});

console.log('\n' + n + ' pruebas del generador C2 pasan');
