// Nodo `Preparar contexto` (D-02): une el mensaje actual con la conversación abierta del mismo id_hilo.
// Solo maneja texto ya enmascarado por `Guardian`; nunca toca `contacto` (BR-9).
function prepararContexto(base, fila) {
  const f = fila || {};
  const abierta = f.id_hilo && f.estado === 'abierta';
  const actual = String(base.texto_enmascarado == null ? '' : base.texto_enmascarado);
  if (!abierta) {
    return { turno: 'nuevo', texto_original: actual, texto_modelo: actual, preguntas_hechas: 0, historial: [], categoria_candidata: '' };
  }
  let historial;
  try { historial = JSON.parse(f.historial || '[]'); } catch (e) { historial = []; }
  if (!Array.isArray(historial)) historial = [];
  const ultima = historial[historial.length - 1];
  if (ultima && ultima.respuesta == null) ultima.respuesta = actual;
  else historial.push({ pregunta: null, respuesta: actual });
  const original = String(f.texto_original || '');
  const turnos = historial.map((p) => (p.pregunta ? 'Pregunta: ' + p.pregunta + '\n' : '') + 'Respuesta: ' + p.respuesta).join('\n');
  const n = Number(f.preguntas_hechas);
  return {
    turno: 'continuacion',
    texto_original: original,
    texto_modelo: original + '\n' + turnos,
    preguntas_hechas: Number.isFinite(n) ? n : 0,
    historial,
    categoria_candidata: String(f.categoria_candidata || ''),
  };
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { prepararContexto };
}

if (typeof $input !== 'undefined') {
  const base = $('Evaluar emergencia').first().json;
  const fila = $('Leer conversación').first().json || {};
  const r = prepararContexto(base, fila);
  return [{ json: {
    empresa_id: base.empresa_id,
    canal: base.canal,
    id_hilo: base.id_hilo,
    id_mensaje: base.id_mensaje,
    recibido_en: base.recibido_en,
    ...r,
  } }];
}
