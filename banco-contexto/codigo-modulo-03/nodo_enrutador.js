// Nodos `Armar entrada Enrutador` e `Interpretar ruta`.
// NFR-36: el Enrutador ve solo áreas y palabras clave, sin catálogos ni contactos. BR-9: solo texto enmascarado.
const AREAS = ['TI', 'ACC', 'RH', 'FIN', 'MTO', 'COM', 'OPS', 'CLI', 'SEG', 'SIS'];
const RUTAS = ['incidente', 'solicitud', 'falta_informacion', 'fuera_de_alcance'];

function armarEntrada(filas, ctx) {
  const validas = (filas || []).filter((f) => f && f.mesa);
  const lista = validas
    .map((f) => '- ' + f.mesa + ' (' + f.nombre + '): ' + String(f.palabras_clave || '').split('|').filter(Boolean).join(', '))
    .join('\n');
  const nombres = {};
  for (const f of validas) nombres[f.mesa] = f.nombre;
  return { lista_areas: lista, texto_modelo: ctx.texto_modelo, nombres };
}

function interpretarRuta(salida, ctx, nombres) {
  if (!salida || typeof salida !== 'object') throw new Error('Interpretar ruta: salida del Enrutador vacía');
  const s = salida.output && typeof salida.output === 'object' ? salida.output : salida;
  if (!RUTAS.includes(s.ruta)) throw new Error('Interpretar ruta: ruta inválida: ' + JSON.stringify(s.ruta));
  let area = s.area;
  if (area === 'NINGUNA' || area === '' || area === undefined) area = null;
  if (area !== null && !AREAS.includes(area)) throw new Error('Interpretar ruta: area inválida: ' + JSON.stringify(s.area));

  const comun = { ruta: s.ruta, area, id_mensaje: ctx.id_mensaje, categoria_sugerida: '', categoria_final: '', preguntas_seguimiento: '0', cerrar: false };
  // Un mensaje vago ("ayuda") sin área clara no es fuera de alcance: en la Capa 1 solo hay TI, así que se pregunta como TI.
  if (s.ruta === 'falta_informacion' && area === null) return { ...comun, area: 'TI', destino: 'continuar', mesa: 'TI' };
  if (s.ruta === 'fuera_de_alcance' || area === null) {
    return { ...comun, destino: 'fuera_de_alcance', accion: 'responder', ruta_medicion: 'fuera_de_alcance', mesa: '', modo_registro: '', motivo: 'fuera_de_alcance',
      mensaje: 'No puedo ayudarte con eso: Ariadna atiende solicitudes de trabajo de tu empresa y, por ahora, solo de TI. Si tienes un problema de TI, cuéntamelo.' };
  }
  if (area !== 'TI') {
    const nombre = (nombres && nombres[area]) || area;
    return { ...comun, destino: 'limite_area', accion: 'responder', ruta_medicion: 'limite_area', mesa: area, modo_registro: '', motivo: 'area_sin_catalogo',
      mensaje: 'Tu solicitud parece del área ' + nombre + '. En esta versión solo atiendo TI, así que no la registré.' };
  }
  return { ...comun, destino: 'continuar', mesa: 'TI' };
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { armarEntrada, interpretarRuta, AREAS, RUTAS };
}

// En n8n, este mismo archivo se pega en dos nodos. Se distinguen por lo que reciben:
// `Armar entrada Enrutador` recibe las filas de `mesas` (traen `mesa`); `Interpretar ruta` recibe la salida del agente (trae `output`).
if (typeof $input !== 'undefined') {
  const ctx = $('Preparar contexto').first().json;
  const primero = $input.first() ? $input.first().json : {};
  if (primero && primero.mesa !== undefined && primero.output === undefined) {
    return [{ json: armarEntrada($input.all().map((i) => i.json), ctx) }];
  }
  const nombres = $('Armar entrada Enrutador').first().json.nombres;
  const r = interpretarRuta($input.first().json.output, ctx, nombres);
  return [{ json: r }];
}
