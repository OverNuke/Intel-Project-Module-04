// Nodo `Prioridad y SLA` (FR-14 a FR-17, BR-3, NFR-15, anexos H.2 y H.3).
// BR-3: prioridad y horas salen SOLO de la matriz; el modelo nunca las propone ni las influye.
// Funciones puras. Sin `require` (falla en el Code de n8n): Luxon llega como parámetro `DateTime`
// (en n8n es el global; en Node, pruebas_sla.js hace require('luxon')).
const NOTA_SIN_FESTIVOS = 'SLA calculado sin festivos';
const MAX_DIAS = 400;

function sinAcentos(v) {
  return String(v == null ? '' : v).normalize('NFD').replace(/[̀-ͯ]/g, '').trim().toLowerCase();
}

// BR-14: "Crítica" se compara sin acentos (las filas se insertaron a mano).
function esCritica(prioridad) {
  return sinAcentos(prioridad) === 'critica';
}

// Año actual (en America/Mexico_City) y el siguiente. Siempre ambos (desviación del brief: no se sabe antes si cruza).
function aniosFestivos(DateTime, recibido_en) {
  const dt = DateTime.fromISO(String(recibido_en), { setZone: true }).setZone('America/Mexico_City');
  if (!dt.isValid) throw new Error('recibido_en inválido: ' + recibido_en);
  return [dt.year, dt.year + 1];
}

// Nager.Date devuelve objetos {date:'YYYY-MM-DD', global:boolean, ...}. Solo cuentan los que no son `global === false`.
function festivosValidos(lista) {
  if (!Array.isArray(lista)) return [];
  return lista
    .map((f) => (typeof f === 'string' ? { date: f, global: true } : f))
    .filter((f) => f && typeof f.date === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(f.date) && f.global !== false)
    .map((f) => f.date);
}

// Los valores de la tabla son TEXTO: la conversión a número es explícita.
function calcularPrioridad(filas, impacto, urgencia) {
  const fila = (filas || []).find((f) => f && sinAcentos(f.impacto) === sinAcentos(impacto) && sinAcentos(f.urgencia) === sinAcentos(urgencia));
  if (!fila) throw new Error('Sin fila en la matriz para impacto=' + impacto + ' urgencia=' + urgencia + ' (BR-3: sin prioridad por defecto)');
  const texto = fila.sla_horas_habiles;
  const horas = typeof texto === 'string' && texto.trim() === '' ? NaN : Number(texto);
  if (texto === null || texto === undefined || !Number.isFinite(horas) || horas <= 0) {
    throw new Error('sla_horas_habiles inválido en la matriz: ' + texto);
  }
  return { prioridad: String(fila.prioridad), sla_horas: horas };
}

function aMinutos(hhmm, campo) {
  const m = /^(\d{1,2}):(\d{2})$/.exec(String(hhmm == null ? '' : hhmm).trim());
  const min = m ? Number(m[1]) * 60 + Number(m[2]) : NaN;
  if (!Number.isFinite(min) || min < 0 || min > 24 * 60) throw new Error('Calendario inválido: ' + campo + '=' + hhmm);
  return min;
}

function leerCalendario(calendario) {
  if (!calendario) throw new Error('Calendario inválido: sin fila');
  if (String(calendario.dias).trim().toUpperCase() !== 'L-V') throw new Error('Calendario inválido: dias=' + calendario.dias + ' (solo L-V verificado)');
  const cal = {
    zona: String(calendario.zona_horaria || '').trim(),
    inicio: aMinutos(calendario.inicio, 'inicio'),
    fin: aMinutos(calendario.fin, 'fin'),
    comidaIni: aMinutos(calendario.comida_inicio, 'comida_inicio'),
    comidaFin: aMinutos(calendario.comida_fin, 'comida_fin'),
  };
  if (!(cal.inicio < cal.comidaIni && cal.comidaIni <= cal.comidaFin && cal.comidaFin < cal.fin)) throw new Error('Calendario inválido: horas incoherentes');
  return cal;
}

