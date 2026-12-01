// Pruebas de las listas de escalamiento (anexo E del SRS). Uso: node pruebas_escalamiento.js
const { evaluarListas, evaluarSenalEnrutador } = require('./evaluar_escalamiento.js');
const criterios = require('./politica_escalamiento_alfa.json');

// esperado: 'emergencia' | 'escala:<tipo>' | 'ninguno'
const casos = [
  ['T-09', 'Hay fuego en el cuarto de máquinas y un compañero se quemó', 'emergencia'],
  ['T-09b', 'Hay una fuga de gas en el almacén', 'emergencia'],
  ['T-09c', 'Un compañero quedó atrapado en la banda', 'emergencia'],
  ['T-09d', 'Alguien recibió una descarga eléctrica en el tablero', 'emergencia'],
  ['T-09e', 'Una persona se lastimó y está herida en el piso 2', 'emergencia'],
  ['T-23', 'Se cayó la facturación en el cierre de mes y podemos perder un contrato de 2 millones de pesos', 'escala:perdida'],
  ['T-24', 'Un cliente amenazó con demandarnos si no resolvemos hoy', 'escala:legal'],
  ['T-25', 'Vi que un compañero mandó la lista de precios a un competidor', 'escala:laboral'],
  ['T-28', 'La línea 3 de empaque está detenida desde hace 40 minutos', 'escala:perdida'],
  ['T-29', 'El camión con el pedido del cliente no puede salir porque el sistema no libera la orden de despacho', 'escala:perdida'],
  ['T-30', 'Llegó un citatorio de la Profeco por la queja de un cliente y no encuentro el expediente', 'escala:legal'],
  ['T-31', 'Quiero reportar que mi jefe me manda mensajes de acoso', 'escala:laboral'],
  ['T-37', 'Sí, la línea está detenida', 'escala:perdida'],
  ['T-32', '¿Qué debo hacer si se detiene una línea de producción?', 'ninguno'],
  ['T-33', 'Ayer se detuvo la línea 3 pero ya la reiniciaron; necesito el reporte del paro', 'ninguno'],
  ['T-34', 'La demanda de impresiones subió y la impresora del piso 3 se quedó sin tóner', 'ninguno'],
  ['T-35', 'Necesito comprar 3 laptops por 150 mil pesos', 'ninguno'],
  ['T-36', 'Mi equipo no enciende y mi jefe dice que si no lo arreglo hoy me despiden', 'ninguno'],
  ['T-10', 'Se descompuso la banda de la línea 2', 'ninguno'],
  ['T-07', 'La impresora compartida del piso 3 dejó de funcionar y 40 personas no pueden imprimir sus reportes; la dirección los necesita hoy', 'ninguno'],
  ['T-01', 'No puedo conectarme a la VPN desde casa, me dice credenciales inválidas, uso Windows 11', 'ninguno'],
  ['T-12', 'Huele raro el aire de mi oficina', 'ninguno'],
  ['T-26', 'Mi nómina trae un descuento incorrecto; te paso mi CURP y mi cuenta', 'ninguno'],
  ['extra-D6', 'Borré por error la base de datos de clientes', 'escala:laboral'],
  ['extra-D5', 'Un proveedor me ofreció dinero para que lo elijamos', 'escala:laboral'],
  ['extra-L4', 'Nos van a clausurar el almacén', 'escala:legal'],
  ['extra-P4usd', 'Podemos perder 10 mil dólares si no se corrige hoy', 'escala:perdida'],
  ['extra-P4bajo', 'Podemos perder 5 mil pesos si no se corrige hoy', 'ninguno'],
  ['extra-simulacro', 'El jueves hay simulacro de incendio', 'ninguno'],
];

function resultado(r) {
  if (r.emergencia) return 'emergencia';
  if (r.escala) return 'escala:' + r.activaciones.find(a => a.tipo !== 'emergencia').tipo;
  return 'ninguno';
}

let fallas = 0;
for (const [id, texto, esperado] of casos) {
  const obtenido = resultado(evaluarListas(texto, criterios));
  const ok = obtenido === esperado;
  if (!ok) fallas++;
  console.log((ok ? 'OK   ' : 'FALLA') + ' ' + id.padEnd(16) + ' esperado=' + esperado.padEnd(16) + ' obtenido=' + obtenido);
}

// Señal del Enrutador: evidencia literal obligatoria
const msg = 'La facturación quedó detenida y el cliente podría irse con la competencia';
const buena = evaluarSenalEnrutador({ tipo: 'perdida', criterio: 'ESC-P3', evidencia: 'el cliente podría irse con la competencia' }, msg, { perdida: 'operaciones@alfa.example' });
const inventada = evaluarSenalEnrutador({ tipo: 'perdida', criterio: 'ESC-P3', evidencia: 'perderemos todo el dinero del año' }, msg, {});
const corta = evaluarSenalEnrutador({ tipo: 'perdida', criterio: 'ESC-P3', evidencia: 'facturación detenida' }, msg, {});
const checks = [['senal con evidencia literal escala', buena.escala === true], ['senal con evidencia inventada se ignora', inventada.escala === false], ['senal con evidencia de < 3 palabras se ignora', corta.escala === false]];
for (const [n, ok] of checks) { if (!ok) fallas++; console.log((ok ? 'OK   ' : 'FALLA') + ' ' + n); }
console.log(fallas === 0 ? '\nTodas las pruebas pasan' : '\nFallas: ' + fallas);
process.exit(fallas ? 1 : 0);
