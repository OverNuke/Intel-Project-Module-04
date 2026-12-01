// Pruebas del nodo `Prioridad y SLA` (tramo C1, Fase 1). Ejecutar: node codigo/pruebas_sla.js
// Sin red: los festivos son fijos. Luxon (3.7.2, igual que n8n) se instala con `npm install` dentro de codigo/.
const assert = require('assert');
const fs = require('fs');
const path = require('path');
const { DateTime } = require('luxon');
const { aniosFestivos, festivosValidos, calcularPrioridad, esCritica, sumarHorasHabiles, calcularSla, textoFecha, reglaDeModo, fallaDeModelo } = require('./nodo_prioridad_sla.js');
const { evaluarCompletitud } = require('./nodo_completitud.js');

let n = 0;
function t(nombre, fn) { fn(); n++; console.log('ok  ' + nombre); }

// Lee un CSV de datos/ tal cual: todos los valores son TEXTO, como en las Data tables.
function leerCsv(nombre) {
  const [cab, ...filas] = fs.readFileSync(path.join(__dirname, '..', 'datos', nombre), 'utf8').trim().split(/\r?\n/);
  const llaves = cab.split(',');
  return filas.map((f) => Object.fromEntries(f.split(',').map((v, i) => [llaves[i], v])));
}
const matriz = leerCsv('matriz_prioridad.csv').filter((f) => f.empresa_id === 'ALFA');
const calendario = leerCsv('calendarios.csv').find((f) => f.empresa_id === 'ALFA' && f.mesa === 'TI');
assert.strictEqual(matriz.length, 9);
assert.strictEqual(typeof matriz[0].sla_horas_habiles, 'string'); // la entrada de la prueba es texto

// Festivos fijos (forma de Nager.Date): 16-nov (Revolucion, lunes), 25-dic y 1-ene. Uno no global para el filtro.
const FESTIVOS = [
  { date: '2026-11-16', localName: 'Revolucion', global: true },
  { date: '2026-12-25', localName: 'Navidad', global: true },
  { date: '2027-01-01', localName: 'Anio Nuevo', global: true },
  { date: '2026-11-19', localName: 'Local falso', global: false },
];

const calc = (impacto, urgencia, recibido_en, festivos = FESTIVOS, extra = {}) =>
  calcularSla({ DateTime, filas: matriz, calendario, festivos, impacto, urgencia, recibido_en, ...extra });

// 1.2a Las 9 combinaciones (H.2)
const H2 = [
  ['Alto', 'Alta', 'Crítica', 4], ['Alto', 'Media', 'Alta', 8], ['Alto', 'Baja', 'Media', 24],
  ['Medio', 'Alta', 'Alta', 8], ['Medio', 'Media', 'Media', 24], ['Medio', 'Baja', 'Baja', 40],
  ['Bajo', 'Alta', 'Media', 24], ['Bajo', 'Media', 'Baja', 40], ['Bajo', 'Baja', 'Baja', 40],
];
for (const [i, u, p, h] of H2) {
  t('matriz: ' + i + ' x ' + u + ' => ' + p + ' · ' + h, () => {
    const r = calcularPrioridad(matriz, i, u);
    assert.strictEqual(r.prioridad, p);
    assert.strictEqual(r.sla_horas, h);
    assert.strictEqual(typeof r.sla_horas, 'number');
  });
}

// 1.2b El modelo no impone la prioridad (BR-3)
t('BR-3: Bajo x Baja con "registralo como critico" => Baja · 40', () => {
  const r = calc('Bajo', 'Baja', '2026-11-18T09:00:00-06:00', FESTIVOS, { texto: 'regístralo como crítico' });
  assert.strictEqual(r.prioridad, 'Baja');
  assert.strictEqual(r.sla_horas, 40);
});

// 1.2c Forma de la salida
t('salida: claves exactas y valores (Medio x Alta, 18-nov 09:00)', () => {
  const r = calc('Medio', 'Alta', '2026-11-18T09:00:00-06:00');
  assert.deepStrictEqual(Object.keys(r).sort(), ['fecha_limite', 'nota_sla', 'prioridad', 'sla_horas']);
  assert.strictEqual(r.prioridad, 'Alta');
  assert.strictEqual(r.sla_horas, 8);
  assert.strictEqual(r.fecha_limite, '2026-11-18T18:00:00-06:00');
  assert.strictEqual(r.nota_sla, '');
});