// Suma `horas` hábiles a `inicio` (DateTime). Reglas de borde (design.md):
// 1. El inicio avanza al siguiente momento hábil (fuera de L-V, festivo, antes de inicio, en [comida), o desde el fin).
// 2. Las horas se suman por tramos que terminan en la comida o en el fin; si el vencimiento cae exacto en el final de un tramo, se queda ahí.
// 3. Tope de 400 días naturales: si se supera, throw.
function sumarHorasHabiles(DateTime, inicio, horas, festivos, calendario) {
  const cal = leerCalendario(calendario);
  const horasN = Number(horas);
  if (!Number.isFinite(horasN) || horasN <= 0) throw new Error('Horas de SLA inválidas: ' + horas);
  const setFest = new Set(festivosValidos(festivos));
  const zona = DateTime.fromISO('2000-01-03T12:00:00', { zone: cal.zona });
  if (!zona.isValid) throw new Error('Zona horaria inválida: ' + cal.zona);
  if (!inicio || !inicio.isValid) throw new Error('Inicio inválido');

  const origen = inicio.setZone(cal.zona).set({ millisecond: 0 });
  const limiteDia = origen.startOf('day').plus({ days: MAX_DIAS });
  const habil = (d) => d.weekday <= 5 && !setFest.has(d.toISODate());
  const alDia = (d) => d.startOf('day');
  const enMin = (d, min) => d.set({ hour: Math.floor(min / 60), minute: min % 60, second: 0, millisecond: 0 });
  const minDelDia = (d) => d.hour * 60 + d.minute;
  const siguienteDiaHabil = (d) => {
    let x = alDia(d).plus({ days: 1 });
    while (!habil(x)) {
      x = x.plus({ days: 1 });
      if (x > limiteDia) throw new Error('El SLA supera el tope de ' + MAX_DIAS + ' días');
    }
    return enMin(x, cal.inicio);
  };

  // Regla 1: avanzar al siguiente momento hábil.
  let cur = origen;
  if (!habil(cur)) cur = siguienteDiaHabil(cur);
  else {
    const m = minDelDia(cur);
    if (m < cal.inicio) cur = enMin(cur, cal.inicio);
    else if (m >= cal.comidaIni && m < cal.comidaFin) cur = enMin(cur, cal.comidaFin);
    else if (m >= cal.fin) cur = siguienteDiaHabil(cur);
  }

  // Regla 2: sumar por tramos.
  let resto = horasN * 60;
  for (;;) {
    if (cur > limiteDia) throw new Error('El SLA supera el tope de ' + MAX_DIAS + ' días');
    const m = minDelDia(cur);
    const finTramo = m < cal.comidaIni ? cal.comidaIni : cal.fin;
    const libre = finTramo - m;
    if (resto <= libre) return cur.plus({ minutes: resto });
    resto -= libre;
    cur = finTramo === cal.comidaIni ? enMin(cur, cal.comidaFin) : siguienteDiaHabil(cur);
  }
}

// Entrada: impacto, urgencia, recibido_en (+ tablas y festivos ya leídos). Salida: {prioridad, sla_horas, fecha_limite, nota_sla}.
// `festivos`: lista de Nager.Date, o null/undefined/no-lista si la llamada falló (FR-16: se calcula sin festivos y se anota).
function calcularSla({ DateTime, filas, calendario, festivos, impacto, urgencia, recibido_en }) {
  const { prioridad, sla_horas } = calcularPrioridad(filas, impacto, urgencia);
  const cal = leerCalendario(calendario);
  const recibido = DateTime.fromISO(String(recibido_en), { setZone: true });
  if (typeof recibido_en !== 'string' || !recibido.isValid) throw new Error('recibido_en inválido: ' + recibido_en);
  const fallo = !Array.isArray(festivos);
  const limite = sumarHorasHabiles(DateTime, recibido, sla_horas, fallo ? [] : festivos, calendario);
  return {
    prioridad,
    sla_horas,
    fecha_limite: limite.setZone(cal.zona).toISO({ suppressMilliseconds: true }),
    nota_sla: fallo ? NOTA_SIN_FESTIVOS : '',
  };
}

const DIAS = ['lunes', 'martes', 'miércoles', 'jueves', 'viernes', 'sábado', 'domingo'];
const MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'];

