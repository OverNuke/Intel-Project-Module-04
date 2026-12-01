// Nodos de C2: redacción del borrador, verificación de formato, correo de aprobación, decisión, folio, ticket y mensajes finales.
// Funciones puras. Sin `require` (falla en el Code de n8n): Luxon llega como parámetro `DateTime` (en n8n es el global).
// Patrón D-24/D-39: este MISMO archivo se pega byte a byte en varios nodos Code; cada uno elige su papel por `$prevNode.name` (pie del archivo).
//
// Reglas que protege este archivo:
//  BR-3  el modelo no recibe ni decide prioridad ni horas de SLA.
//  BR-9  ningún dato de contacto llega al modelo ni al correo: las entradas se arman con LISTA BLANCA de campos.
//  BR-10 el texto del usuario va dentro de un bloque delimitado y no puede cerrarlo.
//  BR-6  el folio se calcula solo al registrar.

const ROTULOS = ['Qué ocurre:', 'Dónde:', 'Desde cuándo:', 'Impacto:', 'Ya intentó:'];
const MAX_RESUMEN = 100;
const MAX_DESCRIPCION = 1000;
const MAX_FOLIO = 999999;
const POLITICA_CAPA1 = 'capa1-regla-de-modo';
const ZONA = 'America/Mexico_City';

const COLUMNAS_TICKET = [
  'folio', 'empresa_id', 'mesa', 'tipo', 'resumen', 'descripcion', 'categoria', 'subcategoria', 'impacto', 'urgencia',
  'prioridad', 'sla_horas', 'fecha_limite_sla', 'nota_sla', 'estado', 'canal', 'id_hilo', 'id_mensaje', 'contacto_solicitante',
  'modo_registro', 'politica_aplicada', 'aprobador', 'aprobado_en', 'recibido_en', 'registrado_en', 'reasignaciones',
];

const texto = (v) => (v === null || v === undefined ? '' : String(v));
const limpio = (v) => texto(v).replace(/\s+/g, ' ').trim();
function recortar(v, max) {
  const s = limpio(v);
  return s.length <= max ? s : s.slice(0, Math.max(0, max - 1)).trimEnd() + '…';
}
const sinFlechas = (v) => texto(v).replace(/[<>]/g, ' ');
const sinCorreos = (v) => texto(v).replace(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g, '[CORREO]');

// ---------------------------------------------------------------- Verificar formato (NFR-37, anexo G.2)
// `intento` es 1 (primera salida del Redactor) o 2 (tras el reintento con motivos). En el intento 2 inválido se usa la plantilla.
function verificarFormato(salida, intento) {
  const motivos = [];
  const n = Number(intento) || 1;
  const o = salida && typeof salida === 'object' && !Array.isArray(salida) ? salida : null;
  if (!o) {
    motivos.push('La salida debe ser un objeto con resumen y descripcion.');
  } else {
    const r = o.resumen;
    if (typeof r !== 'string' || r.trim() === '') {
      motivos.push('Falta el resumen.');
    } else {
      if (r.length > MAX_RESUMEN) motivos.push('El resumen supera ' + MAX_RESUMEN + ' caracteres (' + r.length + ').');
      if (!/^\[[^\]\n]+\]\s/.test(r)) motivos.push('El resumen debe empezar con [Categoría].');
      else if (!/ — \S/.test(r)) motivos.push('El resumen debe tener la forma «[Categoría] Qué ocurre — dónde».');
    }
    const d = o.descripcion;
    if (typeof d !== 'string' || d.trim() === '') {
      motivos.push('Falta la descripción.');
    } else {
      if (d.length > MAX_DESCRIPCION) motivos.push('La descripción supera ' + MAX_DESCRIPCION + ' caracteres (' + d.length + ').');
      const lineas = d.split(/\r?\n/);
      while (lineas.length && lineas[lineas.length - 1].trim() === '') lineas.pop();
      if (lineas.length !== ROTULOS.length) motivos.push('La descripción debe tener 5 líneas rotuladas (tiene ' + lineas.length + ').');
      for (let i = 0; i < Math.min(lineas.length, ROTULOS.length); i++) {
        const l = lineas[i];
        if (!l.startsWith(ROTULOS[i])) {
          motivos.push('La línea ' + (i + 1) + ' debe empezar con «' + ROTULOS[i] + '».');
        } else if (l.slice(ROTULOS[i].length).trim() === '') {
          motivos.push('La línea «' + ROTULOS[i] + '» debe tener contenido o decir "No indicado".');
        }
      }
    }
  }
  const valido = motivos.length === 0;
  return { valido, motivos, usar_plantilla: !valido && n >= 2 };
}

