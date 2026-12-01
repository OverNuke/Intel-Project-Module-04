// Pruebas del tramo B (nodos Code). Ejecutar: node codigo/pruebas_tramo_b.js
const assert = require('assert');
const { prepararContexto } = require('./nodo_contexto.js');
const { armarEntrada, interpretarRuta } = require('./nodo_enrutador.js');
const { evaluarCompletitud, armarCatalogo } = require('./nodo_completitud.js');
const { armarPaquete } = require('./nodo_paquete.js');

let n = 0;
function t(nombre, fn) { fn(); n++; console.log('ok  ' + nombre); }

const base = { empresa_id: 'ALFA', canal: 'chat', id_hilo: 'h1', id_mensaje: 'm1', recibido_en: '2026-11-21T10:00:00.000Z', texto_enmascarado: 'No me conecta la VPN' };

// --- Preparar contexto ---
t('contexto: sin fila abierta => turno nuevo', () => {
  const r = prepararContexto(base, {});
  assert.strictEqual(r.turno, 'nuevo');
  assert.strictEqual(r.texto_modelo, 'No me conecta la VPN');
  assert.strictEqual(r.texto_original, 'No me conecta la VPN');
  assert.strictEqual(r.preguntas_hechas, 0);
  assert.deepStrictEqual(r.historial, []);
});
t('contexto: fila cerrada => turno nuevo', () => {
  assert.strictEqual(prepararContexto(base, { id_hilo: 'h1', estado: 'cerrada' }).turno, 'nuevo');
});
t('contexto: fila abierta => continuacion con la respuesta pegada a la ultima pregunta', () => {
  const fila = { id_hilo: 'h1', estado: 'abierta', texto_original: 'No me conecta la VPN', preguntas_hechas: '1',
    historial: JSON.stringify([{ pregunta: '¿Qué sistema operativo usas?', respuesta: null }]), categoria_candidata: 'Red y VPN' };
  const r = prepararContexto({ ...base, texto_enmascarado: 'Windows 11' }, fila);
  assert.strictEqual(r.turno, 'continuacion');
  assert.strictEqual(r.preguntas_hechas, 1);
  assert.strictEqual(r.historial[0].respuesta, 'Windows 11');
  assert.ok(r.texto_modelo.startsWith('No me conecta la VPN'));
  assert.ok(r.texto_modelo.includes('Pregunta: ¿Qué sistema operativo usas?'));
  assert.ok(r.texto_modelo.includes('Respuesta: Windows 11'));
  assert.strictEqual(r.texto_original, 'No me conecta la VPN');
});
t('contexto: historial corrupto no rompe', () => {
  const r = prepararContexto(base, { id_hilo: 'h1', estado: 'abierta', texto_original: 'x', historial: '{{no json', preguntas_hechas: 'abc' });
  assert.strictEqual(r.turno, 'continuacion');
  assert.strictEqual(r.preguntas_hechas, 0);
});
t('contexto: nunca expone contacto', () => {
  const r = prepararContexto({ ...base, contacto: 'a@b.c' }, {});
  assert.ok(!JSON.stringify(r).includes('a@b.c'));
});

// --- Enrutador: entrada ---
const mesas = [
  { mesa: 'TI', nombre: 'Tecnologías de la Información (TI)', palabras_clave: 'vpn|laptop|wifi', contacto: 'secreto@x.com' },
  { mesa: 'RH', nombre: 'Recursos Humanos (RH)', palabras_clave: 'nómina|vacaciones', contacto: 'rh@x.com' },
];
t('enrutador: la lista trae solo areas y palabras clave (NFR-36), sin contactos', () => {
  const r = armarEntrada(mesas, { texto_modelo: 'hola' });
  assert.ok(r.lista_areas.includes('TI (Tecnologías de la Información (TI)): vpn, laptop, wifi'));
  assert.ok(r.lista_areas.includes('RH'));
  assert.ok(!JSON.stringify(r).includes('@'));
  assert.strictEqual(r.nombres.RH, 'Recursos Humanos (RH)');
});

