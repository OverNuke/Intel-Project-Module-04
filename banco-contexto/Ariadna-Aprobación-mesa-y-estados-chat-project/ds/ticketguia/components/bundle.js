/* @ds-bundle: {"format": 4, "namespace": "TicketGuia", "components": [{"name": "Button"}, {"name": "Tooltip"}, {"name": "StatusPill"}, {"name": "Chip"}, {"name": "SummaryTile"}, {"name": "RecordCard"}, {"name": "FolderCard"}, {"name": "Stepper"}, {"name": "FormField"}, {"name": "OptionTile"}, {"name": "CheckChip"}, {"name": "UploadZone"}, {"name": "SegmentedControl"}, {"name": "SummaryRail"}, {"name": "Island"}, {"name": "TrackerCards"}, {"name": "IncidentTable"}, {"name": "Bitacora"}, {"name": "ChatMessage"}]} */
(function () {
'use strict';
const App = { role: 'usuario', period: '7', screen: 'home', recordId: 'INC0001042' };
const railItems = () => [];
/* TicketGuía AI · prototype v1.2 · DATA (do not invent more) */
const D = {
  profiles: {
    usuario: { name: 'Ana Ruiz', first: 'Ana', initials: 'AR', sub: 'Esto es lo que tienes hoy.' },
    ti: { name: 'Luis Herrera', first: 'Luis', initials: 'LH', sub: 'Analista N1' },
    supervisor: { name: 'Sara Molina', first: 'Sara', initials: 'SM', sub: 'Supervisora' }
  },
  tilesU: [['Tickets abiertos', 3, 'ticket'], ['Necesitamos un dato de tu parte', 1, 'circle-alert'], ['Resueltos esta semana', 1, 'circle-check'], ['Mi equipo', 2, 'laptop']],
  tilesT: [['Abiertos', 24, 'inbox'], ['Asignados a mí', 6, 'user-check'], ['SLA por vencer', 3, 'clock-alert'], ['Sin asignar', 5, 'user-x']],
  openU: [
    { id: 'INC0001042', t: 'Impresora del piso 2', estado: 'En curso', when: 'Hoy 09:40' },
    { id: 'INC0001038', t: 'Acceso a carpeta compartida', estado: 'Pendiente', when: 'Ayer' },
    { id: 'INC0001056', t: 'No puedo conectarme por VPN', estado: 'Nuevo', when: 'Hoy 10:20' }
  ],
  closedU: [
    { id: 'INC0001027', t: 'Correo no sincroniza', estado: 'Resuelto', when: 'Hace 3 días' },
    { id: 'INC0001019', t: 'Cambio de monitor', estado: 'Resuelto', when: 'Hace 2 semanas' }
  ],
  catalog: [['Cuenta y acceso', 'key-round'], ['Equipo de cómputo', 'monitor'], ['Software', 'app-window'], ['Red e internet', 'wifi'], ['Impresión', 'printer'], ['Otra cosa', 'circle-ellipsis']],
  assets: [
    { n: 'Laptop Dell Latitude 5440', id: 'AT-20871', s: 'En uso', icon: 'laptop' },
    { n: 'Monitor Dell 24 pulgadas', id: 'AT-20912', s: 'En uso', icon: 'monitor' }
  ],
  incidents: [
    { id: 'INC0001053', t: 'Correo corporativo no envía mensajes', sol: 'Diana Cruz', p: 'Crítica', estado: 'Nuevo', asig: 'Sin asignar', sla: 'Vence en 45 min', slaMin: 45 },
    { id: 'INC0001051', t: 'VPN se desconecta cada 10 minutos', sol: 'Marco Salas', p: 'Alta', estado: 'Asignado', asig: 'Paola Nieto', sla: 'Vence en 2 h', slaMin: 120 },
    { id: 'INC0001056', t: 'No puedo conectarme por VPN', sol: 'Ana Ruiz', p: 'Media', estado: 'Nuevo', asig: 'Sin asignar', sla: 'Vence en 6 h', slaMin: 360 },
    { id: 'INC0001049', t: 'Laptop no enciende tras actualización', sol: 'Rubén Ortega', p: 'Alta', estado: 'En curso', asig: 'Paola Nieto', sla: 'Vence en 3 h', slaMin: 180 },
    { id: 'INC0001042', t: 'Impresora del piso 2 no imprime', sol: 'Ana Ruiz', p: 'Media', estado: 'En curso', asig: 'Luis Herrera', sla: 'Vence en 5 h', slaMin: 300 },
    { id: 'INC0001046', t: 'Restablecer contraseña de SAP', sol: 'Elena Vargas', p: 'Baja', estado: 'Nuevo', asig: 'Sin asignar', sla: 'Vence en 1 d', slaMin: 1440 },
    { id: 'INC0001038', t: 'No puedo abrir carpeta compartida de Finanzas', sol: 'Ana Ruiz', p: 'Media', estado: 'Pendiente', asig: 'Luis Herrera', sla: 'En pausa', slaMin: null },
    { id: 'INC0001027', t: 'Correo no sincroniza en el celular', sol: 'Ana Ruiz', p: 'Media', estado: 'Resuelto', asig: 'Luis Herrera', sla: 'Cumplido', slaMin: null }
  ],
  tracker: {
    adopcion: { label: 'Adopción', value: 68, unit: ' %', delta: '+4 pts', dir: 'up', good: true, weeks: [52, 58, 61, 64, 66, 68] },
    calidad: { label: 'Calidad del proceso', value: 12, unit: ' %', sub: 'con corrección', delta: '−3 pts', dir: 'down', good: true, note: 'menos es mejor', weeks: [22, 19, 17, 15, 13, 12] },
    tiempo: { label: 'Tiempo ahorrado', value: 28, unit: ' min', sub: 'por ticket', delta: '+2 min', dir: 'up', good: true },
    satisf: { label: 'Satisfacción', value: 4.4, dec: 1, unit: ' de 5', delta: '+0.2', dir: 'up', good: true },
    ahorro: { label: 'Ahorro estimado', value: 4200, pre: '$', unit: ' MXN', formula: '60 tickets guiados × 28 min × $150/h' }
  }
};
const ESTADO = {
  'Nuevo': { tone: 'info', icon: 'inbox', u: 'Recibido', step: 1 },
  'Asignado': { tone: 'neutral', icon: 'user-check', u: 'Ya lo tiene un especialista', step: 2 },
  'En curso': { tone: 'info', icon: 'wrench', u: 'En revisión por TI', step: 3 },
  'Pendiente': { tone: 'warning', icon: 'circle-alert', u: 'Necesitamos un dato de tu parte', step: 3, pend: true },
  'Resuelto': { tone: 'success', icon: 'circle-check', u: 'Resuelto', step: 4 },
  'Cerrado': { tone: 'neutral', icon: 'archive', u: 'Cerrado', step: 5 }
};
const PRIOR = {
  'Crítica': { tone: 'error', icon: 'octagon-alert', rank: 4 },
  'Alta': { tone: 'warning', icon: 'chevrons-up', rank: 3 },
  'Media': { tone: 'info', icon: 'chevron-up', rank: 2 },
  'Baja': { tone: 'neutral', icon: 'chevron-down', rank: 1 }
};
const LIFE = {
  usuario: ['Recibido', 'Ya lo tiene un especialista', 'En revisión por TI', 'Resuelto', 'Cerrado'],
  ti: ['Nuevo', 'Asignado', 'En curso', 'Resuelto', 'Cerrado']
};
const FORM_STEPS = ['Qué pasa', 'Detalles', 'Adjuntos', 'Revisión', 'Enviado'];
const IMPACTO = [
  { v: 'Bajo', u: 'Solo me afecta a mí', icon: 'user' },
  { v: 'Medio', u: 'Afecta a varias personas', icon: 'users' },
  { v: 'Alto', u: 'Afecta a toda mi área', icon: 'building-2' }
];
const URGENCIA = [
  { v: 'Bajo', u: 'Puede esperar', icon: 'signal-low' },
  { v: 'Medio', u: 'Puedo trabajar con dificultad', icon: 'signal-medium' },
  { v: 'Alto', u: 'No puedo trabajar', icon: 'signal-high' }
];
/* ITIL matrix: Impacto × Urgencia → Prioridad (shown only as «Prioridad estimada» in review and TI) */
const MATRIX = { 'Alto|Alto': 'Crítica', 'Alto|Medio': 'Alta', 'Medio|Alto': 'Alta', 'Alto|Bajo': 'Media', 'Medio|Medio': 'Media', 'Bajo|Alto': 'Media', 'Medio|Bajo': 'Baja', 'Bajo|Medio': 'Baja', 'Bajo|Bajo': 'Baja' };
const SCRIPT = {
  open: {
    new: (p) => `Hola, ${p.first}. Cuéntame qué está pasando y te ayudo a preparar tu solicitud.`,
    ticket: (id) => `Veo el ticket ${id}. ¿Qué necesitas saber o agregar?`,
    catalog: (s) => `Elegiste «${s}». ¿Qué está pasando?`
  },
  t1: 'Gracias por contármelo. Para ayudarte más rápido, ¿desde cuándo te pasa?',
  t1opts: [['Desde hoy', 'hoy'], ['Desde ayer', 'ayer'], ['Hace varios días', 'hace varios días']],
  t2: '¿Te aparece algún mensaje en pantalla?',
  t2opts: ['Sí, te lo describo', 'No aparece nada'],
  group: 'Soporte de cuentas y accesos',
  missing: 'impacto, urgencia y una captura del mensaje (opcional)'
};

/* ---------- helpers ---------- */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const ic = (n, size = 20, cls = '') => `<svg class="icon${size === 16 ? ' icon-16' : size === 24 ? ' icon-24' : ''}${cls ? ' ' + cls : ''}" aria-hidden="true" focusable="false"><use href="#i-${n}"></use></svg>`;
const tok = (name) => getComputedStyle(document.documentElement).getPropertyValue('--' + name).trim();
const ms = (name) => { const v = tok(name); return v.endsWith('ms') ? parseFloat(v) : parseFloat(v) * 1000; };
const reduced = () => ms('duration-chat') <= ms('duration-reduced');
const fmt = new Intl.NumberFormat('es-MX');

const pill = (text, tone, icon) => `<span class="pill tone-${tone}">${icon ? ic(icon, 16) : ''}${esc(text)}</span>`;
const estadoPill = (estado, role) => { const e = ESTADO[estado]; return pill(role === 'usuario' ? e.u : estado, e.tone, e.icon); };
const prioPill = (p, prefix = '') => pill(prefix + p, PRIOR[p].tone, PRIOR[p].icon);
const slaTone = (min) => (min == null ? 'muted' : min < 60 ? 'error' : min < 240 ? 'warning' : 'muted');
const slaPill = (text, min) => { const t = slaTone(min); return `<span class="pill tone-${t} sla">${ic('clock', 16)}${esc(text)}${t !== 'muted' ? `<span class="sr"> (${t === 'error' ? 'urgente' : 'atención'})</span>` : ''}</span>`; };
const btn = (label, { kind = 'primary', icon, attrs = '' } = {}) => `<button type="button" class="btn btn-${kind}" ${attrs}>${icon ? ic(icon) : ''}${esc(label)}</button>`;
const iconBtn = (icon, label, attrs = '', tip = '') => `<button type="button" class="icon-btn" aria-label="${esc(label)}" data-tooltip="${esc(label)}" ${tip ? `data-tip="${tip}"` : ''} ${attrs}>${ic(icon)}</button>`;
const helpBtn = (id, tip = '') => iconBtn('circle-help', `Ayuda del asistente con ${id}`, `data-chat-trigger="ticket" data-ticket="${id}"`, tip);
const moreMenu = (id, tip = 'end') => `<span class="menu-wrap"><button type="button" class="icon-btn" aria-label="Más acciones de ${id}" data-tooltip="Más acciones" data-tip="${tip}" aria-haspopup="menu" aria-expanded="false" data-action="menu">${ic('ellipsis')}</button><span class="menu" role="menu" hidden><button type="button" role="menuitem" class="menu-item" data-action="open-record" data-ticket="${id}">${ic('ticket', 16)}Ver detalle</button></span></span>`;
const counter = (value, { pre = '', unit = '', dec = 0 } = {}) => `<span data-count="${value}" data-dec="${dec}" data-pre="${esc(pre)}" data-unit="${esc(unit)}">${esc(pre)}${dec ? value.toFixed(dec) : fmt.format(value)}${esc(unit)}</span>`;

/* ---------- stepper (one component, three layouts) ---------- */
function stepper({ labels, current, pend = false, layout = 'full', role = 'usuario', label = 'Etapas', slaText = null, slaMin = null, id = '' }) {
  const stateWord = (i) => (i < current ? 'Completado' : i === current ? 'Paso actual' : 'Por venir');
  const pendText = role === 'usuario' ? 'Necesitamos un dato de tu parte' : 'Pendiente';
  const nodeSize = layout === 'compact' ? 16 : 20;
  const items = labels.map((l, k) => {
    const i = k + 1;
    const cls = i < current ? 'is-done' : i === current ? 'is-current' : 'is-upcoming';
    const before = i === current - 1 ? ' is-before-current' : '';
    const icon = i < current ? 'circle-check' : i === current ? 'circle-dot' : 'circle';
    const flag = pend && i === current ? `<span class="step-flag">${ic('triangle-alert', 16)}</span>` : '';
    const curAttr = i === current ? ' aria-current="step"' : '';
    if (layout === 'compact') {
      return `<li class="step ${cls}${before}"${curAttr}><span class="step-node">${ic(icon, nodeSize)}${flag}</span><span class="sr">${i}. ${esc(l)}: ${stateWord(i)}${pend && i === current ? ', ' + pendText : ''}</span></li>`;
    }
    const note = pend && i === current ? `<span class="step-note tone-warning">${ic('triangle-alert', 16)}${pendText}</span>` : '';
    const sla = slaText && i === current ? `<span class="step-note tone-${slaTone(slaMin)}">${ic('clock', 16)}${esc(slaText)}</span>` : '';
    return `<li class="step ${cls}${before}"${curAttr}><span class="step-node">${ic(icon, nodeSize)}${flag}</span><span class="step-text"><span class="step-label"><span class="step-num">${i}</span> ${esc(l)}</span><span class="step-state">${stateWord(i)}</span>${note}${sla}</span></li>`;
  }).join('');
  return `<ol class="stepper stepper--${layout}" aria-label="${esc(label)}" ${id ? `id="${id}"` : ''}>${items}</ol>`;
}
function compactSummary(estado, role) {
  const e = ESTADO[estado];
  return `<span class="t-meta">Paso ${e.step} de 5</span>`;
}

/* ---------- components ---------- */
const tile = ([label, n, icon]) => `<div class="card tile"><span class="tile-label">${esc(label)}</span>${ic(icon)}<span class="t-metric">${counter(n)}</span></div>`;

function recordCard(t, role = 'usuario') {
  const e = ESTADO[t.estado];
  return `<article class="card rcard" aria-labelledby="rc-${t.id}">
    <div class="rcard-top"><span class="t-id">${t.id}</span>${helpBtn(t.id)}${moreMenu(t.id)}</div>
    <button type="button" class="rcard-title" id="rc-${t.id}" data-action="open-record" data-ticket="${t.id}">${esc(t.t)}</button>
    ${stepper({ labels: LIFE[role], current: e.step, pend: !!e.pend, layout: 'compact', role, label: 'Etapa de ' + t.id })}
    <div class="rcard-foot">${estadoPill(t.estado, role)}<span class="t-meta">${compactSummary(t.estado, role)} · ${esc(t.when)}</span></div>
  </article>`;
}

const folderCard = ([name, icon]) => `<button type="button" class="folder" data-chat-trigger="catalog" data-service="${esc(name)}" aria-label="${esc(name)}: abrir con el asistente"><span class="folder-art">${ic(icon)}</span><span class="folder-tab">${esc(name)}</span><span class="folder-body"><span class="t-meta">Abrir con el asistente</span></span></button>`;

const equipoFolder = () => `<div class="folder" role="group" aria-labelledby="eq-title"><span class="folder-art">${ic('laptop')}</span><span class="folder-tab" id="eq-title">Mi equipo</span><span class="folder-body"><span class="t-meta">${D.assets.length} equipos</span>
  <ul class="stack">${D.assets.map((a) => `<li class="row">${ic(a.icon, 16)}<span>${esc(a.n)}</span><span class="t-id muted">${a.id}</span><span class="chip">${esc(a.s)}</span></li>`).join('')}</ul></span></div>`;

const secHead = (title, n, id, extra = '') => `<div class="sec-head"><div class="sec-head-l"><h2 class="t-section" id="${id}">${esc(title)}</h2>${extra}</div>${n != null ? `<button type="button" class="link" aria-disabled="true" data-tooltip="Próxima etapa del prototipo" data-tip="end">Ver todos (${n})</button>` : ''}</div>`;

const greet = (role) => {
  const p = D.profiles[role];
  return `<div class="greet"><div class="greet-text"><h1 class="t-greeting">Hola, ${esc(p.first)}</h1><p class="t-meta">${esc(p.sub)}</p></div>${btn('Nuevo ticket', { icon: 'plus', attrs: 'data-chat-trigger="new" id="btn-new"' })}</div>`;
};

/* ---------- shell views ---------- */
function viewUsuario() {
  return `${greet('usuario')}
  <section class="section" data-island="tiles" data-island-label="Resumen de hoy" data-island-icon="gauge" aria-label="Resumen de hoy"><div class="grid-4">${D.tilesU.map(tile).join('')}</div></section>
  <section class="section" id="sec-tickets" data-island="open" data-island-label="Mis tickets abiertos" data-island-icon="ticket" aria-labelledby="h-open">${secHead('Mis tickets abiertos', D.openU.length, 'h-open')}<div class="grid-3">${D.openU.map((t) => recordCard(t)).join('')}</div></section>
  <hr class="divider">
  <section class="section" id="sec-catalogo" data-island="catalog" data-island-label="Catálogo de servicios" data-island-icon="layout-grid" aria-labelledby="h-cat">${secHead('Catálogo de servicios', D.catalog.length, 'h-cat')}<div class="grid-catalog">${D.catalog.map(folderCard).join('')}</div></section>
  <div class="grid-split">
    <section class="section" data-island="closed" data-island-label="Cerrados" data-island-icon="archive" aria-labelledby="h-closed">${secHead('Cerrados', D.closedU.length, 'h-closed')}
      <ul class="card list-rows">${D.closedU.map((t) => `<li><span class="t-id muted">${t.id}</span><button type="button" class="link grow" data-action="open-record" data-ticket="${t.id}">${esc(t.t)}</button>${estadoPill(t.estado, 'usuario')}<span class="t-meta">${esc(t.when)}</span></li>`).join('')}</ul></section>
    <section class="section" data-island="equipo" data-island-label="Mi equipo" data-island-icon="laptop" aria-label="Mi equipo">${equipoFolder()}</section>
  </div>`;
}

function incidentRows(list) {
  return list.map((r) => `<tr>
    <td><button type="button" class="id-link t-id" data-action="open-record" data-ticket="${r.id}">${r.id}</button></td>
    <td class="td-fill" title="${esc(r.t)}">${esc(r.t)}</td>
    <td>${esc(r.sol)}</td><td>${prioPill(r.p)}</td><td>${estadoPill(r.estado, 'ti')}</td>
    <td>${r.asig === 'Sin asignar' ? `<span class="row muted">${ic('user-x', 16)}Sin asignar</span>` : esc(r.asig)}</td>
    <td>${slaPill(r.sla, r.slaMin)}</td>
    <td class="td-actions"><span class="row">${helpBtn(r.id, 'end')}${moreMenu(r.id)}</span></td></tr>`).join('');
}
function viewTI() {
  const tabs = [['all', 'Todos'], ['mine', 'Asignados a mí'], ['none', 'Sin asignar']];
  return `${greet('ti')}
  <section class="section" data-island="tiles" data-island-label="Resumen de hoy" data-island-icon="gauge" aria-label="Resumen de hoy"><div class="grid-4">${D.tilesT.map(tile).join('')}</div></section>
  <section class="section" id="sec-incidentes" data-island="incidents" data-island-label="Incidentes" data-island-icon="ticket" aria-labelledby="h-inc">
    ${secHead('Incidentes', 24, 'h-inc', '<span class="chip">Datos de ejemplo: 8 de 24</span>')}
    <div class="tabs" role="tablist" aria-label="Filtrar incidentes">${tabs.map(([k, l], i) => `<button type="button" role="tab" class="tab" aria-selected="${i === 0}" aria-controls="inc-table" data-action="inc-filter" data-filter="${k}">${l}</button>`).join('')}</div>
    <div class="card table-wrap" id="inc-table" role="tabpanel"><table class="table"><caption class="sr">Incidentes, datos de ejemplo</caption>
      <thead><tr><th scope="col">ID</th><th scope="col">Resumen</th><th scope="col">Solicitante</th>
      <th scope="col" aria-sort="none"><button type="button" class="th-sort" data-action="sort" data-key="p">Prioridad${ic('arrow-up-down', 16)}</button></th>
      <th scope="col">Estado</th><th scope="col">Asignado a</th>
      <th scope="col" aria-sort="none"><button type="button" class="th-sort" data-action="sort" data-key="sla">SLA${ic('arrow-up-down', 16)}</button></th>
      <th scope="col"><span class="sr">Acciones</span></th></tr></thead>
      <tbody id="inc-body">${incidentRows(D.incidents)}</tbody></table></div>
  </section>`;
}

function barChart(m) {
  const n = m.weeks.length;
  return `<div class="bars" role="list" aria-label="${m.label} por semana">${m.weeks.map((v, i) => {
    const cur = i === n - 1;
    return `<div class="bar-col is-grow${cur ? ' is-current' : ''}" role="listitem" tabindex="0" aria-label="Semana ${i + 1}${cur ? ' (actual)' : ''}: ${v} %" data-tooltip="Semana ${i + 1}${cur ? ' · actual' : ''}: ${v} %"${i > 3 ? ' data-tip="end"' : ''}>${cur ? `<span class="bar-val">${v} %</span>` : ''}<span class="bar" style="--v:${v}"></span></div>`;
  }).join('')}</div><div class="bar-axis t-meta" aria-hidden="true">${m.weeks.map((_, i) => `<span>${i === n - 1 ? '<strong>S' + (i + 1) + ' · actual</strong>' : 'S' + (i + 1)}</span>`).join('')}</div>`;
}
function sparkline(vals, label) {
  const max = Math.max(...vals), min = Math.min(...vals), w = 120, h = 40, pad = 4;
  const pts = vals.map((v, i) => [pad + (i * (w - 2 * pad)) / (vals.length - 1), pad + ((max - v) * (h - 2 * pad)) / (max - min || 1)]);
  const last = pts[pts.length - 1];
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" role="img" aria-label="${esc(label)}"><polyline points="${pts.map((p) => p.join(',')).join(' ')}"></polyline><circle cx="${last[0]}" cy="${last[1]}" r="4"></circle></svg>`;
}
const delta = (m) => `<span class="delta tone-${m.good ? 'success' : 'error'}">${ic(m.dir === 'up' ? 'arrow-up' : 'arrow-down', 16)}${esc(m.delta)}<span>· ${m.good ? 'mejoró' : 'empeoró'}</span></span>`;
const miniCard = (m, extra = '') => `<div class="panel"><div class="panel-head"><h3 class="tile-label">${esc(m.label)}</h3><span class="t-meta">Datos de ejemplo</span></div>
  <div><span class="t-metric">${counter(m.value, { unit: m.unit, dec: m.dec || 0 })}</span>${m.sub ? `<span class="t-meta"> ${esc(m.sub)}</span>` : ''}</div>${delta(m)}${m.note ? `<span class="t-meta">${esc(m.note)}</span>` : ''}${extra}</div>`;

function trackerSection(period = '7') {
  const T = D.tracker;
  const head = `<div class="sec-head"><div class="sec-head-l"><h2 class="t-section" id="h-trk">Seguimiento del agente</h2><span class="chip">Datos de ejemplo</span></div>
    <div class="row"><div class="segmented" role="radiogroup" aria-label="Periodo">${[['7', '7 días'], ['30', '30 días']].map(([k, l]) => `<button type="button" role="radio" class="seg-btn" aria-checked="${period === k}" data-action="period" data-period="${k}">${l}</button>`).join('')}</div>
    <button type="button" class="icon-btn icon-btn--outline" aria-pressed="false" aria-label="Ver como tabla" data-tooltip="Ver como tabla" data-tip="end" data-action="as-table">${ic('table-2')}</button></div></div>`;
  if (period !== '7') {
    return `${head}<div class="container"><div class="empty">${ic('inbox', 24)}<p>Sin datos de ejemplo para 30 días.</p></div></div>`;
  }
  const table = `<table class="data-table" hidden id="trk-table"><caption class="t-label">Tendencia por semana (datos de ejemplo)</caption><thead><tr><th scope="col">Semana</th>${T.adopcion.weeks.map((_, i) => `<th scope="col">S${i + 1}</th>`).join('')}</tr></thead>
    <tbody><tr><th scope="row">Adopción (%)</th>${T.adopcion.weeks.map((v) => `<td>${v}</td>`).join('')}</tr><tr><th scope="row">Tickets con corrección (%)</th>${T.calidad.weeks.map((v) => `<td>${v}</td>`).join('')}</tr></tbody></table>`;
  return `${head}<div class="container tracker-grid" id="trk-grid">
    <div class="panel"><div class="panel-head"><div><h3 class="tile-label">${T.adopcion.label} por semana</h3><span class="t-metric">${counter(T.adopcion.value, { unit: ' %' })}</span></div>${delta(T.adopcion)}</div>
      <div id="trk-chart">${barChart(T.adopcion)}</div>${table}</div>
    <div class="inverted" role="group" aria-labelledby="h-ahorro"><h3 class="tile-label" id="h-ahorro">${T.ahorro.label}</h3><span class="t-metric">${counter(T.ahorro.value, { pre: '$', unit: ' MXN' })}</span><p class="t-meta">${esc(T.ahorro.formula)}</p><span class="chip chip--on-inverted">Datos de ejemplo</span></div>
    <div class="mini-row">${miniCard(T.calidad, sparkline(T.calidad.weeks, 'Tickets con corrección por semana: de 22 % a 12 %'))}${miniCard(T.tiempo)}${miniCard(T.satisf)}</div>
  </div>`;
}
function viewSupervisor() {
  return `${greet('supervisor')}<section class="section" id="sec-tracker" data-island="tracker" data-island-label="Seguimiento del agente" data-island-icon="chart-column" aria-labelledby="h-trk">${trackerSection(App.period)}</section>`;
}

/* ---------- record page (alternative 4b) ---------- */
function findTicket(id, role) {
  const u = [...D.openU, ...D.closedU].find((t) => t.id === id);
  const t = D.incidents.find((x) => x.id === id);
  if (role === 'usuario') return u ? { ...u, ti: t } : { id, t: t.t, estado: t.estado, when: '—', ti: t };
  return t ? { ...t, when: u ? u.when : null } : { id, t: u.t, sol: 'Ana Ruiz', p: null, estado: u.estado, asig: 'Sin datos de ejemplo', sla: null, slaMin: null, when: u.when };
}
function bitacora(r) {
  const e = ESTADO[r.estado]; const out = [];
  out.push({ type: 'Cambio de estado', icon: 'arrow-right-left', text: 'Registrado como Nuevo' });
  if (e.step >= 2 && r.asig && r.asig !== 'Sin asignar') out.push({ type: 'Asignación', icon: 'user-check', text: `Asignado a ${r.asig}` });
  if (e.step >= 3) out.push({ type: 'Cambio de estado', icon: 'arrow-right-left', text: 'En curso' });
  if (e.pend) out.push({ type: 'Cambio de estado', icon: 'arrow-right-left', text: 'Pendiente: en espera de un dato de la persona solicitante' });
  if (e.step >= 4) out.push({ type: 'Cambio de estado', icon: 'arrow-right-left', text: 'Resuelto' });
  return out.reverse();
}
function viewRecord(id, role) {
  const r = findTicket(id, role);
  const e = ESTADO[r.estado];
  const isTI = role !== 'usuario';
  const life = LIFE[isTI ? 'ti' : 'usuario'];
  const noData = '<span class="muted">Sin datos de ejemplo</span>';
  const third = isTI && r.sla
    ? `<div><span class="t-meta">Vence en</span><span class="row t-title tone-text tone-${slaTone(r.slaMin)}">${ic('clock')}${esc(r.sla.replace('Vence en ', ''))}</span><span class="t-meta">SLA del incidente</span></div>`
    : `<div><span class="t-meta">Última actualización</span><span class="t-strong">${esc(r.when || '—')}</span></div>`;
  const rows = isTI
    ? [['user', 'Solicitante', esc(r.sol)], ['chevrons-up', 'Prioridad', r.p ? prioPill(r.p) : noData], ['users', 'Impacto', noData], ['signal-medium', 'Urgencia', noData], ['user-check', 'Grupo asignado', noData], ['user-check', 'Asignado a', r.asig === 'Sin asignar' ? `<span class="row muted">${ic('user-x', 16)}Sin asignar</span>` : esc(r.asig)], ['laptop', 'Activo relacionado', noData], ['clock', 'SLA', r.sla ? slaPill(r.sla, r.slaMin) : noData]]
    : [['user', 'Solicitante', 'Ana Ruiz'], ['inbox', 'Estado', estadoPill(r.estado, 'usuario')], ['clock', 'Última actualización', esc(r.when)], ['laptop', 'Activo relacionado', noData]];
  const timeline = isTI
    ? `<div class="row-between"><h3 class="t-section">Bitácora</h3>${btn('Agregar nota', { kind: 'secondary', icon: 'plus', attrs: 'aria-disabled="true" data-tooltip="Próxima etapa del prototipo" data-tip="end"' })}</div>
       <p class="t-meta">Datos de ejemplo derivados del estado del ticket.</p>
       <div class="now-mark">Ahora</div>
       <ol class="timeline">${bitacora(r).map((b, i) => `<li class="tl-entry"><span class="tl-node">${ic(b.icon, 16)}</span><div class="tl-body"><div class="tl-meta"><span class="chip">${esc(b.type)}</span>${i === 0 && r.when ? `<span class="t-meta">${esc(r.when)}</span>` : ''}</div><p>${esc(b.text)}</p></div></li>`).join('')}</ol>`
    : `<h3 class="t-section">Línea de tiempo</h3>${stepper({ labels: life, current: e.step, pend: !!e.pend, layout: 'vertical', role: 'usuario', label: 'Línea de tiempo de ' + id })}`;
  return `<div class="crumb"><button type="button" class="btn btn-ghost" data-action="home">${ic('arrow-left')}${isTI ? 'Incidentes' : 'Mis tickets'}</button><span class="t-meta">/</span><span class="t-id">${id}</span></div>
  <section class="section" data-island="record" data-island-label="Ticket ${id}" data-island-icon="ticket" aria-labelledby="rec-title">
    <div class="card rec-head">
      <div class="stack"><div class="rec-title-row"><div><span class="t-id muted">${id}</span><h1 class="t-title" id="rec-title" tabindex="-1">${esc(r.t)}</h1></div><span class="row">${helpBtn(id, 'end')}</span></div>${isTI ? `<span class="t-meta">Solicitante: ${esc(r.sol)}</span>` : ''}</div>
      <div><span class="t-meta">Estado</span>${estadoPill(r.estado, role === 'usuario' ? 'usuario' : 'ti')}${isTI && r.p ? `<span class="t-meta">Prioridad</span>${prioPill(r.p)}` : ''}</div>
      ${third}
    </div>
    <div class="band">${stepper({ labels: life, current: e.step, pend: !!e.pend, layout: 'full', role: isTI ? 'ti' : 'usuario', label: 'Ciclo de vida de ' + id, slaText: isTI ? r.sla : null, slaMin: r.slaMin })}</div>
    <div class="rec-body">
      <div class="card spec">
        <div class="segmented" role="tablist" aria-label="Vista del ticket"><button type="button" role="tab" class="seg-btn" aria-selected="true" aria-controls="rec-p1" id="rec-t1" data-action="rec-tab" data-tab="1">Resumen</button><button type="button" role="tab" class="seg-btn" aria-selected="false" aria-controls="rec-p2" id="rec-t2" data-action="rec-tab" data-tab="2">Línea de tiempo</button></div>
        <div role="tabpanel" id="rec-p1" aria-labelledby="rec-t1" class="stack"><h3 class="t-section">Descripción</h3><p class="muted">Sin datos de ejemplo.</p>${e.pend && !isTI ? `<p class="row">${pill('Necesitamos un dato de tu parte', 'warning', 'circle-alert')}<span class="t-meta">Usa el ícono de ayuda para responder con el asistente.</span></p>` : ''}</div>
        <div role="tabpanel" id="rec-p2" aria-labelledby="rec-t2" class="stack" hidden>${timeline}</div>
      </div>
      <aside class="card spec" aria-label="Datos del ticket"><dl class="rail-rows">${rows.map(([i, k, v]) => `<div class="rail-row">${ic(i, 16)}<dt>${k}</dt><dd>${v}</dd></div>`).join('')}</dl></aside>
    </div>
  </section>`;
}

/* ---------- chat state (decisions 2, 3, 13) ---------- */
const ALLOWED_TRIGGERS = ['new', 'ticket', 'catalog'];

function fieldTag(by) {
  if (by === 'assistant') return `<span class="assist-tag">${ic('sparkles', 16)}Lo llenó el asistente</span>`;
  if (by === 'todo') return '<span class="todo-tag">Por completar</span>';
  return '';
}
function formPanel(ctx) {
  const p = D.profiles[App.role];
  const opt = (name, o) => `<button type="button" role="radio" aria-checked="false" class="opt-tile" data-action="opt" data-name="${name}" data-v="${o.v}">${ic(o.icon)}<span class="opt-name">${esc(o.u)} ${ic('circle-check', 16, 'opt-check')}</span><span class="opt-desc">${name === 'impacto' ? 'Impacto ' + o.v.toLowerCase() : 'Urgencia ' + ({ Bajo: 'baja', Medio: 'media', Alto: 'alta' })[o.v]}</span></button>`;
  return `<div class="row-between"><h2 class="t-section" id="form-title">Tu solicitud</h2><span class="t-meta">Todavía no se ha enviado nada.</span></div>
  <div class="band">${stepper({ labels: FORM_STEPS, current: 1, layout: 'full', label: 'Pasos de tu solicitud', id: 'form-stepper' })}</div>
  <div class="field"><div class="field-head"><label class="field-label" for="f-sol">Solicitante</label><span class="t-meta row">${ic('lock', 16)}Solo lectura</span></div><input class="input" id="f-sol" value="${esc(p.name)}" readonly></div>
  <div class="field" data-field="resumen"><div class="field-head"><label class="field-label" for="f-resumen">Resumen</label><span id="tag-resumen">${fieldTag('todo')}</span></div><div class="input-wrap">${ic('ticket')}<input class="input" id="f-resumen" aria-describedby="tag-resumen" placeholder="En una línea, ¿qué pasa?" data-input="resumen"></div></div>
  <div class="field" data-field="descripcion"><div class="field-head"><label class="field-label" for="f-desc">Descripción</label><span id="tag-descripcion">${fieldTag('todo')}</span></div><textarea class="input" id="f-desc" aria-describedby="tag-descripcion" placeholder="Cuéntalo con tus palabras" data-input="descripcion"></textarea></div>
  <div class="field" data-field="impacto"><div class="field-head"><span class="field-label" id="lbl-impacto">¿A quién afecta?</span><span id="tag-impacto">${fieldTag('todo')}</span></div><div class="opt-group" role="radiogroup" aria-labelledby="lbl-impacto">${IMPACTO.map((o) => opt('impacto', o)).join('')}</div></div>
  <div class="field" data-field="urgencia"><div class="field-head"><span class="field-label" id="lbl-urgencia">¿Qué tan urgente es?</span><span id="tag-urgencia">${fieldTag('todo')}</span></div><div class="opt-group" role="radiogroup" aria-labelledby="lbl-urgencia">${URGENCIA.map((o) => opt('urgencia', o)).join('')}</div></div>
  <div class="field" data-field="activo"><div class="field-head"><span class="field-label" id="lbl-activo">Activo relacionado</span><span id="tag-activo">${fieldTag('todo')}</span></div><div class="row" role="group" aria-labelledby="lbl-activo">${D.assets.map((a) => `<button type="button" role="checkbox" aria-checked="false" class="check-chip" data-action="chip" data-v="${a.id}">${ic('circle', 16, 'chk-off')}${ic('circle-check', 16, 'chk-on')}${ic(a.icon, 16)}<span>${esc(a.n)}</span><span class="t-id muted">${a.id}</span></button>`).join('')}</div></div>
  <div class="field" data-field="adjuntos"><div class="field-head"><span class="field-label" id="lbl-adj">Adjuntos <span class="t-meta">(opcional)</span></span><span id="tag-adjuntos">${fieldTag('todo')}</span></div>${uploadZone('f-file')}</div>
  <div class="field" data-field="grupo"><div class="field-head"><label class="field-label" for="f-grupo">Grupo asignado</label><span id="tag-grupo">${fieldTag('todo')}</span></div><input class="input" id="f-grupo" aria-describedby="tag-grupo" placeholder="Lo sugiere el asistente" data-input="grupo"></div>`;
}
function uploadZone(id, state = '') {
  return `<div class="upload${state === 'over' ? ' is-over' : ''}" data-upload>${ic('upload')}<p>Arrastra una captura aquí o</p><button type="button" class="btn btn-secondary" data-action="pick-file" data-for="${id}">Elegir archivo</button><input type="file" id="${id}" class="sr" accept="image/png,image/jpeg" tabindex="-1" aria-hidden="true"><p class="t-meta">PNG o JPG · hasta 5 MB</p><div class="row" data-file-list>${state === 'file' ? fileChip('captura-error.png') : ''}</div></div>`;
}
const fileChip = (name) => `<span class="chip">${esc(name)}<button type="button" class="icon-btn" aria-label="Quitar ${esc(name)}" data-tooltip="Quitar" data-action="unfile">${ic('x', 16)}</button></span>`;


const optionsHtml = (list) => `<div class="options">${list.map(([l, v]) => `<button type="button" class="btn btn-secondary" data-action="chat-opt" data-v="${esc(v)}" data-l="${esc(l)}">${esc(l)}</button>`).join('')}</div>`;

function islandContent(key) {
  const role = App.role;
  const li = (a, b) => `<li><span>${a}</span>${b || ''}</li>`;
  switch (key) {
    case 'nav': return `<ul class="island-list">${railItems(role).map((r) => li(`<span class="row">${ic(r.i, 16)}${esc(r.l)}</span>`, App.screen === 'home' && r.k === 'inicio' ? '<span class="t-meta">Actual</span>' : '')).join('')}</ul>`;
    case 'tiles': return `<ul class="island-list">${(role === 'ti' ? D.tilesT : D.tilesU).map(([l, n]) => li(esc(l), `<strong>${n}</strong>`)).join('')}</ul>`;
    case 'open': return `<ul class="island-list">${D.openU.map((t) => li(`<span class="stack"><span class="t-id muted">${t.id}</span>${esc(t.t)}</span>`, estadoPill(t.estado, 'usuario'))).join('')}</ul>`;
    case 'catalog': return `<ul class="island-list">${D.catalog.map(([n, i]) => li(`<span class="row">${ic(i, 16)}${esc(n)}</span>`)).join('')}</ul>`;
    case 'closed': return `<ul class="island-list">${D.closedU.map((t) => li(`<span class="stack"><span class="t-id muted">${t.id}</span>${esc(t.t)}</span>`, estadoPill(t.estado, 'usuario'))).join('')}</ul>`;
    case 'equipo': return `<ul class="island-list">${D.assets.map((a) => li(`<span class="stack">${esc(a.n)}<span class="t-id muted">${a.id}</span></span>`, `<span class="chip">${a.s}</span>`)).join('')}</ul>`;
    case 'incidents': return `<ul class="island-list">${D.incidents.map((r) => li(`<span class="stack"><span class="t-id muted">${r.id}</span>${esc(r.t)}</span>`, slaPill(r.sla, r.slaMin))).join('')}</ul>`;
    case 'tracker': { const T = D.tracker; return `<ul class="island-list">${[T.adopcion, T.calidad, T.tiempo, T.satisf].map((m) => li(esc(m.label), `<strong>${m.dec ? m.value.toFixed(1) : m.value}${esc(m.unit)}</strong>`)).join('')}${li(esc(T.ahorro.label), `<strong>$${fmt.format(T.ahorro.value)} MXN</strong>`)}</ul><p class="t-meta">Datos de ejemplo</p>`; }
    case 'record': { const r = findTicket(App.recordId, role); const e = ESTADO[r.estado]; return `<p class="t-id muted">${r.id}</p><p class="t-strong">${esc(r.t)}</p>${estadoPill(r.estado, role === 'usuario' ? 'usuario' : 'ti')}${stepper({ labels: LIFE[role === 'usuario' ? 'usuario' : 'ti'], current: e.step, pend: !!e.pend, layout: 'compact', role, label: 'Etapa' })}`; }
  }
  return '';
}

function injectSprite() { if (document.getElementById('tg-sprite')) return; const d = document.createElement('div'); d.id = 'tg-sprite'; d.innerHTML = "<svg xmlns=\"http://www.w3.org/2000/svg\" style=\"display:none\" aria-hidden=\"true\"><symbol id=\"i-house\" viewBox=\"0 0 24 24\"><path d=\"M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8\" /> <path d=\"M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z\" /></symbol><symbol id=\"i-panel-left\" viewBox=\"0 0 24 24\"><rect width=\"18\" height=\"18\" x=\"3\" y=\"3\" rx=\"2\" /> <path d=\"M9 3v18\" /></symbol><symbol id=\"i-gauge\" viewBox=\"0 0 24 24\"><path d=\"m12 14 4-4\" /> <path d=\"M3.34 19a10 10 0 1 1 17.32 0\" /></symbol><symbol id=\"i-ticket\" viewBox=\"0 0 24 24\"><path d=\"M2 9a3 3 0 0 1 0 6v2a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-2a3 3 0 0 1 0-6V7a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2Z\" /> <path d=\"M13 5v2\" /> <path d=\"M13 17v2\" /> <path d=\"M13 11v2\" /></symbol><symbol id=\"i-layout-grid\" viewBox=\"0 0 24 24\"><rect width=\"7\" height=\"7\" x=\"3\" y=\"3\" rx=\"1\" /> <rect width=\"7\" height=\"7\" x=\"14\" y=\"3\" rx=\"1\" /> <rect width=\"7\" height=\"7\" x=\"14\" y=\"14\" rx=\"1\" /> <rect width=\"7\" height=\"7\" x=\"3\" y=\"14\" rx=\"1\" /></symbol><symbol id=\"i-chart-column\" viewBox=\"0 0 24 24\"><path d=\"M3 3v16a2 2 0 0 0 2 2h16\" /> <path d=\"M18 17V9\" /> <path d=\"M13 17V5\" /> <path d=\"M8 17v-3\" /></symbol><symbol id=\"i-chevron-down\" viewBox=\"0 0 24 24\"><path d=\"m6 9 6 6 6-6\" /></symbol><symbol id=\"i-chevron-up\" viewBox=\"0 0 24 24\"><path d=\"m18 15-6-6-6 6\" /></symbol><symbol id=\"i-chevrons-up\" viewBox=\"0 0 24 24\"><path d=\"m17 11-5-5-5 5\" /> <path d=\"m17 18-5-5-5 5\" /></symbol><symbol id=\"i-octagon-alert\" viewBox=\"0 0 24 24\"><path d=\"M12 16h.01\" /> <path d=\"M12 8v4\" /> <path d=\"M15.312 2a2 2 0 0 1 1.414.586l4.688 4.688A2 2 0 0 1 22 8.688v6.624a2 2 0 0 1-.586 1.414l-4.688 4.688a2 2 0 0 1-1.414.586H8.688a2 2 0 0 1-1.414-.586l-4.688-4.688A2 2 0 0 1 2 15.312V8.688a2 2 0 0 1 .586-1.414l4.688-4.688A2 2 0 0 1 8.688 2z\" /></symbol><symbol id=\"i-plus\" viewBox=\"0 0 24 24\"><path d=\"M5 12h14\" /> <path d=\"M12 5v14\" /></symbol><symbol id=\"i-circle-help\" viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"10\" /> <path d=\"M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3\" /> <path d=\"M12 17h.01\" /></symbol><symbol id=\"i-ellipsis\" viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"1\" /> <circle cx=\"19\" cy=\"12\" r=\"1\" /> <circle cx=\"5\" cy=\"12\" r=\"1\" /></symbol><symbol id=\"i-arrow-left\" viewBox=\"0 0 24 24\"><path d=\"m12 19-7-7 7-7\" /> <path d=\"M19 12H5\" /></symbol><symbol id=\"i-x\" viewBox=\"0 0 24 24\"><path d=\"M18 6 6 18\" /> <path d=\"m6 6 12 12\" /></symbol><symbol id=\"i-send-horizontal\" viewBox=\"0 0 24 24\"><path d=\"M3.714 3.048a.498.498 0 0 0-.683.627l2.843 7.627a2 2 0 0 1 0 1.396l-2.842 7.627a.498.498 0 0 0 .682.627l18-8.5a.5.5 0 0 0 0-.904z\" /> <path d=\"M6 12h16\" /></symbol><symbol id=\"i-circle-check\" viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"10\" /> <path d=\"m16 9-5.5 5.5L8 12\" /></symbol><symbol id=\"i-circle-dot\" viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"1\" /> <circle cx=\"12\" cy=\"12\" r=\"10\" /></symbol><symbol id=\"i-circle\" viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"10\" /></symbol><symbol id=\"i-triangle-alert\" viewBox=\"0 0 24 24\"><path d=\"m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3\" /> <path d=\"M12 9v4\" /> <path d=\"M12 17h.01\" /></symbol><symbol id=\"i-circle-alert\" viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"10\" /> <line x1=\"12\" x2=\"12\" y1=\"8\" y2=\"12\" /> <line x1=\"12\" x2=\"12.01\" y1=\"16\" y2=\"16\" /></symbol><symbol id=\"i-inbox\" viewBox=\"0 0 24 24\"><polyline points=\"22 12 16 12 14 15 10 15 8 12 2 12\" /> <path d=\"M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z\" /></symbol><symbol id=\"i-user-check\" viewBox=\"0 0 24 24\"><path d=\"m16 11 2 2 4-4\" /> <path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\" /> <circle cx=\"9\" cy=\"7\" r=\"4\" /></symbol><symbol id=\"i-wrench\" viewBox=\"0 0 24 24\"><path d=\"M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.106-3.105c.32-.322.863-.22.983.218a6 6 0 0 1-8.259 7.057l-7.91 7.91a1 1 0 0 1-2.999-3l7.91-7.91a6 6 0 0 1 7.057-8.259c.438.12.54.662.219.984z\" /></symbol><symbol id=\"i-archive\" viewBox=\"0 0 24 24\"><rect width=\"20\" height=\"5\" x=\"2\" y=\"3\" rx=\"1\" /> <path d=\"M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8\" /> <path d=\"M10 12h4\" /></symbol><symbol id=\"i-clock\" viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"10\" /> <path d=\"M12 6v6l4 2\" /></symbol><symbol id=\"i-clock-alert\" viewBox=\"0 0 24 24\"><path d=\"M12 6v6l4 2\" /> <path d=\"M20 12v5\" /> <path d=\"M20 21h.01\" /> <path d=\"M21.25 8.2A10 10 0 1 0 16 21.16\" /></symbol><symbol id=\"i-user-x\" viewBox=\"0 0 24 24\"><path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\" /> <circle cx=\"9\" cy=\"7\" r=\"4\" /> <line x1=\"17\" x2=\"22\" y1=\"8\" y2=\"13\" /> <line x1=\"22\" x2=\"17\" y1=\"8\" y2=\"13\" /></symbol><symbol id=\"i-lock\" viewBox=\"0 0 24 24\"><rect width=\"18\" height=\"11\" x=\"3\" y=\"11\" rx=\"2\" ry=\"2\" /> <path d=\"M7 11V7a5 5 0 0 1 10 0v4\" /></symbol><symbol id=\"i-sparkles\" viewBox=\"0 0 24 24\"><path d=\"M11.017 2.814a1 1 0 0 1 1.966 0l1.051 5.558a2 2 0 0 0 1.594 1.594l5.558 1.051a1 1 0 0 1 0 1.966l-5.558 1.051a2 2 0 0 0-1.594 1.594l-1.051 5.558a1 1 0 0 1-1.966 0l-1.051-5.558a2 2 0 0 0-1.594-1.594l-5.558-1.051a1 1 0 0 1 0-1.966l5.558-1.051a2 2 0 0 0 1.594-1.594z\" /> <path d=\"M20 2v4\" /> <path d=\"M22 4h-4\" /> <circle cx=\"4\" cy=\"20\" r=\"2\" /></symbol><symbol id=\"i-upload\" viewBox=\"0 0 24 24\"><path d=\"M12 3v12\" /> <path d=\"m17 8-5-5-5 5\" /> <path d=\"M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4\" /></symbol><symbol id=\"i-arrow-up\" viewBox=\"0 0 24 24\"><path d=\"m5 12 7-7 7 7\" /> <path d=\"M12 19V5\" /></symbol><symbol id=\"i-arrow-down\" viewBox=\"0 0 24 24\"><path d=\"M12 5v14\" /> <path d=\"m19 12-7 7-7-7\" /></symbol><symbol id=\"i-arrow-up-down\" viewBox=\"0 0 24 24\"><path d=\"m21 16-4 4-4-4\" /> <path d=\"M17 20V4\" /> <path d=\"m3 8 4-4 4 4\" /> <path d=\"M7 4v16\" /></symbol><symbol id=\"i-table-2\" viewBox=\"0 0 24 24\"><path d=\"M3 9h18\" /> <path d=\"M9 3v18\" /> <rect x=\"3\" y=\"3\" width=\"18\" height=\"18\" rx=\"2\" /></symbol><symbol id=\"i-arrow-right-left\" viewBox=\"0 0 24 24\"><path d=\"m16 3 4 4-4 4\" /> <path d=\"M20 7H4\" /> <path d=\"m8 21-4-4 4-4\" /> <path d=\"M4 17h16\" /></symbol><symbol id=\"i-message-square-text\" viewBox=\"0 0 24 24\"><path d=\"M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z\" /> <path d=\"M7 11h10\" /> <path d=\"M7 15h6\" /> <path d=\"M7 7h8\" /></symbol><symbol id=\"i-key-round\" viewBox=\"0 0 24 24\"><path d=\"M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z\" /> <circle cx=\"16.5\" cy=\"7.5\" r=\".5\" fill=\"currentColor\" /></symbol><symbol id=\"i-monitor\" viewBox=\"0 0 24 24\"><rect width=\"20\" height=\"14\" x=\"2\" y=\"3\" rx=\"2\" /> <line x1=\"8\" x2=\"16\" y1=\"21\" y2=\"21\" /> <line x1=\"12\" x2=\"12\" y1=\"17\" y2=\"21\" /></symbol><symbol id=\"i-app-window\" viewBox=\"0 0 24 24\"><rect x=\"2\" y=\"4\" width=\"20\" height=\"16\" rx=\"2\" /> <path d=\"M10 4v4\" /> <path d=\"M2 8h20\" /> <path d=\"M6 4v4\" /></symbol><symbol id=\"i-wifi\" viewBox=\"0 0 24 24\"><path d=\"M12 20h.01\" /> <path d=\"M2 8.82a15 15 0 0 1 20 0\" /> <path d=\"M5 12.859a10 10 0 0 1 14 0\" /> <path d=\"M8.5 16.429a5 5 0 0 1 7 0\" /></symbol><symbol id=\"i-printer\" viewBox=\"0 0 24 24\"><path d=\"M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2\" /> <path d=\"M6 9V3a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v6\" /> <rect x=\"6\" y=\"14\" width=\"12\" height=\"8\" rx=\"1\" /></symbol><symbol id=\"i-circle-ellipsis\" viewBox=\"0 0 24 24\"><circle cx=\"12\" cy=\"12\" r=\"10\" /> <path d=\"M17 12h.01\" /> <path d=\"M12 12h.01\" /> <path d=\"M7 12h.01\" /></symbol><symbol id=\"i-laptop\" viewBox=\"0 0 24 24\"><path d=\"M18 5a2 2 0 0 1 2 2v8.526a2 2 0 0 0 .212.897l1.068 2.127a1 1 0 0 1-.9 1.45H3.62a1 1 0 0 1-.9-1.45l1.068-2.127A2 2 0 0 0 4 15.526V7a2 2 0 0 1 2-2z\" /> <path d=\"M20.054 15.987H3.946\" /></symbol><symbol id=\"i-user\" viewBox=\"0 0 24 24\"><path d=\"M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2\" /> <circle cx=\"12\" cy=\"7\" r=\"4\" /></symbol><symbol id=\"i-users\" viewBox=\"0 0 24 24\"><path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\" /> <path d=\"M16 3.128a4 4 0 0 1 0 7.744\" /> <path d=\"M22 21v-2a4 4 0 0 0-3-3.87\" /> <circle cx=\"9\" cy=\"7\" r=\"4\" /></symbol><symbol id=\"i-building-2\" viewBox=\"0 0 24 24\"><path d=\"M10 12h4\" /> <path d=\"M10 8h4\" /> <path d=\"M14 21v-3a2 2 0 0 0-4 0v3\" /> <path d=\"M6 10H4a2 2 0 0 0-2 2v7a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-2\" /> <path d=\"M6 21V5a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v16\" /></symbol><symbol id=\"i-signal-low\" viewBox=\"0 0 24 24\"><path d=\"M2 20h.01\" /> <path d=\"M7 20v-4\" /></symbol><symbol id=\"i-signal-medium\" viewBox=\"0 0 24 24\"><path d=\"M2 20h.01\" /> <path d=\"M7 20v-4\" /> <path d=\"M12 20v-8\" /></symbol><symbol id=\"i-signal-high\" viewBox=\"0 0 24 24\"><path d=\"M2 20h.01\" /> <path d=\"M7 20v-4\" /> <path d=\"M12 20v-8\" /> <path d=\"M17 20V8\" /></symbol></svg>"; document.body.prepend(d); }
if (document.body) injectSprite(); else document.addEventListener('DOMContentLoaded', injectSprite);
window.TicketGuia = { ic, pill, estadoPill, prioPill, slaPill, btn, iconBtn, helpBtn, moreMenu, stepper, tile, recordCard, folderCard, equipoFolder, fieldTag, uploadZone, fileChip, barChart, sparkline, miniCard, incidentRows, islandContent, optionsHtml, counter, D, ESTADO, PRIOR, LIFE, FORM_STEPS, IMPACTO, URGENCIA, MATRIX, SCRIPT, injectSprite };
})();