// Fecha legible en español con arreglos propios (sin setLocale: el ICU de Node y el del contenedor pueden diferir).
// `iso` lleva su propio offset; se muestra la hora local de ese offset (la fecha límite sale en -06:00).
function textoFecha(DateTime, iso) {
  const dt = DateTime.fromISO(String(iso), { setZone: true });
  if (!dt.isValid) throw new Error('fecha_limite inválida: ' + iso);
  const hh = String(dt.hour).padStart(2, '0');
  const mm = String(dt.minute).padStart(2, '0');
  return DIAS[dt.weekday - 1] + ' ' + dt.day + ' de ' + MESES[dt.month - 1] + ' de ' + dt.year + ' a las ' + hh + ':' + mm;
}

// Nodo `Regla de modo` (BR-14d, D-05). Solo la prioridad de la matriz decide: Crítica => transferir; el resto => aprobar.
// El modelo y el texto del usuario no intervienen (BR-3, BR-10). Salida: {...Completitud, ...SLA, modo, ...contrato}.
// La política por categoría de BR-5 queda para la Capa 2 (simplificación deliberada).
function reglaDeModo({ DateTime, completitud, sla }) {
  const base = { ...completitud, ...sla };
  if (esCritica(sla.prioridad)) {
    return {
      ...base, modo: 'transferir', estado: 'transferir', accion: 'transferir', ruta_medicion: 'transferencia',
      modo_registro: 'transferido', motivo: 'prioridad_critica', cerrar: true,
      mensaje: 'Tu solicitud tiene prioridad crítica, así que necesito que una persona de TI la atienda. Ya le envié lo que recogimos.',
      mensaje_sin_aviso: 'Tu solicitud tiene prioridad crítica y necesito que una persona de TI la atienda, pero no pude avisarle. Contacta a TI por otro medio.',
    };
  }
  // C2: ya no hay mensaje provisional. En aprobar, el mensaje al usuario lo arma `Mensaje de decisión` (nodo_aprobacion_registro.js)
  // después de la decisión humana; `nota_sla` viaja en la salida para el ticket y el correo de aprobación.
  // `Completitud` (estado completo) trae su propio `mensaje` de C1 ("El registro del ticket aún está en construcción"): también se quita.
  const { mensaje: _mensajeC1, ...sinMensaje } = base;
  return {
    ...sinMensaje, modo: 'aprobar', accion: 'responder', ruta_medicion: 'completo', modo_registro: '', cerrar: true,
  };
}

// Nodo `Falla de modelo` (BR-14c, D-27b). Solo recibe el contexto (`Preparar contexto`): nunca el texto del error ni PII (BR-9).
// Devuelve exactamente las llaves del `transferir` de Completitud para que Resultado y Actualizar medición no cambien (D-25, D-26).
// C2: `base` (opcional) es la salida de `Regla de modo`; la usa la falla del `Redactor`, cuando la clasificación y el SLA ya existen.
// Precedencia por llave: la clasificación y el SLA salen de `base`; estado, acción, ruta, modo, motivo, cerrar y mensajes salen de la falla.
// Lista blanca: nada más de `base` se copia (ni contacto ni texto de error, BR-9). Sin `base`, la salida es idéntica a la de C1.
const LLAVES_DE_BASE = ['mesa', 'categoria_sugerida', 'categoria_final', 'campos', 'impacto', 'urgencia', 'prioridad', 'sla_horas', 'fecha_limite', 'fecha_limite_texto', 'nota_sla'];
function fallaDeModelo(ctx, base) {
  const hechas = Number(ctx.preguntas_hechas) || 0;
  const deBase = {};
  if (base && typeof base === 'object') {
    for (const k of LLAVES_DE_BASE) if (k in base) deBase[k] = base[k];
  }
  return {
    mesa: 'TI', categoria_sugerida: '', categoria_final: '', campos: {}, impacto: null, urgencia: null,
    ...deBase,
    id_mensaje: ctx.id_mensaje,
    campo: '', faltantes: [], preguntas_seguimiento: String(hechas),
    conversacion: {
      texto_original: ctx.texto_original || ctx.texto_modelo,
      historial: JSON.stringify(ctx.historial || []),
      preguntas_hechas: String(hechas),
      categoria_candidata: '',
    },
    estado: 'transferir', accion: 'transferir', ruta_medicion: 'transferencia', modo_registro: 'transferido',
    motivo: 'falla_modelo', cerrar: true,
    mensaje: 'Necesito que una persona de TI revise tu caso. Ya le envié lo que recogimos.',
    mensaje_sin_aviso: 'Necesito que una persona de TI revise tu caso, pero no pude avisarle. Contacta a TI por otro medio.',
  };
}