// --- Enrutador: interpretar ruta ---
const nombres = { TI: 'TI', RH: 'Recursos Humanos (RH)' };
t('ruta: incidente TI => continuar', () => {
  const r = interpretarRuta({ ruta: 'incidente', area: 'TI' }, base, nombres);
  assert.strictEqual(r.destino, 'continuar');
});
t('ruta: falta_informacion TI => continuar', () => {
  assert.strictEqual(interpretarRuta({ ruta: 'falta_informacion', area: 'TI' }, base, nombres).destino, 'continuar');
});
t('ruta: fuera_de_alcance => mensaje estandar, sin ticket ni transferencia (T-11)', () => {
  const r = interpretarRuta({ ruta: 'fuera_de_alcance', area: null }, base, nombres);
  assert.strictEqual(r.destino, 'fuera_de_alcance');
  assert.strictEqual(r.accion, 'responder');
  assert.strictEqual(r.ruta_medicion, 'fuera_de_alcance');
  assert.strictEqual(r.modo_registro, '');
});
t('ruta: fuera_de_alcance con area TI sigue siendo fuera', () => {
  assert.strictEqual(interpretarRuta({ ruta: 'fuera_de_alcance', area: 'TI' }, base, nombres).destino, 'fuera_de_alcance');
});
t('ruta: area "NINGUNA" o null con ruta de servicio => fuera', () => {
  assert.strictEqual(interpretarRuta({ ruta: 'solicitud', area: 'NINGUNA' }, base, nombres).destino, 'fuera_de_alcance');
  assert.strictEqual(interpretarRuta({ ruta: 'solicitud', area: null }, base, nombres).destino, 'fuera_de_alcance');
});
t('ruta: mensaje vago (falta_informacion sin area) => se atiende como TI, no como fuera de alcance', () => {
  const r = interpretarRuta({ ruta: 'falta_informacion', area: null }, base, nombres);
  assert.strictEqual(r.destino, 'continuar');
  assert.strictEqual(r.area, 'TI');
});
t('ruta: RH => limite de la capa 1 (C1-01), sin ticket', () => {
  const r = interpretarRuta({ ruta: 'solicitud', area: 'RH' }, base, nombres);
  assert.strictEqual(r.destino, 'limite_area');
  assert.strictEqual(r.mesa, 'RH');
  assert.ok(r.mensaje.includes('solo atiendo TI'));
  assert.strictEqual(r.motivo, 'area_sin_catalogo');
});
t('ruta: salida invalida lanza error (no se adivina)', () => {
  assert.throws(() => interpretarRuta({ ruta: 'otra', area: 'TI' }, base, nombres), /ruta/);
  assert.throws(() => interpretarRuta({ ruta: 'incidente', area: 'XYZ' }, base, nombres), /area/);
  assert.throws(() => interpretarRuta(null, base, nombres), /salida/);
});
t('ruta: acepta salida anidada en output', () => {
  assert.strictEqual(interpretarRuta({ output: { ruta: 'incidente', area: 'TI' } }, base, nombres).destino, 'continuar');
});

// --- Catalogo ---
const filas = [
  { categoria: 'Red y VPN', subcategoria: 'VPN', tipo_default: 'incidente', campos_obligatorios: 'sistema_operativo|tipo_conexion|mensaje_error|desde_cuando', sensible: 'no', promovible: 'no' },
  { categoria: 'Telefonía', subcategoria: 'Línea o llamadas', tipo_default: 'incidente', campos_obligatorios: 'extension_o_equipo|sintoma', sensible: 'no', promovible: 'no' },
  { categoria: 'Otro (TI)', subcategoria: 'Otro', tipo_default: 'incidente', campos_obligatorios: 'descripcion', sensible: 'si', promovible: 'no' },
];
t('catalogo: el texto lista categoria, subcategoria y campos, sin contactos', () => {
  const r = armarCatalogo(filas);
  assert.ok(r.catalogo_txt.includes('Red y VPN > VPN: sistema_operativo, tipo_conexion, mensaje_error, desde_cuando'));
  assert.strictEqual(r.catalogo_filas.length, 3);
});

