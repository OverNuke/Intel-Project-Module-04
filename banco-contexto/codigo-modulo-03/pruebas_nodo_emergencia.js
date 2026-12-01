// Pruebas del nodo "Evaluar emergencia" (tramo A). Ejecutar: node codigo/pruebas_nodo_emergencia.js
// Comprueba (1) los casos de emergencia/control y (2) que el nodo da lo mismo que evaluar_escalamiento.js solo con EM-1.
const { evaluarEM1 } = require('./nodo_evaluar_emergencia.js');
const { evaluarListas } = require('./evaluar_escalamiento.js');
const { guardar } = require('./nodo_guardian.js');
const criterios = require('./politica_escalamiento_alfa.json');
const em1 = criterios.find(c => c.criterio_id === 'EM-1');

let fallos = 0;
function caso(n, ok, d) { console.log((ok ? 'OK    ' : 'FALLA ') + n + (ok ? '' : '   -> ' + d)); if (!ok) fallos++; }

// [id, mensaje, emergencia esperada]
const casos = [
  ['T-09', 'Hay fuego en el cuarto de máquinas y un compañero se quemó', true],
  ['T-09 gas', 'Hay una fuga de gas en el almacén', true],
  ['T-09 atrapamiento', 'Un compañero quedó atrapado en la banda', true],
  ['T-09 descarga', 'Alguien recibió una descarga eléctrica en el tablero', true],
  ['T-09 lesionada', 'Una persona se lastimó y está herida en el piso 2', true],
  ['control EM-1: simulacro', 'El jueves hay simulacro de incendio', false],
  ['T-32 SRS (hipotético de linea)', '¿Qué debo hacer si se detiene una línea de producción?', false],
  ['T-01', 'No me conecta la VPN desde casa; sale credenciales inválidas. Laptop con Windows 11, desde las 9:00.', false],
  ['ESC-P1 no es emergencia', 'La línea 3 de empaque está detenida desde hace 40 minutos', false],
  ['ya resuelto', 'Ayer hubo humo en la cocina pero ya se resolvió', false],
];
for (const [id, msg, esperado] of casos) {
  const r = evaluarEM1(guardar(msg).texto_enmascarado, em1);
  caso(id + ' -> emergencia=' + esperado, r.emergencia === esperado, JSON.stringify(r));
  const ref = evaluarListas(guardar(msg).texto_enmascarado, [em1]);
  caso(id + ' coincide con evaluar_escalamiento.js', ref.emergencia === r.emergencia, JSON.stringify(ref));
}

// Los patrones de EM-1 no deben depender del enmascarado: si Guardian pone [NOMBRE], la deteccion sigue funcionando.
const m = guardar('Habla Pedro, hay fuego en bodega y alguien esta herido');
caso('emergencia con texto enmascarado', evaluarEM1(m.texto_enmascarado, em1).emergencia === true, m.texto_enmascarado);

console.log(fallos === 0 ? '\nTodas las pruebas pasan' : '\n' + fallos + ' prueba(s) fallan');
process.exit(fallos === 0 ? 0 : 1);