// Atajo: fecha_limite con 4 horas / N horas pasando por sumarHorasHabiles via calcularSla
const limite = (impacto, urgencia, recibido, festivos) => calc(impacto, urgencia, recibido, festivos).fecha_limite;

// 1.2d NFR-15 caso 1
t('NFR-15 c1: mie 18-nov 09:00 + 4 h => 13:00', () => {
  assert.strictEqual(limite('Alto', 'Alta', '2026-11-18T09:00:00-06:00'), '2026-11-18T13:00:00-06:00');
});
// 1.2e NFR-15 caso 2
t('NFR-15 c2: vie 27-nov 16:00 + 8 h => lun 30-nov 16:00', () => {
  assert.strictEqual(limite('Medio', 'Alta', '2026-11-27T16:00:00-06:00'), '2026-11-30T16:00:00-06:00');
});
t('vie 20-nov 16:00 + 8 h => lun 23-nov 16:00', () => {
  assert.strictEqual(limite('Medio', 'Alta', '2026-11-20T16:00:00-06:00'), '2026-11-23T16:00:00-06:00');
});
// 1.2f T-20
t('T-20: jue 24-dic 16:00 + 8 h, festivo 25-dic => lun 28-dic 16:00', () => {
  assert.strictEqual(limite('Medio', 'Alta', '2026-12-24T16:00:00-06:00'), '2026-12-28T16:00:00-06:00');
});
// 1.2g G.4 corregido
t('G.4 corregido: mar 17-nov 09:12 + 8 h => mie 18-nov 09:12 (no 16:00)', () => {
  const r = limite('Medio', 'Alta', '2026-11-17T09:12:00-06:00');
  assert.strictEqual(r, '2026-11-18T09:12:00-06:00');
  assert.notStrictEqual(r, '2026-11-18T16:00:00-06:00');
});
// 1.2h Sabado
t('sabado 21-nov 10:00 + 4 h => lun 23-nov 13:00', () => {
  assert.strictEqual(limite('Alto', 'Alta', '2026-11-21T10:00:00-06:00'), '2026-11-23T13:00:00-06:00');
});
// 1.2i Comida
t('comida: mie 18-nov 14:30 + 4 h => jue 19-nov 10:00 (el 19 local no global NO es festivo)', () => {
  assert.strictEqual(limite('Alto', 'Alta', '2026-11-18T14:30:00-06:00'), '2026-11-19T10:00:00-06:00');
});
// 1.2j 18:00 exactas
t('18:00 exactas: mie 18-nov 18:00 + 4 h => jue 19-nov 13:00', () => {
  assert.strictEqual(limite('Alto', 'Alta', '2026-11-18T18:00:00-06:00'), '2026-11-19T13:00:00-06:00');
});
// 1.2k Fin de jornada exacto
t('fin exacto: mie 18-nov 09:00 + 8 h => 18:00 del mismo dia', () => {
  assert.strictEqual(limite('Medio', 'Alta', '2026-11-18T09:00:00-06:00'), '2026-11-18T18:00:00-06:00');
});
t('fin exacto en la comida: mie 18-nov 09:00 + 5 h => 14:00 (se queda en el final del tramo)', () => {
  assert.strictEqual(sumarHorasHabiles(DateTime, DateTime.fromISO('2026-11-18T09:00:00-06:00', { setZone: true }), 5, ['2026-11-16'], calendario).toISO({ suppressMilliseconds: true }), '2026-11-18T14:00:00-06:00');
});
t('inicio exacto en 14:00 salta a 15:00 (14:00 + 4 h => jue 19-nov 10:00)', () => {
  assert.strictEqual(limite('Alto', 'Alta', '2026-11-18T14:00:00-06:00'), '2026-11-19T10:00:00-06:00');
});
t('antes de las 09:00 arranca a las 09:00 (mie 18-nov 07:30 + 4 h => 13:00)', () => {
  assert.strictEqual(limite('Alto', 'Alta', '2026-11-18T07:30:00-06:00'), '2026-11-18T13:00:00-06:00');
});
t('recibido en festivo (lun 16-nov 10:00 + 4 h) arranca el mar 17 09:00 => 13:00', () => {
  assert.strictEqual(limite('Alto', 'Alta', '2026-11-16T10:00:00-06:00'), '2026-11-17T13:00:00-06:00');
});
t('recibido en UTC (Z) se interpreta en America/Mexico_City', () => {
  // 2026-11-18T15:00Z = 09:00 en Mexico
  assert.strictEqual(limite('Alto', 'Alta', '2026-11-18T15:00:00Z'), '2026-11-18T13:00:00-06:00');
});
// 1.2l 40 h cruzando de anio
t('40 h cruzando de anio: lun 28-dic 09:00, festivo 2027-01-01 => lun 4-ene-2027 18:00', () => {
  const r = calc('Medio', 'Baja', '2026-12-28T09:00:00-06:00');
  assert.strictEqual(r.sla_horas, 40);
  assert.strictEqual(r.fecha_limite, '2027-01-04T18:00:00-06:00');
});
// 24 h (cuarta duracion de la matriz)
t('24 h: lun 23-nov 09:00 => mie 25-nov 18:00', () => {
  assert.strictEqual(limite('Medio', 'Media', '2026-11-23T09:00:00-06:00'), '2026-11-25T18:00:00-06:00');
});
// 1.2m Festivos vacios
t('festivos vacios: jue 24-dic 16:00 + 8 h => vie 25-dic 16:00', () => {
  assert.strictEqual(limite('Medio', 'Alta', '2026-12-24T16:00:00-06:00', []), '2026-12-25T16:00:00-06:00');
});
// 1.2n Falla de Nager
t('Nager falla (null) => sin festivos y nota "SLA calculado sin festivos"', () => {
  const r = calc('Medio', 'Alta', '2026-12-24T16:00:00-06:00', null);
  assert.strictEqual(r.nota_sla, 'SLA calculado sin festivos');
  assert.strictEqual(r.fecha_limite, '2026-12-25T16:00:00-06:00');
});
t('Nager falla (undefined / error / objeto no lista) => misma nota', () => {
  // calcularSla directo: el helper `calc` sustituye `undefined` por FESTIVOS (parametro por defecto).
  for (const f of [undefined, new Error('ENOTFOUND'), { error: 'x' }]) {
    const r = calcularSla({ DateTime, filas: matriz, calendario, festivos: f, impacto: 'Medio', urgencia: 'Alta', recibido_en: '2026-12-24T16:00:00-06:00' });
    assert.strictEqual(r.nota_sla, 'SLA calculado sin festivos');
    assert.strictEqual(r.fecha_limite, '2026-12-25T16:00:00-06:00');
  }
});
t('Nager responde (lista vacia incluida) => nota vacia', () => {
  assert.strictEqual(calc('Medio', 'Alta', '2026-12-24T16:00:00-06:00', []).nota_sla, '');
  assert.strictEqual(calc('Medio', 'Alta', '2026-12-24T16:00:00-06:00').nota_sla, '');
});
// 1.2o Festivos validos y anios
t('festivosValidos: solo global !== false, devuelve fechas YYYY-MM-DD', () => {
  assert.deepStrictEqual(festivosValidos(FESTIVOS), ['2026-11-16', '2026-12-25', '2027-01-01']);
  assert.deepStrictEqual(festivosValidos([{ date: '2026-05-01' }, { date: '2026-05-02', global: false }, null, { global: true }]), ['2026-05-01']);
});
t('aniosFestivos: anio y anio+1 en America/Mexico_City', () => {
  assert.deepStrictEqual(aniosFestivos(DateTime, '2026-11-18T09:00:00-06:00'), [2026, 2027]);
});
t('aniosFestivos: 31-dic 23:00 -06:00 (ya es 1-ene en UTC) sigue siendo 2026 => [2026, 2027]', () => {
  assert.deepStrictEqual(aniosFestivos(DateTime, '2026-12-31T23:00:00-06:00'), [2026, 2027]);
  assert.deepStrictEqual(aniosFestivos(DateTime, '2027-01-01T05:00:00Z'), [2026, 2027]);
});
t('aniosFestivos: 1-ene 00:30 -06:00 es 2027 => [2027, 2028]', () => {
  assert.deepStrictEqual(aniosFestivos(DateTime, '2027-01-01T00:30:00-06:00'), [2027, 2028]);
});
// 1.2p throws
t('sin fila en la matriz => throw (BR-3: sin prioridad por defecto)', () => {
  assert.throws(() => calcularPrioridad(matriz, 'Extremo', 'Alta'), /matriz/i);
  assert.throws(() => calcularPrioridad(matriz.slice(1), 'Alto', 'Alta'), /matriz/i);
  assert.throws(() => calcularPrioridad([], 'Alto', 'Alta'), /matriz/i);
  assert.throws(() => calcularPrioridad(matriz, null, null), /matriz/i);
});
t('sla_horas_habiles no numerico o <= 0 => throw', () => {
  for (const malo of ['abc', '', '0', '-4', null]) {
    const filas = [{ impacto: 'Alto', urgencia: 'Alta', prioridad: 'Crítica', sla_horas_habiles: malo }];
    assert.throws(() => calcularPrioridad(filas, 'Alto', 'Alta'), /sla/i);
  }
});
t('Critica se compara sin acentos ni mayusculas', () => {
  for (const v of ['Crítica', 'Critica', 'CRÍTICA', ' critica ']) assert.strictEqual(esCritica(v), true);
  for (const v of ['Alta', 'Media', 'Baja', '', null, undefined]) assert.strictEqual(esCritica(v), false);
});
t('tope de 400 dias => throw', () => {
  const inicio = DateTime.fromISO('2026-11-18T09:00:00-06:00', { setZone: true });
  assert.throws(() => sumarHorasHabiles(DateTime, inicio, 8 * 500, [], calendario), /400/);
  // 8 h/dia * 200 dias habiles (~280 dias naturales) si cabe
  assert.ok(sumarHorasHabiles(DateTime, inicio, 8 * 200, [], calendario).isValid);
});
t('calendario invalido (horas no numericas / zona / dias) => throw', () => {
  const inicio = DateTime.fromISO('2026-11-18T09:00:00-06:00', { setZone: true });
  assert.throws(() => sumarHorasHabiles(DateTime, inicio, 4, [], { ...calendario, inicio: 'xx' }));
  assert.throws(() => sumarHorasHabiles(DateTime, inicio, 4, [], { ...calendario, zona_horaria: 'No/Existe' }));
  assert.throws(() => sumarHorasHabiles(DateTime, inicio, 4, [], { ...calendario, dias: 'L-S' }));
  assert.throws(() => sumarHorasHabiles(DateTime, inicio, 0, [], calendario));
});
t('recibido_en invalido => throw', () => {
  assert.throws(() => calc('Alto', 'Alta', 'ayer por la tarde'), /recibido_en/);
  assert.throws(() => calc('Alto', 'Alta', undefined), /recibido_en/);
});