// Borrador sin modelo. No inventa datos: lo que falta dice "No indicado". Siempre cumple `verificarFormato`.
function plantillaBorrador({ categoria, subcategoria, campos, impacto, urgencia }) {
  const c = campos && typeof campos === 'object' ? campos : {};
  const dato = (v) => limpio(v) || 'No indicado';
  const cat = recortar(categoria, 30) || 'Sin categoría';
  const que = recortar(c.sintoma || subcategoria, 180) || 'No indicado';
  const donde = recortar(c.ubicacion || c.impresora_o_ubicacion, 180) || 'No indicado';
  // Resumen: "[Cat] qué — dónde" en ≤ 100 caracteres; el espacio que queda se reparte entre "qué" y "dónde".
  const fijo = ('[' + cat + '] ' + ' — ').length;
  const libre = Math.max(2, MAX_RESUMEN - fijo);
  const mitad = Math.floor(libre / 2);
  let q = recortar(que, que.length + donde.length <= libre ? libre : Math.max(1, libre - Math.min(donde.length, mitad)));
  let d = recortar(donde, Math.max(1, libre - q.length));
  let resumen = '[' + cat + '] ' + q + ' — ' + d;
  if (resumen.length > MAX_RESUMEN) { q = q.slice(0, 1); d = d.slice(0, 1); resumen = '[' + cat + '] ' + q + ' — ' + d; }
  const descripcion = [
    'Qué ocurre: ' + que,
    'Dónde: ' + donde,
    'Desde cuándo: ' + recortar(dato(c.desde_cuando), 180),
    'Impacto: ' + dato(impacto) + ', urgencia ' + dato(urgencia),
    'Ya intentó: ' + recortar(dato(c.ya_intento), 180),
  ].join('\n');
  return { resumen, descripcion, origen: 'plantilla' };
}

// ---------------------------------------------------------------- Entrada del Redactor (BR-3, BR-9, BR-10)
// Lista blanca: solo texto enmascarado y campos ya extraídos. Sin contacto, sin prioridad, sin SLA.
function armarEntradaRedactor(base, motivos) {
  const b = base || {};
  const conv = b.conversacion || {};
  let hist = [];
  try { hist = JSON.parse(conv.historial || '[]'); } catch (e) { hist = []; }
  const turnos = (Array.isArray(hist) ? hist : [])
    .filter((p) => p && (p.pregunta || p.respuesta))
    .map((p) => (p.pregunta ? 'Pregunta: ' + p.pregunta + '\n' : '') + (p.respuesta ? 'Respuesta: ' + p.respuesta : ''))
    .join('\n');
  const campos = b.campos && typeof b.campos === 'object' ? b.campos : {};
  const lineasCampos = Object.keys(campos)
    .filter((k) => limpio(campos[k]) !== '')
    .map((k) => '- ' + k + ': ' + limpio(campos[k]));
  const partes = [
    'Redacta el borrador del ticket con estos datos.',
    '<mensaje_usuario>',
    sinCorreos(sinFlechas(conv.texto_original)) + (turnos ? '\n' + sinCorreos(sinFlechas(turnos)) : ''),
    '</mensaje_usuario>',
    'Categoría: ' + sinFlechas(b.categoria_final),
    'Campos extraídos:',
    lineasCampos.length ? sinCorreos(sinFlechas(lineasCampos.join('\n'))) : '- (ninguno)',
    'Impacto: ' + texto(b.impacto),
    'Urgencia: ' + texto(b.urgencia),
  ];
  const m = Array.isArray(motivos) ? motivos.filter(Boolean) : [];
  if (m.length) partes.push('Corrige el borrador anterior. Motivos: ' + m.join(' '));
  return { entrada: partes.join('\n') };
}

// <plantilla-correo>
// Esqueleto único de los correos a humanos. HTML en UNA línea con estilos inline: n8n inserta `message` SIN escapar dentro de
// un <p style="white-space:pre-line">, así que un salto de línea sería visible y todo valor externo se escapa aquí (BR-10).
// Paleta de TicketGuía AI, tema grayscale (design-system/tokens/tokens.css). Sin datos de contacto ni mensajes del sistema (BR-9).
const URL_CHAT_ARIADNA = 'http://localhost:5678/webhook/ariadna/chat'; // ANDAMIO de prototipo: sustituir por la URL pública del chat
const PIE_CORREO = 'Ariadna · Mesa de ayuda de TI · Mensaje automático (prototipo)';