// --- Completitud ---
const ctx0 = { ...base, turno: 'nuevo', texto_original: 'No me conecta la VPN', texto_modelo: 'No me conecta la VPN', preguntas_hechas: 0, historial: [] };
const cl = { categoria: 'Red y VPN', subcategoria: 'VPN', impacto: 'Medio', urgencia: 'Media' };
const val = (campos, faltantes, pregunta) => ({ categoria_candidata: 'Red y VPN', campos, faltantes, pregunta });
const completos = { sistema_operativo: 'Windows 11', tipo_conexion: 'casa', mensaje_error: 'credenciales inválidas', desde_cuando: '9:00' };

t('completitud: todo presente => completo', () => {
  const r = evaluarCompletitud({ catalogo: filas, validador: val(completos, [], null), clasificador: cl, ctx: ctx0 });
  assert.strictEqual(r.estado, 'completo');
  assert.strictEqual(r.accion, 'responder');
  assert.strictEqual(r.cerrar, true);
});
t('completitud: T-03 falta sistema operativo => 1 pregunta (<=80 palabras)', () => {
  const c = { ...completos, sistema_operativo: null };
  const r = evaluarCompletitud({ catalogo: filas, validador: val(c, ['sistema_operativo'], '¿Qué sistema operativo usas en tu equipo?'), clasificador: cl, ctx: ctx0 });
  assert.strictEqual(r.estado, 'faltan_datos');
  assert.strictEqual(r.accion, 'preguntar');
  assert.strictEqual(r.campo, 'sistema_operativo');
  assert.strictEqual(r.mensaje, '¿Qué sistema operativo usas en tu equipo?');
  assert.strictEqual(r.preguntas_seguimiento, '1');
  assert.strictEqual(r.cerrar, false);
  const h = JSON.parse(r.conversacion.historial);
  assert.deepStrictEqual(h[h.length - 1], { pregunta: r.mensaje, respuesta: null });
});
t('completitud: null, vacio y "No indicado" cuentan como faltante', () => {
  const c = { sistema_operativo: ' ', tipo_conexion: 'No indicado', mensaje_error: null, desde_cuando: 'ayer' };
  const r = evaluarCompletitud({ catalogo: filas, validador: val(c, [], null), clasificador: cl, ctx: ctx0 });
  assert.deepStrictEqual(r.faltantes, ['sistema_operativo', 'tipo_conexion', 'mensaje_error']);
});
t('completitud: la pregunta del Validador que no coincide se reemplaza por plantilla', () => {
  const c = { ...completos, desde_cuando: null };
  const r = evaluarCompletitud({ catalogo: filas, validador: val(c, ['ubicacion'], '¿En qué piso estás?'), clasificador: cl, ctx: ctx0 });
  assert.strictEqual(r.campo, 'desde_cuando');
  assert.ok(r.mensaje.includes('desde cuando'));
});
t('completitud: pregunta con dos signos de interrogacion o muy larga => plantilla', () => {
  const c = { ...completos, sistema_operativo: null };
  const r1 = evaluarCompletitud({ catalogo: filas, validador: val(c, ['sistema_operativo'], '¿Qué sistema usas? ¿Y la versión?'), clasificador: cl, ctx: ctx0 });
  assert.ok(r1.mensaje.includes('sistema operativo'));
  const larga = '¿' + Array(90).fill('palabra').join(' ') + '?';
  const r2 = evaluarCompletitud({ catalogo: filas, validador: val(c, ['sistema_operativo'], larga), clasificador: cl, ctx: ctx0 });
  assert.ok(r2.mensaje.split(/\s+/).length <= 80);
});
t('completitud: impacto o urgencia null => se preguntan (D-06)', () => {
  const r = evaluarCompletitud({ catalogo: filas, validador: val(completos, [], null), clasificador: { ...cl, impacto: null }, ctx: ctx0 });
  assert.strictEqual(r.accion, 'preguntar');
  assert.strictEqual(r.campo, 'impacto');
  assert.ok(r.mensaje.includes('?'));
});
t('completitud: NINGUNO del modelo equivale a null (D-06)', () => {
  const r = evaluarCompletitud({ catalogo: filas, validador: val(completos, [], null), clasificador: { ...cl, urgencia: 'NINGUNA' }, ctx: ctx0 });
  assert.strictEqual(r.campo, 'urgencia');
});
t('completitud: T-05 tras 3 preguntas y aun faltan datos => transferir (preguntas_agotadas)', () => {
  const c = { ...completos, sistema_operativo: null };
  const r = evaluarCompletitud({ catalogo: filas, validador: val(c, ['sistema_operativo'], '¿SO?'), clasificador: cl, ctx: { ...ctx0, turno: 'continuacion', preguntas_hechas: 3 } });
  assert.strictEqual(r.accion, 'transferir');
  assert.strictEqual(r.motivo, 'preguntas_agotadas');
  assert.strictEqual(r.modo_registro, 'transferido');
  assert.strictEqual(r.cerrar, true);
  assert.ok(r.mensaje_sin_aviso);
});
t('completitud: con 2 preguntas hechas todavia pregunta la tercera', () => {
  const c = { ...completos, sistema_operativo: null };
  const r = evaluarCompletitud({ catalogo: filas, validador: val(c, ['sistema_operativo'], '¿SO?'), clasificador: cl, ctx: { ...ctx0, preguntas_hechas: 2 } });
  assert.strictEqual(r.accion, 'preguntar');
  assert.strictEqual(r.preguntas_seguimiento, '3');
});
t('completitud: categoria sensible => transferir (BR-14d) aunque este completo', () => {
  const r = evaluarCompletitud({ catalogo: filas, validador: val({ descripcion: 'algo' }, [], null), clasificador: { categoria: 'Otro (TI)', subcategoria: 'Otro', impacto: 'Bajo', urgencia: 'Baja' }, ctx: ctx0 });
  assert.strictEqual(r.accion, 'transferir');
  assert.strictEqual(r.motivo, 'categoria_sensible');
});
t('completitud: categoria que no esta en el catalogo => transferir (no se inventa)', () => {
  const r = evaluarCompletitud({ catalogo: filas, validador: val({}, [], null), clasificador: { categoria: 'Inventada', subcategoria: 'X', impacto: 'Bajo', urgencia: 'Baja' }, ctx: ctx0 });
  assert.strictEqual(r.accion, 'transferir');
  assert.strictEqual(r.motivo, 'falla_modelo');
});
t('completitud: subcategoria desconocida pero categoria valida => usa la categoria', () => {
  const r = evaluarCompletitud({ catalogo: filas, validador: val(completos, [], null), clasificador: { ...cl, subcategoria: 'Otra cosa' }, ctx: ctx0 });
  assert.strictEqual(r.estado, 'completo');
});
t('completitud: no hay campo "prioridad" ni horas de SLA en la salida (BR-3)', () => {
  const r = evaluarCompletitud({ catalogo: filas, validador: val(completos, [], null), clasificador: cl, ctx: ctx0 });
  assert.ok(!('prioridad' in r) && !('sla_horas' in r));
});