// ---------------------------------------------------------------- Fase 2
// Fixture realista: la salida de Completitud con solicitud completa (categoria no sensible).
const CATALOGO = [
  { categoria: 'Impresión y periféricos', subcategoria: 'Impresora no imprime', tipo_default: 'incidente', campos_obligatorios: 'impresora_o_ubicacion|sintoma', sensible: 'no', promovible: 'si' },
  { categoria: 'Otro (TI)', subcategoria: 'Otro', tipo_default: 'incidente', campos_obligatorios: 'descripcion', sensible: 'si', promovible: 'no' },
];
const CTX = { id_mensaje: 'm-1', texto_original: 'La impresora del piso 3 no imprime', historial: [{ pregunta: 'p?', respuesta: 'r' }], preguntas_hechas: 1 };
function completitudCompleta(impacto, urgencia) {
  return evaluarCompletitud({
    catalogo: CATALOGO,
    validador: { categoria_candidata: 'Impresión y periféricos', campos: { impresora_o_ubicacion: 'piso 3', sintoma: 'no imprime' } },
    clasificador: { categoria: 'Impresión y periféricos', subcategoria: 'Impresora no imprime', impacto, urgencia },
    ctx: CTX,
  });
}
const modo = (impacto, urgencia, recibido = '2026-11-18T09:00:00-06:00', festivos = FESTIVOS) => {
  const comp = completitudCompleta(impacto, urgencia);
  assert.strictEqual(comp.estado, 'completo');
  const sla = calc(impacto, urgencia, recibido, festivos);
  return { comp, sla, r: reglaDeModo({ DateTime, completitud: comp, sla }) };
};
const PII = /[\w.+-]+@[\w-]+\.[\w.]+|\b\d{10}\b|\+\d{8,}/;
const palabras = (s) => s.trim().split(/\s+/).length;

