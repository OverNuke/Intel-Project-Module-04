// Evaluar emergencia (SRS 3.2: BR-13, BR-15, FR-35, FR-47). Tramo A: SOLO la fila EM-1 de politica_escalamiento.
// Copia de las funciones de codigo/evaluar_escalamiento.js (sin la senal del Enrutador, que es del tramo B).
// Se pega en un Code node ("Run Once for All Items"). Recibe texto YA enmascarado (FR-5).
// La prueba codigo/pruebas_nodo_emergencia.js comprueba que da lo mismo que evaluar_escalamiento.js.

function normalizar(texto) {
  return String(texto || '')
    .normalize('NFD').replace(/[̀-ͯ]/g, '')
    .toLowerCase();
}

function oraciones(textoNorm) {
  return textoNorm.split(/[.!?;\n]+/).map(s => s.trim()).filter(Boolean);
}

function evaluarEM1(textoEnmascarado, criterio) {
  const textoNorm = normalizar(textoEnmascarado);
  const activaciones = [];
  for (const o of oraciones(textoNorm)) {
    if (activaciones.length) break;
    if (new RegExp(criterio.exclusion).test(o)) continue;
    if (new RegExp(criterio.patron).test(o)) {
      activaciones.push({ criterio_id: criterio.criterio_id, tipo: criterio.tipo, evidencia: o, fuente: 'lista', contacto_destino: criterio.contacto_destino });
    }
  }
  return { emergencia: activaciones.length > 0, activaciones };
}

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { evaluarEM1 };
}

// --- Envoltura de n8n (solo corre dentro del Code node) ---
if (typeof $input !== 'undefined') {
  const base = $('Guardian').first().json;
  const criterio = $('Leer criterio EM-1').first().json;
  // Fallo seguro: si la fila EM-1 no existe o esta inactiva, NO se sigue en silencio (una emergencia no detectada es el peor caso, R-19).
  if (!criterio || criterio.criterio_id !== 'EM-1' || !criterio.patron) {
    throw new Error('No se encontro la fila EM-1 activa de ALFA en politica_escalamiento');
  }
  const r = evaluarEM1(base.texto_enmascarado, criterio);
  return [{ json: { ...base, emergencia: r.emergencia, activaciones: r.activaciones } }];
}