function enlaceChat(idHilo) {
  const id = String(idHilo === null || idHilo === undefined ? '' : idHilo).replace(/[^\w.-]/g, '');
  return URL_CHAT_ARIADNA + (id ? '?hilo=' + id : '');
}

function fechaCorreo(valor) {
  if (valor === null || valor === undefined || valor === '') return '';
  const d = new Date(valor);
  if (Number.isNaN(d.getTime())) return String(valor);
  try {
    return d.toLocaleString('es-MX', { timeZone: 'America/Mexico_City', day: 'numeric', month: 'long', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false });
  } catch (e) {
    return String(valor);
  }
}

// nivel: { texto, tono } con tono = error | warning | info | success | neutral. filas: [[etiqueta, valor | [líneas]]]. ctas: [{ texto, url }].
function plantillaCorreo({ referencia, nivel, descripcion, filas, ctas, pie }) {
  const F = 'font-family:Arial,Helvetica,sans-serif;';
  const INK = '#18181b', MUTED = '#55555f', HAIRLINE = '#e4e4e7', CONTAINER = '#ebebed', ACCENT = '#1c1c21', ON_ACCENT = '#ffffff';
  const ESTADO = { error: ['#b42318', '#fdecea'], warning: ['#8a5300', '#fff4db'], info: ['#1d5aa6', '#eaf2fc'], success: ['#1c7341', '#e9f6ee'], neutral: ['#4e4e58', '#efeff1'] };
  const lim = (s) => String(s === null || s === undefined ? '' : s).replace(/\s+/g, ' ').trim();
  const esc = (s) => lim(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  const sp = (px) => '<div style="height:' + px + 'px;line-height:' + px + 'px;font-size:0;">&nbsp;</div>';
  const regla = sp(24) + '<div style="height:1px;line-height:1px;font-size:0;background:' + HAIRLINE + ';">&nbsp;</div>' + sp(24);

  const tono = nivel && ESTADO[nivel.tono] ? ESTADO[nivel.tono] : ESTADO.neutral;
  const pastilla = nivel && lim(nivel.texto)
    ? '<td align="right" style="' + F + 'vertical-align:middle;white-space:nowrap;padding-left:12px;"><span style="display:inline-block;background:' + tono[1] + ';color:' + tono[0] + ';font-size:12px;font-weight:700;padding:5px 12px;border-radius:999px;">' + esc(nivel.texto) + '</span></td>'
    : '';
  const cabecera = '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;text-align:left;"><tr>'
    + '<td style="' + F + 'font-size:17px;line-height:1.35;font-weight:700;color:' + INK + ';vertical-align:middle;">' + esc(referencia) + '</td>' + pastilla + '</tr></table>';

  const botones = (Array.isArray(ctas) ? ctas : [])
    .filter((c) => c && /^https?:\/\//i.test(lim(c.url)) && lim(c.texto))
    .map((c) => '<a href="' + esc(c.url) + '" style="display:inline-block;text-decoration:none;background:' + ACCENT + ';color:' + ON_ACCENT + ';' + F + 'font-size:14px;font-weight:700;padding:13px 26px;border-radius:6px;margin:0 8px 0 0;">' + esc(c.texto) + '</a>')
    .join('');

  const desc = '<div style="' + F + 'text-align:left;font-size:14px;line-height:1.6;color:' + INK + ';">' + esc(descripcion) + '</div>';

  // Varias líneas: un <div> por línea. Un <br> no sobrevive al envío (llega como salto de texto y el <td> lo colapsa).
  const valor = (v) => (Array.isArray(v) ? v.map(esc).filter(Boolean).map((l) => '<div style="margin:0 0 4px 0;">' + l + '</div>').join('') : esc(v));
  const lineas = (Array.isArray(filas) ? filas : []).filter((f) => Array.isArray(f) && valor(f[1]) !== '');
  const tabla = '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;text-align:left;">'
    + lineas.map(([k, v], i) => '<tr><td style="' + F + 'width:34%;font-size:13px;color:' + MUTED + ';padding:13px 12px 13px 0;' + (i ? 'border-top:1px solid ' + HAIRLINE + ';' : '') + 'vertical-align:top;">' + esc(k) + '</td><td style="' + F + 'font-size:14px;line-height:1.45;color:' + INK + ';padding:13px 0;' + (i ? 'border-top:1px solid ' + HAIRLINE + ';' : '') + 'vertical-align:top;">' + valor(v) + '</td></tr>').join('')
    + '</table>';

  const piePanel = '<div style="' + F + 'text-align:left;font-size:12px;line-height:1.6;color:' + MUTED + ';background:' + CONTAINER + ';padding:14px 16px;border-radius:6px;">' + esc(pie === undefined ? PIE_CORREO : pie) + '</div>';

  return cabecera
    + (botones ? regla + '<div style="text-align:left;">' + botones + '</div>' : '')
    + regla + desc
    + (lineas.length ? regla + tabla : '')
    + sp(24) + piePanel;
}
// </plantilla-correo>

// ---------------------------------------------------------------- Correo de aprobación (anexo 2.2 del extracto v0.8)
// `cuerpo` es la versión en texto plano (anexo 2.2); el correo que se envía usa `cuerpo_html` (esqueleto `plantillaCorreo`).
function armarCorreo(ctx) {
  const c = ctx || {};
  const vence = texto(c.fecha_limite_texto || c.fecha_limite);
  const asunto = '[Ariadna] Aprobar ticket ' + texto(c.empresa_id) + '-' + texto(c.mesa) + ' · Prioridad ' + texto(c.prioridad) + ' · vence ' + vence;
  const nota = limpio(c.nota_sla);
  const lineas = [
    'Hola, equipo de ' + texto(c.mesa_nombre) + ':',
    '',
    'Ariadna preparó este ticket a partir de un mensaje recibido por ' + texto(c.canal) + '.',
    'Revísalo y elige una opción. No se registra nada hasta que apruebes.',
    '',
    'Resumen:    ' + texto(c.resumen),
    'Categoría:  ' + texto(c.categoria_final),
    'Impacto:    ' + texto(c.impacto) + ' · Urgencia: ' + texto(c.urgencia) + '  →  Prioridad ' + texto(c.prioridad),
    'SLA:        ' + texto(c.sla_horas) + ' h hábiles · vence ' + vence + (nota ? ' · ' + nota : ''),
    '',
    'Descripción:',
    texto(c.descripcion),
    '',
    'Qué pasa con cada opción',
    '  Aprobar:  se registra con folio y se avisa al solicitante.',
    '  Rechazar: no se registra y se avisa al solicitante.',
    '  Sin respuesta en 24 h: el borrador expira, no se registra y se avisa al solicitante.',
    '',
  ];
  if (c.origen === 'plantilla') lineas.push('Borrador por plantilla: el Redactor no cumplió G.2', '');
  lineas.push(
    'Hilo: ' + texto(c.id_hilo) + ' · Recibido: ' + texto(c.recibido_en),
    'Los datos personales están enmascarados. Ariadna propone la categoría, el impacto',
    'y la urgencia; la prioridad y la fecha límite salen de la matriz y el calendario de la mesa.',
  );
  const cuerpo = lineas.join('\n');
  const prio = limpio(c.prioridad).toLowerCase();
  const tono = /cr[ií]tic|^p1$/.test(prio) ? 'error' : /alta|^p2$/.test(prio) ? 'warning' : /media|^p3$/.test(prio) ? 'info' : 'neutral';
  const cuerpo_html = plantillaCorreo({
    referencia: 'Solicitud ' + texto(c.id_hilo) + ' · ' + texto(c.empresa_id) + '-' + texto(c.mesa),
    nivel: { texto: 'Prioridad ' + texto(c.prioridad), tono },
    descripcion: 'Ariadna preparó este ticket a partir de un mensaje recibido por ' + texto(c.canal) + '. Revísalo y elige Aprobar o Rechazar al final de este correo. No se registra nada hasta que apruebes; sin respuesta en 24 h el borrador expira y no se registra.',
    filas: [
      ['Vence', vence + (nota ? ' · ' + nota : '')],
      ['Recibido', fechaCorreo(c.recibido_en)],
      ['Resumen', c.resumen],
      ['Categoría', c.categoria_final],
      ['Impacto · Urgencia', texto(c.impacto) + ' · ' + texto(c.urgencia)],
      ['SLA', texto(c.sla_horas) + ' h hábiles'],
      ['Descripción', texto(c.descripcion).split('\n')],
      ['Borrador', c.origen === 'plantilla' ? 'Generado con plantilla: el Redactor no cumplió el formato' : ''],
    ],
    ctas: [{ texto: 'Abrir conversación', url: enlaceChat(c.id_hilo) }],
  });
  return { asunto, cuerpo, cuerpo_html };
}

// ---------------------------------------------------------------- Decisión del agente
// Solo `approved === true` aprueba. Cualquier otra forma (incluida la del vencimiento del plazo) es "expirado": nunca se aprueba por omisión.
function interpretarDecision(json) {
  const o = json && typeof json === 'object' && !Array.isArray(json) ? json : {};
  const anidado = o.data && typeof o.data === 'object' ? o.data.approved : undefined;
  const a = anidado !== undefined ? anidado : o.approved;
  if (a === true) return 'aprobado';
  if (a === false) return 'rechazado';
  return 'expirado';
}

// ---------------------------------------------------------------- Folio (BR-6, FR-23)
// `fila`: la fila de `folios` para empresa+mesa+año, o {} / null si la tabla no tiene esa fila (Leer folio con alwaysOutputData).
function calcularFolio({ DateTime, fila, ahora, empresa, mesa }) {
  const dt = DateTime.fromISO(texto(ahora), { setZone: true });
  if (!dt.isValid) throw new Error('ahora inválido: ' + ahora);
  const anio = dt.setZone(ZONA).year;
  const existe = !!fila && typeof fila === 'object' && Object.keys(fila).length > 0;
  let ultimo = 0;
  if (existe) {
    // `Leer folio` filtra por el año de su propio reloj; si cruzó la medianoche del 31-dic, la fila es de otro año: no se reutiliza.
    if (fila.anio !== undefined && String(fila.anio) !== String(anio)) throw new Error('La fila de folios es del año ' + fila.anio + ' y el folio es del año ' + anio);
    const v = typeof fila.ultimo_consecutivo === 'number' ? String(fila.ultimo_consecutivo) : fila.ultimo_consecutivo;
    if (typeof v !== 'string' || !/^\d+$/.test(v)) throw new Error('ultimo_consecutivo no es un entero válido: ' + JSON.stringify(fila.ultimo_consecutivo));
    ultimo = Number(v);
  }
  const consecutivo = ultimo + 1;
  if (consecutivo > MAX_FOLIO) throw new Error('Folio fuera de rango: el máximo es ' + MAX_FOLIO + ' por año y mesa');
  return {
    folio: empresa + '-' + mesa + '-' + anio + '-' + String(consecutivo).padStart(6, '0'),
    anio: String(anio),
    consecutivo,
    existe,
    fila: { empresa_id: empresa, mesa, anio: String(anio), ultimo_consecutivo: String(consecutivo) },
  };
}

// ---------------------------------------------------------------- Fila de `tickets_remedy` (anexo G.1)
// Todo texto (las Data tables solo tienen columnas string). El contacto entra AQUÍ y solo aquí (FR-19).
// `aprobador` es un identificador fijo: nunca se persiste lo que devuelva el nodo de Gmail (E-6).
function filaTicket(ctx) {
  const c = ctx || {};
  const b = c.base || {};
  const d = c.borrador || {};
  if (!limpio(c.folio)) throw new Error('No se puede registrar un ticket sin folio');
  const cf = texto(b.categoria_final);
  const corte = cf.indexOf(' / ');
  const categoria = corte >= 0 ? cf.slice(0, corte) : cf;
  const subcategoria = corte >= 0 ? cf.slice(corte + 3) : '';
  const mesa = texto(b.mesa);
  const valores = {
    folio: c.folio, empresa_id: c.empresa_id, mesa, tipo: c.tipo, resumen: d.resumen, descripcion: d.descripcion,
    categoria, subcategoria, impacto: b.impacto, urgencia: b.urgencia, prioridad: b.prioridad, sla_horas: b.sla_horas,
    fecha_limite_sla: b.fecha_limite, nota_sla: b.nota_sla, estado: 'Nuevo', canal: c.canal, id_hilo: c.id_hilo,
    id_mensaje: c.id_mensaje, contacto_solicitante: c.contacto, modo_registro: 'aprobado', politica_aplicada: POLITICA_CAPA1,
    aprobador: 'agente ' + mesa + ' ' + texto(c.empresa_id), aprobado_en: c.aprobado_en, recibido_en: c.recibido_en,
    registrado_en: c.registrado_en, reasignaciones: '0',
  };
  const fila = {};
  for (const k of COLUMNAS_TICKET) fila[k] = texto(valores[k]);
  return fila;
}

// ---------------------------------------------------------------- Mensaje final al usuario (§2.3 del extracto v0.8)
// Un solo nodo, un solo lugar para los textos nuevos. Devuelve la forma que espera `Resultado` (D-25, D-26).
function mensajeDecision(decision, ctx) {
  const c = ctx || {};
  const b = c.base || {};
  const registrado_en = c.registrado_en || c.ahora;
  const fecha = texto(b.fecha_limite_texto || b.fecha_limite);
  const ESTADOS = {
    aprobado: { estado: 'registrado', motivo: '' },
    rechazado: { estado: 'rechazado', motivo: 'rechazado por el agente' },
    expirado: { estado: 'expirado', motivo: 'sin respuesta en plazo' },
  };
  if (!Object.prototype.hasOwnProperty.call(ESTADOS, decision)) throw new Error('Decisión desconocida: ' + decision);
  let mensaje;
  if (decision === 'aprobado') {
    if (!limpio(c.folio)) throw new Error('El mensaje de aprobado necesita el folio');
    mensaje = 'Listo, registré tu solicitud. Folio: ' + c.folio + '. Prioridad: ' + texto(b.prioridad) + '. Fecha límite de atención: ' + fecha + '. Un agente de TI la atenderá.';
  } else if (decision === 'rechazado') {
    mensaje = 'Un agente de TI revisó tu solicitud y no la registró. Si falta algo, envía una nueva solicitud con más detalle y la reviso de nuevo.';
  } else {
    mensaje = 'Tu solicitud sigue en revisión y todavía no tiene folio. Si es urgente, comunícate directamente con la mesa de TI.';
  }
  const salida = {
    ...b, accion: 'responder', cerrar: true, ruta_medicion: 'completo', mensaje,
    modo_registro: decision, decision_aprobacion: decision, estado_solicitud: ESTADOS[decision].estado, motivo: ESTADOS[decision].motivo,
    registrado_en,
  };
  delete salida.contacto; // el contacto no viaja por la rama de respuesta ni de medición (BR-9)
  return salida;
}

// `tipo` del ticket según `tipo_default` del catálogo: subcategoría exacta; si no, la primera de la categoría; si no, vacío.
function tipoDefault(filas, categoria_final) {
  const cf = texto(categoria_final);
  const corte = cf.indexOf(' / ');
  const cat = corte >= 0 ? cf.slice(0, corte) : cf;
  const sub = corte >= 0 ? cf.slice(corte + 3) : '';
  const lista = Array.isArray(filas) ? filas.filter((f) => f && f.categoria === cat) : [];
  const fila = lista.find((f) => f.subcategoria === sub) || lista[0];
  return fila ? texto(fila.tipo_default) : '';
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = {
    ROTULOS, COLUMNAS_TICKET, POLITICA_CAPA1,
    verificarFormato, plantillaBorrador, armarEntradaRedactor, armarCorreo, interpretarDecision, calcularFolio, filaTicket, mensajeDecision, tipoDefault,
  };
}

// En n8n este MISMO archivo se pega byte a byte en varios nodos Code; cada uno distingue su papel por el nodo anterior (`$prevNode.name`).
// Dos nodos comparten predecesor (`¿Reintentar?`): se separan por la bandera `reintentar`, que el propio IF usa para enrutar.
//   `Armar entrada Redactor`      (viene de `¿Aprobar?` o de `¿Reintentar?` con reintentar=true)  => {entrada}
//   `Verificar formato`           (viene de `Redactor`)                                           => {valido, motivos, usar_plantilla, reintentar, intento, resumen, descripcion}
//   `Borrador`                    (viene de `¿Reintentar?` con reintentar=false)                  => {resumen, descripcion, origen, motivos}
//   `Armar correo de aprobación`  (viene de `Leer mesa de aprobación`)                            => {asunto, cuerpo, cuerpo_html}
//   `Decisión`                    (viene de `Aprobación`)                                         => {decision}
//   `Calcular folio`              (viene de `Leer folio`)                                         => {folio, existe, fila, ticket}
//   `Mensaje de decisión`         (viene de `Registrar` o de `¿Decisión?`)                        => forma de `Resultado`
if (typeof $input !== 'undefined') {
  const previo = typeof $prevNode !== 'undefined' && $prevNode ? $prevNode.name : undefined;
  const regla = () => $('Regla de modo').first().json;
  const contexto = () => $('Preparar contexto').first().json;
  const ahora = () => DateTime.now().setZone(ZONA).toISO({ suppressMilliseconds: true });
  const primero = () => { const i = $input.first(); return i && i.json ? i.json : {}; };
  const separar = (cf) => { const s = texto(cf); const k = s.indexOf(' / '); return k >= 0 ? [s.slice(0, k), s.slice(k + 3)] : [s, '']; };

  if (previo === '¿Aprobar?' || (previo === '¿Reintentar?' && primero().reintentar === true)) {
    const motivos = previo === '¿Reintentar?' ? primero().motivos : [];
    return [{ json: armarEntradaRedactor(regla(), motivos) }];
  }
  if (previo === 'Redactor') {
    const salida = primero().output;
    const intento = Number($runIndex) + 1;
    const r = verificarFormato(salida, intento);
    const o = salida && typeof salida === 'object' ? salida : {};
    return [{ json: { ...r, reintentar: !r.valido && !r.usar_plantilla, intento, resumen: texto(o.resumen), descripcion: texto(o.descripcion) } }];
  }
  if (previo === '¿Reintentar?') {
    const v = primero();
    if (v.valido === true) return [{ json: { resumen: v.resumen, descripcion: v.descripcion, origen: 'modelo', motivos: [] } }];
    const b = regla();
    const [categoria, subcategoria] = separar(b.categoria_final);
    const p = plantillaBorrador({ categoria, subcategoria, campos: b.campos, impacto: b.impacto, urgencia: b.urgencia });
    return [{ json: { resumen: p.resumen, descripcion: p.descripcion, origen: 'plantilla', motivos: Array.isArray(v.motivos) ? v.motivos : [] } }];
  }
  if (previo === 'Leer mesa de aprobación') {
    const b = regla();
    const c = contexto();
    const d = $('Borrador').first().json;
    const m = primero();
    if (!limpio(m.contacto)) throw new Error('La mesa ' + texto(b.mesa) + ' no tiene contacto de aprobación en `mesas`; no se envía el correo');
    return [{ json: armarCorreo({
      empresa_id: c.empresa_id, mesa: b.mesa, mesa_nombre: m.nombre, canal: c.canal, resumen: d.resumen, descripcion: d.descripcion,
      categoria_final: b.categoria_final, impacto: b.impacto, urgencia: b.urgencia, prioridad: b.prioridad, sla_horas: b.sla_horas,
      fecha_limite_texto: b.fecha_limite_texto, nota_sla: b.nota_sla, id_hilo: c.id_hilo, recibido_en: c.recibido_en, origen: d.origen,
    }) }];
  }
  if (previo === 'Aprobación') {
    const i = $input.all();
    return [{ json: { decision: interpretarDecision(i.length ? i[0].json : undefined) } }];
  }
  if (previo === 'Leer folio') {
    const b = regla();
    const c = contexto();
    const t = ahora();
    const f = calcularFolio({ DateTime, fila: primero(), ahora: t, empresa: c.empresa_id, mesa: b.mesa });
    const ticket = filaTicket({
      base: b, borrador: $('Borrador').first().json, folio: f.folio, tipo: tipoDefault($('Armar catálogo TI').first().json.catalogo_filas, b.categoria_final),
      empresa_id: c.empresa_id, canal: c.canal, id_hilo: c.id_hilo, id_mensaje: c.id_mensaje, recibido_en: c.recibido_en,
      aprobado_en: t, registrado_en: t, contacto: $('Guardian').first().json.contacto,
    });
    return [{ json: { ...f, ticket } }];
  }
  if (previo === 'Registrar' || previo === '¿Decisión?') {
    const b = regla();
    if (previo === 'Registrar') {
      const f = $('Calcular folio').first().json;
      return [{ json: mensajeDecision('aprobado', { base: b, folio: f.folio, ahora: ahora(), registrado_en: f.ticket.registrado_en }) }];
    }
    return [{ json: mensajeDecision($('Decisión').first().json.decision, { base: b, ahora: ahora() }) }];
  }
  throw new Error('Papel desconocido: nodo anterior = ' + previo);
}