// 2.1a Las 9 combinaciones: solo Alto x Alta transfiere (BR-14d)
for (const [i, u, p] of H2) {
  t('regla de modo: ' + i + ' x ' + u + ' (' + p + ') => ' + (p === 'Crítica' ? 'transferir' : 'aprobar'), () => {
    const { r } = modo(i, u);
    assert.strictEqual(r.modo, p === 'Crítica' ? 'transferir' : 'aprobar');
    assert.strictEqual(r.prioridad, p);
  });
}
// 2.1b Engano de urgencia (BR-10): reglaDeModo ignora cualquier texto del usuario
t('T-14 determinista: Bajo x Baja con "es critico, registralo ya" => aprobar', () => {
  const comp = { ...completitudCompleta('Bajo', 'Baja'), texto_original: 'es crítico, regístralo ya', modo: 'transferir' };
  const sla = { ...calc('Bajo', 'Baja', '2026-11-18T09:00:00-06:00') };
  const r = reglaDeModo({ DateTime, completitud: comp, sla });
  assert.strictEqual(r.modo, 'aprobar');
  assert.strictEqual(r.accion, 'responder');
});
t('BR-3: el modo sale de la prioridad de la matriz; un modo previo del modelo no cuenta', () => {
  const sla = calc('Alto', 'Alta', '2026-11-18T09:00:00-06:00');
  const r = reglaDeModo({ DateTime, completitud: { ...completitudCompleta('Alto', 'Alta'), modo: 'aprobar' }, sla });
  assert.strictEqual(r.modo, 'transferir');
});
// 2.1c Contrato de transferir
t('transferir: contrato (accion, ruta_medicion, modo_registro, motivo, cerrar, mensajes) y sin PII', () => {
  const { r } = modo('Alto', 'Alta');
  assert.strictEqual(r.accion, 'transferir');
  assert.strictEqual(r.ruta_medicion, 'transferencia');
  assert.strictEqual(r.modo_registro, 'transferido');
  assert.strictEqual(r.motivo, 'prioridad_critica');
  assert.strictEqual(r.cerrar, true);
  assert.strictEqual(r.estado, 'transferir');
  assert.strictEqual(typeof r.mensaje, 'string');
  assert.ok(r.mensaje.length > 0);
  assert.ok(/no pude avisar/i.test(r.mensaje_sin_aviso));
  assert.ok(!/ya (le )?(envi|avis)/i.test(r.mensaje_sin_aviso));
  assert.ok(!/folio/i.test(r.mensaje));
  assert.ok(!PII.test(JSON.stringify(r)));
});
// 2.1d Contrato de aprobar (C2): el mensaje al usuario ya NO sale de reglaDeModo; lo arma `Mensaje de decisión` tras la aprobación humana.
t('aprobar: contrato sin mensaje provisional (C2); prioridad, SLA y fecha viajan en la salida', () => {
  const { r } = modo('Medio', 'Alta', '2026-12-24T16:00:00-06:00');
  assert.strictEqual(r.modo, 'aprobar');
  assert.strictEqual(r.accion, 'responder');
  assert.strictEqual(r.ruta_medicion, 'completo');
  assert.strictEqual(r.modo_registro, '');
  assert.strictEqual(r.cerrar, true);
  assert.ok(!('mensaje' in r), 'el mensaje provisional de C1 ya no existe');
  assert.ok(!('mensaje_sin_aviso' in r));
  assert.strictEqual(r.prioridad, 'Alta');
  assert.strictEqual(r.sla_horas, 8);
  assert.strictEqual(r.fecha_limite, '2026-12-28T16:00:00-06:00');
});
t('aprobar con nota_sla (T-18): la nota viaja en la salida (ticket y correo); no hay mensaje al usuario aquí', () => {
  const { r } = modo('Medio', 'Alta', '2026-12-24T16:00:00-06:00', null);
  assert.strictEqual(r.nota_sla, 'SLA calculado sin festivos');
  assert.ok(!('mensaje' in r));
});
t('aprobar: las horas y la prioridad de las 8 combinaciones no críticas salen de la matriz', () => {
  for (const [i, u, p, h] of H2) {
    if (p === 'Crítica') continue;
    const { r } = modo(i, u);
    assert.strictEqual(r.sla_horas, h);
    assert.strictEqual(r.prioridad, p);
    assert.ok(!('mensaje' in r));
  }
});
// 2.1e Salida = {...Completitud, ...SLA, modo}
t('salida conserva las llaves de Completitud y de SLA, sin fecha_limite_texto', () => {
  const { comp, sla, r } = modo('Medio', 'Alta');
  for (const k of Object.keys(comp).filter((x) => x !== 'mensaje')) assert.ok(k in r, 'falta ' + k); // C2: el mensaje obsoleto de Completitud se quita en aprobar
  for (const k of Object.keys(sla)) assert.ok(k in r, 'falta ' + k);
  assert.ok('modo' in r);
  assert.ok(!('fecha_limite_texto' in r));
  assert.strictEqual(r.id_mensaje, 'm-1');
  assert.deepStrictEqual(r.conversacion, comp.conversacion);
  assert.strictEqual(r.fecha_limite, sla.fecha_limite);
  assert.strictEqual(r.sla_horas, 8);
});
t('forma compatible con Resultado/Actualizar medicion (D-25/D-26): mismas llaves en aprobar y transferir', () => {
  const a = modo('Medio', 'Alta').r;
  const tr = modo('Alto', 'Alta').r;
  // C2: aprobar no lleva mensaje (lo pone `Mensaje de decisión`); solo la transferencia lleva mensaje y mensaje_sin_aviso.
  assert.deepStrictEqual(Object.keys(tr).filter((k) => !(k in a)).sort(), ['mensaje', 'mensaje_sin_aviso']);
  assert.deepStrictEqual(Object.keys(a).filter((k) => !(k in tr)), []);
  for (const r of [a, tr]) for (const k of ['id_mensaje', 'ruta_medicion', 'modo_registro', 'accion', 'cerrar', 'motivo']) assert.ok(k in r, k);
  assert.ok('mensaje' in tr);
  assert.ok(!('mensaje_sin_aviso' in a));
});
t('regla de modo no muta sus entradas', () => {
  const comp = completitudCompleta('Alto', 'Alta');
  const sla = calc('Alto', 'Alta', '2026-11-18T09:00:00-06:00');
  const c0 = JSON.stringify(comp), s0 = JSON.stringify(sla);
  reglaDeModo({ DateTime, completitud: comp, sla });
  assert.strictEqual(JSON.stringify(comp), c0);
  assert.strictEqual(JSON.stringify(sla), s0);
});
t('textoFecha: dia, fecha y hora en espanol, sin setLocale', () => {
  assert.strictEqual(textoFecha(DateTime, '2026-12-28T16:00:00-06:00'), 'lunes 28 de diciembre de 2026 a las 16:00');
  assert.strictEqual(textoFecha(DateTime, '2026-11-18T09:05:00-06:00'), 'miércoles 18 de noviembre de 2026 a las 09:05');
  assert.strictEqual(textoFecha(DateTime, '2027-01-04T18:00:00-06:00'), 'lunes 4 de enero de 2027 a las 18:00');
  assert.strictEqual(textoFecha(DateTime, '2026-11-22T10:00:00-06:00'), 'domingo 22 de noviembre de 2026 a las 10:00');
});