// --- Completitud: atajo Alto x Alta (T-07; deviation a registrar en DECISIONES en la Fase 6) ---
const sinDesde = { ...completos, desde_cuando: null };
const critico = { ...cl, impacto: 'Alto', urgencia: 'Alta' };
t('completitud: Alto x Alta sin desde_cuando => completo con No indicado (T-07, D-63)', () => {
  const r = evaluarCompletitud({ catalogo: filas, validador: val(sinDesde, ['desde_cuando'], '¿Desde cuándo ocurre?'), clasificador: critico, ctx: ctx0 });
  assert.strictEqual(r.estado, 'completo');
  assert.strictEqual(r.accion, 'responder');
  assert.deepStrictEqual(r.faltantes, []);
  assert.strictEqual(r.campos.desde_cuando, 'No indicado'); // D-63: no se inventa un dato
  assert.strictEqual(r.cerrar, true);
  assert.ok(!('prioridad' in r) && !('sla_horas' in r));
});
t('completitud: Alto x Alta con desde_cuando dado conserva el valor del usuario', () => {
  const r = evaluarCompletitud({ catalogo: filas, validador: val(completos, [], null), clasificador: critico, ctx: ctx0 });
  assert.strictEqual(r.estado, 'completo');
  assert.strictEqual(r.campos.desde_cuando, '9:00');
});
t('completitud: Alto x Alta sin desde_cuando y sin otro campo => pregunta el otro, no desde_cuando', () => {
  const c = { ...sinDesde, sistema_operativo: null };
  const r = evaluarCompletitud({ catalogo: filas, validador: val(c, ['sistema_operativo'], '¿SO?'), clasificador: critico, ctx: ctx0 });
  assert.strictEqual(r.accion, 'preguntar');
  assert.deepStrictEqual(r.faltantes, ['sistema_operativo']);
});
t('completitud: otras combinaciones (Medio x Alta, Alto x Media) sin desde_cuando => siguen preguntando', () => {
  for (const [impacto, urgencia] of [['Medio', 'Alta'], ['Alto', 'Media'], ['Bajo', 'Baja']]) {
    const r = evaluarCompletitud({ catalogo: filas, validador: val(sinDesde, ['desde_cuando'], null), clasificador: { ...cl, impacto, urgencia }, ctx: ctx0 });
    assert.strictEqual(r.accion, 'preguntar', impacto + 'x' + urgencia);
    assert.strictEqual(r.campo, 'desde_cuando');
    assert.strictEqual(r.campos.desde_cuando, null);
  }
});
t('completitud: Alto x Alta en categoria que no pide desde_cuando no agrega el campo', () => {
  const r = evaluarCompletitud({ catalogo: filas, validador: val({ extension_o_equipo: 'x', sintoma: 'y' }, [], null), clasificador: { categoria: 'Telefonía', subcategoria: 'Línea o llamadas', impacto: 'Alto', urgencia: 'Alta' }, ctx: ctx0 });
  assert.strictEqual(r.estado, 'completo');
  assert.ok(!('desde_cuando' in r.campos));
});

