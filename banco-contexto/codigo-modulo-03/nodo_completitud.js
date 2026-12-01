// Nodos `Armar catálogo TI` y `Completitud`.
// BR-2: los campos obligatorios salen de la categoría FINAL (la del Clasificador), no de la candidata del Validador.
// BR-3: este nodo nunca emite prioridad ni horas de SLA. D-06: impacto/urgencia null se preguntan.
const MAX_PREGUNTAS = 3;
const MAX_PALABRAS = 80;

function armarCatalogo(filas) {
  const validas = (filas || []).filter((f) => f && f.categoria);
  const catalogo_txt = validas
    .map((f) => f.categoria + ' > ' + f.subcategoria + ': ' + String(f.campos_obligatorios || '').split('|').filter(Boolean).join(', '))
    .join('\n');
  const catalogo_filas = validas.map((f) => ({
    categoria: f.categoria, subcategoria: f.subcategoria, tipo_default: f.tipo_default,
    campos_obligatorios: f.campos_obligatorios, sensible: f.sensible, promovible: f.promovible,
  }));
  return { catalogo_txt, catalogo_filas };
}

function faltante(v) {
  if (v === null || v === undefined) return true;
  const s = String(v).trim();
  return s === '' || /^(null|no indicado|desconocido|n\/a|ninguno)$/i.test(s);
}

function preguntaValida(p) {
  if (typeof p !== 'string') return false;
  const t = p.trim();
  const signos = (t.match(/\?/g) || []).length;
  return t.length > 0 && signos === 1 && t.split(/\s+/).length <= MAX_PALABRAS;
}

function plantilla(campo) {
  const etiqueta = campo === 'impacto' ? 'a cuántas personas o servicios afecta (muchas, un equipo o solo tú)'
    : campo === 'urgencia' ? 'qué tan urgente es (necesitas resolverlo hoy, esta semana o puede esperar)'
    : campo.replace(/_/g, ' ');
  return '¿Puedes decirme ' + etiqueta + '?';
}