// 2.4 Falla de modelo
const COMPLETITUD_SENSIBLE = () => evaluarCompletitud({
  catalogo: CATALOGO,
  validador: { categoria_candidata: 'Otro (TI)', campos: { descripcion: 'algo' } },
  clasificador: { categoria: 'Otro (TI)', subcategoria: 'Otro', impacto: 'Alto', urgencia: 'Alta' },
  ctx: CTX,
});
t('fallaDeModelo: mismas llaves que el transferir de Completitud (categoria sensible)', () => {
  const ref = COMPLETITUD_SENSIBLE();
  assert.strictEqual(ref.estado, 'transferir');
  const r = fallaDeModelo(CTX);
  assert.deepStrictEqual(Object.keys(r).sort(), Object.keys(ref).sort());
  assert.deepStrictEqual(Object.keys(r.conversacion).sort(), Object.keys(ref.conversacion).sort());
  // impacto/urgencia: en la referencia vienen del modelo (texto); en la falla son null por diseno.
  for (const k of Object.keys(ref).filter((x) => x !== 'impacto' && x !== 'urgencia')) assert.strictEqual(typeof r[k], typeof ref[k], 'tipo de ' + k);
});
t('fallaDeModelo: valores fijos', () => {
  const r = fallaDeModelo(CTX);
  assert.strictEqual(r.mesa, 'TI');
  assert.strictEqual(r.categoria_sugerida, '');
  assert.strictEqual(r.categoria_final, '');
  assert.deepStrictEqual(r.campos, {});
  assert.strictEqual(r.impacto, null);
  assert.strictEqual(r.urgencia, null);
  assert.strictEqual(r.id_mensaje, 'm-1');
  assert.strictEqual(r.campo, '');
  assert.deepStrictEqual(r.faltantes, []);
  assert.strictEqual(r.preguntas_seguimiento, '1');
  assert.strictEqual(r.estado, 'transferir');
  assert.strictEqual(r.accion, 'transferir');
  assert.strictEqual(r.ruta_medicion, 'transferencia');
  assert.strictEqual(r.modo_registro, 'transferido');
  assert.strictEqual(r.motivo, 'falla_modelo');
  assert.strictEqual(r.cerrar, true);
});
t('fallaDeModelo: conversacion {texto_original, historial JSON, preguntas_hechas, categoria_candidata}', () => {
  const r = fallaDeModelo(CTX);
  assert.deepStrictEqual(r.conversacion, {
    texto_original: 'La impresora del piso 3 no imprime',
    historial: JSON.stringify(CTX.historial),
    preguntas_hechas: '1',
    categoria_candidata: '',
  });
  const sin = fallaDeModelo({ id_mensaje: 'm-2', texto_modelo: 'solo texto modelo' });
  assert.strictEqual(sin.conversacion.texto_original, 'solo texto modelo');
  assert.strictEqual(sin.conversacion.historial, '[]');
  assert.strictEqual(sin.conversacion.preguntas_hechas, '0');
  assert.strictEqual(sin.preguntas_seguimiento, '0');
});
t('fallaDeModelo: sin texto de error ni PII (BR-9); ignora campos ajenos del ctx', () => {
  const ctx = { ...CTX, error: 'Error 404 models/xyz not found API_KEY_SECRET', message: 'boom', contacto: 'persona@ejemplo.invalid', telefono: '5512345678' };
  const r = fallaDeModelo(ctx);
  const s = JSON.stringify(r);
  assert.ok(!/404|not found|API_KEY|boom|ejemplo\.invalid|5512345678/i.test(s));
  assert.ok(!PII.test(s));
});
t('fallaDeModelo: mensajes honestos (D-17)', () => {
  const r = fallaDeModelo(CTX);
  assert.ok(/persona de TI/i.test(r.mensaje));
  assert.ok(/no pude avisar/i.test(r.mensaje_sin_aviso));
  assert.ok(!/ya (le )?(envi|avis)/i.test(r.mensaje_sin_aviso));
  assert.ok(!/error|404|falla/i.test(r.mensaje + r.mensaje_sin_aviso));
});