// Une las respuestas de `Festivos Nager.Date` (HTTP con fullResponse y continueRegularOutput): `{statusCode, body:[...]}`, o `{error}` si falló.
// Devuelve la lista unida, o `null` si falló CUALQUIER año (FR-16: se calcula sin festivos y se anota; nunca festivos parciales).
function festivosDeRespuestas(respuestas, esperadas) {
  if (!Array.isArray(respuestas) || respuestas.length !== esperadas) return null;
  const todos = [];
  for (const r of respuestas) {
    if (!r || r.error !== undefined || r.statusCode !== 200) return null;
    let cuerpo = r.body;
    if (typeof cuerpo === 'string') {
      try { cuerpo = JSON.parse(cuerpo); } catch (e) { return null; }
    }
    if (!Array.isArray(cuerpo)) return null;
    todos.push(...cuerpo);
  }
  return todos;
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { NOTA_SIN_FESTIVOS, sinAcentos, esCritica, aniosFestivos, festivosValidos, festivosDeRespuestas, calcularPrioridad, sumarHorasHabiles, calcularSla, textoFecha, reglaDeModo, fallaDeModelo };
}

// En n8n este MISMO archivo se pega en cuatro nodos Code; cada uno distingue su papel por el nodo anterior (`$prevNode.name`),
// nunca por la forma de la entrada (un {error} de Nager.Date y uno de un agente se parecen).
//   `Años de festivos`   (viene de `Leer calendario`)      => dos ítems {anio}: año y año+1.
//   `Prioridad y SLA`    (viene de `Festivos Nager.Date`)  => {prioridad, sla_horas, fecha_limite, fecha_limite_texto, nota_sla}.
//   `Regla de modo`      (viene de `Prioridad y SLA`)      => {...Completitud, ...SLA, modo, ...contrato}.
//   `Falla de modelo`    (viene de Enrutador/Validador/Clasificador, salida de error) => transferencia por falla (solo lee `Preparar contexto`).
//                        (viene de Redactor, salida de error)                           => lo mismo, con la clasificación y el SLA de `Regla de modo` (C2).
if (typeof $input !== 'undefined') {
  const previo = typeof $prevNode !== 'undefined' && $prevNode ? $prevNode.name : undefined;
  if (previo === 'Leer calendario') {
    const ctx = $('Preparar contexto').first().json;
    return aniosFestivos(DateTime, ctx.recibido_en).map((anio) => ({ json: { anio } }));
  }
  if (previo === 'Festivos Nager.Date') {
    const completitud = $('Completitud').first().json;
    const ctx = $('Preparar contexto').first().json;
    const filas = $('Leer matriz').all().map((i) => i.json);
    const calendario = $('Leer calendario').first().json;
    const festivos = festivosDeRespuestas($input.all().map((i) => i.json), $('Años de festivos').all().length);
    const r = calcularSla({ DateTime, filas, calendario, festivos, impacto: completitud.impacto, urgencia: completitud.urgencia, recibido_en: ctx.recibido_en });
    return [{ json: { ...r, fecha_limite_texto: textoFecha(DateTime, r.fecha_limite) } }];
  }
  if (previo === 'Prioridad y SLA') {
    const completitud = $('Completitud').first().json;
    return [{ json: reglaDeModo({ DateTime, completitud, sla: $input.first().json }) }];
  }
  if (previo === 'Enrutador' || previo === 'Validador' || previo === 'Clasificador') {
    return [{ json: fallaDeModelo($('Preparar contexto').first().json) }];
  }
  if (previo === 'Redactor') {
    // C2: el borrador falló después de clasificar y calcular el SLA; se conservan para la medición y el paquete (BR-14c).
    return [{ json: fallaDeModelo($('Preparar contexto').first().json, $('Regla de modo').first().json) }];
  }
  throw new Error('Papel desconocido: nodo anterior = ' + previo);
}