function evaluarCompletitud({ catalogo, validador, clasificador: clasificadorCrudo, ctx }) {
  // El modelo devuelve texto: cualquier valor fuera de la escala (p. ej. 'NINGUNO') cuenta como null (D-06).
  const enEscala = (v, escala) => (escala.includes(v) ? v : null);
  const clasificador = { ...clasificadorCrudo, impacto: enEscala(clasificadorCrudo.impacto, ['Alto', 'Medio', 'Bajo']), urgencia: enEscala(clasificadorCrudo.urgencia, ['Alta', 'Media', 'Baja']) };
  const hechas = Number(ctx.preguntas_hechas) || 0;
  const cat_final = clasificador.categoria + ' / ' + clasificador.subcategoria;
  const comun = {
    mesa: 'TI',
    categoria_sugerida: String(validador.categoria_candidata || ''),
    categoria_final: cat_final,
    campos: validador.campos || {},
    impacto: clasificador.impacto == null ? null : clasificador.impacto,
    urgencia: clasificador.urgencia == null ? null : clasificador.urgencia,
    id_mensaje: ctx.id_mensaje,
    campo: '', faltantes: [], modo_registro: '', motivo: '', preguntas_seguimiento: String(hechas),
    conversacion: {
      texto_original: ctx.texto_original || ctx.texto_modelo,
      historial: JSON.stringify(ctx.historial || []),
      preguntas_hechas: String(hechas),
      categoria_candidata: String(validador.categoria_candidata || ''),
    },
  };
  const transferir = (motivo) => ({
    ...comun, estado: 'transferir', accion: 'transferir', ruta_medicion: 'transferencia', modo_registro: 'transferido', motivo, cerrar: true,
    mensaje: 'Necesito que una persona de TI revise tu caso. Ya le envié lo que recogimos.',
    mensaje_sin_aviso: 'Necesito que una persona de TI revise tu caso, pero no pude avisarle. Contacta a TI por otro medio.',
  });

  const fila = catalogo.find((r) => r.categoria === clasificador.categoria && r.subcategoria === clasificador.subcategoria)
    || catalogo.find((r) => r.categoria === clasificador.categoria);
  if (!fila) return transferir('falla_modelo');
  if (String(fila.sensible).toLowerCase() === 'si') return transferir('categoria_sensible');

  const obligatorios = String(fila.campos_obligatorios || '').split('|').filter(Boolean);
  let campos = validador.campos || {};
  // Atajo de completitud (T-07): con Alto x Alta no se pregunta `desde_cuando`; basta saber que el caso existe.
  // La condición Alto x Alta refleja la matriz H.2 (única combinación que mapea a Crítica). BR-3 intacto: la prioridad y el SLA
  // siguen saliendo solo de la matriz en `Prioridad y SLA`; esto solo evita una pregunta de seguimiento.
  // DESVIACIÓN a registrar en DECISIONES (Fase 6). Alternativa descartada: un valor por defecto genérico para todas las
  // combinaciones, porque eliminaría la pregunta de seguimiento de todo el producto.
  // D-63: no se inventa el dato; queda "No indicado" (lo que mostrará la plantilla de aprobación) y solo se exime de `faltantes`.
  const atajoDesde = clasificador.impacto === 'Alto' && clasificador.urgencia === 'Alta' && obligatorios.includes('desde_cuando') && faltante(campos.desde_cuando);
  if (atajoDesde) {
    campos = { ...campos, desde_cuando: 'No indicado' };
    comun.campos = campos;
  }
  const faltantes = obligatorios.filter((c) => !(atajoDesde && c === 'desde_cuando') && faltante(campos[c]));
  if (clasificador.impacto == null) faltantes.push('impacto');
  if (clasificador.urgencia == null) faltantes.push('urgencia');

  if (faltantes.length === 0) {
    return { ...comun, estado: 'completo', accion: 'responder', ruta_medicion: 'completo', cerrar: true,
      mensaje: 'Tengo todos los datos de tu solicitud. El registro del ticket aún está en construcción en esta versión.' };
  }
  if (hechas >= MAX_PREGUNTAS) return { ...transferir('preguntas_agotadas'), faltantes };

  const campo = faltantes[0];
  const sugerida = validador.pregunta;
  const usarValidador = (validador.faltantes || []).includes(campo) && preguntaValida(sugerida);
  const mensaje = usarValidador ? sugerida.trim() : plantilla(campo);
  const historial = (ctx.historial || []).concat([{ pregunta: mensaje, respuesta: null }]);
  return { ...comun, estado: 'faltan_datos', accion: 'preguntar', ruta_medicion: 'pregunta', cerrar: false,
    faltantes, campo, mensaje, preguntas_seguimiento: String(hechas + 1),
    conversacion: { ...comun.conversacion, historial: JSON.stringify(historial), preguntas_hechas: String(hechas + 1) } };
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { armarCatalogo, evaluarCompletitud };
}

// En n8n este archivo se pega en dos nodos: `Armar catálogo TI` (recibe filas con `categoria`) y `Completitud` (recibe la salida del Clasificador, con `output`).
if (typeof $input !== 'undefined') {
  const primero = $input.first() ? $input.first().json : {};
  if (primero && primero.output === undefined) {
    const ctx = $('Preparar contexto').first().json;
    const c = armarCatalogo($input.all().map((i) => i.json));
    return [{ json: { ...c, texto_modelo: ctx.texto_modelo } }];
  }
  const ctx = $('Preparar contexto').first().json;
  const catalogo = $('Armar catálogo TI').first().json.catalogo_filas;
  const validador = $('Validador').first().json.output;
  const r = evaluarCompletitud({ catalogo, validador, clasificador: primero.output, ctx });
  return [{ json: r }];
}