// --- Paquete G.3 ---
t('paquete: asunto y campos G.3; el contacto del solicitante NO viaja en el correo', () => {
  const res = { motivo: 'preguntas_agotadas', campos: { sistema_operativo: null }, categoria_final: 'Red y VPN / VPN',
    conversacion: { historial: JSON.stringify([{ pregunta: '¿SO?', respuesta: 'no sé' }]) } };
  const p = armarPaquete({ res, ctx: { ...ctx0, texto_modelo: 'No me conecta la VPN\nPregunta: ¿SO?\nRespuesta: no sé' }, contactoSolicitante: 'usuario.demo@alfa.example', contactoTI: 'ti@x.com' });
  assert.strictEqual(p.para, 'ti@x.com');
  assert.strictEqual(p.asunto, '[Ariadna · TRANSFERENCIA] ALFA h1');
  for (const k of ['empresa_id: ALFA', 'id_hilo: h1', 'area_asignada: TI', 'motivo: preguntas_agotadas', 'campos_extraidos:', 'preguntas_y_respuestas:', 'transcripcion_enmascarada:'])
    assert.ok(p.cuerpo.includes(k), 'falta ' + k);
  for (const campo of ['cuerpo', 'cuerpo_html', 'asunto']) assert.ok(!String(p[campo]).includes('usuario.demo@alfa.example') && !String(p[campo]).includes('contacto_solicitante'), 'contacto en ' + campo);
  const resumen = p.cuerpo.split('\n').find((l) => l.startsWith('resumen: ')).slice(9);
  assert.ok(resumen.length <= 100);
});

console.log('\nTodas las pruebas del tramo B pasan (' + n + ')');