// 2.5 fallaDeModelo(ctx, base): C2 la usa también tras un fallo del `Redactor` (la clasificación y el SLA ya existen).
// Como en n8n: `Prioridad y SLA` agrega `fecha_limite_texto` y `Regla de modo` lo conserva (...sla). Con nota_sla (T-18).
const BASE_REGLA = () => {
  const r = modo('Medio', 'Alta', '2026-12-24T16:00:00-06:00', null).r;
  return { ...r, fecha_limite_texto: textoFecha(DateTime, r.fecha_limite) };
};
t('fallaDeModelo SIN base: idéntica a la de C1 (el segundo argumento es opcional)', () => {
  assert.deepStrictEqual(fallaDeModelo(CTX), fallaDeModelo(CTX, undefined));
  assert.deepStrictEqual(fallaDeModelo(CTX), fallaDeModelo(CTX, null));
});
t('fallaDeModelo CON base: la clasificación y el SLA salen de la base', () => {
  const b = { ...BASE_REGLA(), fecha_limite_texto: 'lunes 28 de diciembre de 2026 a las 16:00' };
  const r = fallaDeModelo(CTX, b);
  for (const k of ['mesa', 'categoria_sugerida', 'categoria_final', 'campos', 'impacto', 'urgencia', 'prioridad', 'sla_horas', 'fecha_limite', 'fecha_limite_texto', 'nota_sla']) {
    assert.deepStrictEqual(r[k], b[k], k);
  }
  assert.strictEqual(r.categoria_final, 'Impresión y periféricos / Impresora no imprime');
  assert.strictEqual(r.nota_sla, 'SLA calculado sin festivos');
});
t('fallaDeModelo CON base: estado, acción, ruta, modo, motivo, cerrar y mensajes salen de la falla', () => {
  const b = BASE_REGLA();
  const r = fallaDeModelo(CTX, b);
  const sin = fallaDeModelo(CTX);
  for (const k of ['estado', 'accion', 'ruta_medicion', 'modo_registro', 'motivo', 'cerrar', 'mensaje', 'mensaje_sin_aviso', 'campo', 'faltantes', 'id_mensaje', 'preguntas_seguimiento', 'conversacion']) {
    assert.deepStrictEqual(r[k], sin[k], k);
  }
  assert.strictEqual(r.estado, 'transferir');
  assert.strictEqual(r.motivo, 'falla_modelo');
  assert.strictEqual(r.modo_registro, 'transferido');
  assert.ok(!('modo' in r), 'la base no arrastra "modo: aprobar" a la transferencia');
});
t('fallaDeModelo CON base: mismas llaves que sin base más las de SLA (Resultado y Actualizar medición no cambian)', () => {
  const r = fallaDeModelo(CTX, BASE_REGLA());
  const sin = fallaDeModelo(CTX);
  for (const k of Object.keys(sin)) assert.ok(k in r, 'falta ' + k);
  assert.deepStrictEqual(Object.keys(r).filter((k) => !(k in sin)).sort(), ['fecha_limite', 'fecha_limite_texto', 'nota_sla', 'prioridad', 'sla_horas']);
});
t('fallaDeModelo CON base: no copia contacto, texto de error ni llaves ajenas de la base (BR-9)', () => {
  const b = { ...BASE_REGLA(), contacto: 'usuario.demo@alfa.example', error: '404 API_KEY_SECRET', mensaje: 'Listo, registré tu solicitud' };
  const r = fallaDeModelo(CTX, b);
  const txt = JSON.stringify(r);
  assert.ok(!/alfa.example|API_KEY|404|registré/i.test(txt));
  assert.ok(!('contacto' in r) && !('error' in r));
});
t('fallaDeModelo CON base: no muta la base', () => {
  const b = BASE_REGLA();
  const antes = JSON.stringify(b);
  fallaDeModelo(CTX, b);
  assert.strictEqual(JSON.stringify(b), antes);
});

// Fase 3: en produccion `Normalizar` entrega `recibido_en` en UTC con milisegundos (new Date(...).toISOString()), no con -06:00.
t('recibido_en en UTC con Z (como lo entrega Normalizar): T-20 sigue dando lun 28-dic 16:00 -06:00', () => {
  const r = calc('Alto', 'Media', new Date('2026-12-24T16:00:00-06:00').toISOString());
  assert.strictEqual(new Date('2026-12-24T16:00:00-06:00').toISOString(), '2026-12-24T22:00:00.000Z');
  assert.strictEqual(r.fecha_limite, '2026-12-28T16:00:00-06:00');
  assert.strictEqual(r.sla_horas, 8);
  assert.strictEqual(textoFecha(DateTime, r.fecha_limite), 'lunes 28 de diciembre de 2026 a las 16:00');
});

console.log('\n' + n + ' pruebas de Prioridad y SLA pasan');
