// Evaluar escalamiento (SRS v0.7: BR-13, BR-18, FR-35, FR-44, FR-47, sección 3.2).
// Nodo determinista. En n8n: copia las funciones a un Code node y pasa como `criterios`
// las filas de la Data table `politica_escalamiento` de la empresa (campo `patron` en texto).
// Entrada: texto YA enmascarado por el Guardian (FR-5).

function normalizar(texto) {
  return String(texto || '')
    .normalize('NFD').replace(/[̀-ͯ]/g, '')
    .toLowerCase();
}

function oraciones(textoNorm) {
  return textoNorm.split(/[.!?;\n]+/).map(s => s.trim()).filter(Boolean);
}

// Montos con "$", moneda o multiplicador. Devuelve montos en MXN.
function extraerMontosMXN(oracion, tipoCambio) {
  const re = /(\$\s*)?(\d{1,3}(?:[.,\s]\d{3})+|\d+(?:[.,]\d+)?)\s*(millones|millon|mil)?\s*(?:de\s+)?(pesos|mxn|usd|dolares|dlls|dls)?/g;
  const montos = [];
  let m;
  while ((m = re.exec(oracion)) !== null) {
    const [, signo, num, mult, moneda] = m;
    if (!signo && !moneda) continue; // sin "$" ni moneda no es un monto
    let valor;
    if (/^\d{1,3}(?:[.,\s]\d{3})+$/.test(num)) valor = parseFloat(num.replace(/[.,\s]/g, ''));
    else valor = parseFloat(num.replace(',', '.'));
    if (mult === 'millon' || mult === 'millones') valor *= 1e6;
    else if (mult === 'mil') valor *= 1e3;
    if (moneda && /usd|dolares|dlls|dls/.test(moneda)) valor *= tipoCambio;
    montos.push(valor);
  }
  return montos;
}

// Señal del Enrutador: solo vale con evidencia literal de 3 a 20 palabras (FR-47).
function validarSenal(senal, textoNorm) {
  if (!senal || !['perdida', 'laboral', 'legal'].includes(senal.tipo)) return false;
  const ev = normalizar(senal.evidencia).trim();
  const n = ev.split(/\s+/).filter(Boolean).length;
  return n >= 3 && n <= 20 && textoNorm.includes(ev);
}

// Fase 1: listas (antes del Enrutador). Devuelve las activaciones.
function evaluarListas(textoEnmascarado, criterios) {
  const textoNorm = normalizar(textoEnmascarado);
  const activaciones = [];
  for (const o of oraciones(textoNorm)) {
    for (const c of criterios.filter(x => x.activo !== false)) {
      if (activaciones.some(a => a.criterio_id === c.criterio_id)) continue;
      if (new RegExp(c.exclusion).test(o)) continue;
      let activa = false;
      if (c.criterio_id === 'ESC-P4') {
        // monto >= umbral en la misma oración que una palabra de pérdida
        const montos = extraerMontosMXN(o, Number(c.tipo_cambio_usd_mxn) || 18);
        activa = montos.some(v => v >= Number(c.umbral_mxn)) && new RegExp(c.patron).test(o);
      } else {
        activa = new RegExp(c.patron).test(o);
      }
      if (activa) activaciones.push({
        criterio_id: c.criterio_id, tipo: c.tipo, evidencia: o,
        fuente: 'lista', contacto_destino: c.contacto_destino,
      });
    }
  }
  return resumir(activaciones);
}

// Fase 2: señal del Enrutador (después de invocarlo, solo si las listas no activaron nada).
function evaluarSenalEnrutador(senal, textoEnmascarado, contactos) {
  const textoNorm = normalizar(textoEnmascarado);
  if (!validarSenal(senal, textoNorm)) return resumir([]);
  return resumir([{
    criterio_id: senal.criterio || null, tipo: senal.tipo, evidencia: senal.evidencia,
    fuente: 'enrutador', contacto_destino: (contactos || {})[senal.tipo] || null,
  }]);
}

function resumir(activaciones) {
  return {
    emergencia: activaciones.some(a => a.tipo === 'emergencia'),
    escala: activaciones.some(a => a.tipo !== 'emergencia'),
    activaciones,
  };
}

module.exports = { normalizar, extraerMontosMXN, validarSenal, evaluarListas, evaluarSenalEnrutador };
