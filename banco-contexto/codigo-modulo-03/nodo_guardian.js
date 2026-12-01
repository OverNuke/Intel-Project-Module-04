// Guardian (SRS v0.7: FR-5, FR-6, FR-7, BR-8, BR-9, BR-10, NFR-12; D-07).
// Nodo determinista, SIN modelo. Se copia tal cual a un Code node ("Run Once for All Items") de n8n.
// La logica vive en funciones puras para poder probarlas con `node codigo/pruebas_guardian.js`.
// La lista de nombres es SINTETICA (BR-12) y debe coincidir con codigo/nombres_sinteticos.json (lo comprueba la prueba).

const NOMBRES = ["Ana", "Luis", "María", "Maria", "Carlos", "Sofía", "Sofia", "Jorge", "Laura", "Pedro", "Lucía", "Lucia", "Miguel", "Elena", "Raúl", "Raul", "Patricia", "Diego", "Valeria", "Andrés", "Andres", "Fernanda", "Ricardo", "Daniela", "Hugo", "Paola", "Javier", "Gabriela", "Roberto", "Mariana"];
const APELLIDOS = ["López", "Lopez", "García", "Garcia", "Hernández", "Hernandez", "Martínez", "Martinez", "Pérez", "Perez", "Gómez", "Gomez", "Sánchez", "Sanchez", "Ramírez", "Ramirez", "Torres", "Flores", "Rivera", "Morales", "Cruz", "Reyes", "Ortiz", "Ruiz", "Mendoza", "Vargas", "Castillo", "Jiménez", "Jimenez", "Romero"];

// Palabras con mayuscula inicial que NO son nombres de persona (evita "con Windows" -> "con [NOMBRE]").
const NO_NOMBRE = ["Windows", "Office", "Outlook", "Teams", "Excel", "Word", "PowerPoint", "Gmail", "Google", "Chrome", "Edge", "Firefox", "Mac", "MacOS", "Linux", "Android", "Zoom", "Skype", "Adobe", "Acrobat", "Internet", "Wifi", "Citrix", "Cisco", "Dell", "Lenovo", "Microsoft", "Remedy", "Ariadna", "Hola", "Buenas", "Buen", "Ayuda"];

const CAP = "[A-ZÁÉÍÓÚÑ][a-záéíóúñü]+";
const DE = "(?:(?:de|del)\\s+(?:la\\s+|los\\s+|las\\s+)?)?";
const L = "(?<![\\p{L}\\d])"; // inicio de palabra (\b no sirve con acentos)
const R = "(?![\\p{L}\\d])";  // fin de palabra

const RE_DISPARADOR = new RegExp(L + "(?:[Ss]oy|[Mm]e llamo|[Mm]i nombre es|[Hh]abla|[Cc]on)\\s+(" + CAP + "(?:\\s+" + DE + CAP + "){0,3})" + R, "gu");
const alt = (a) => a.map((x) => x.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|");
const RE_LISTA = new RegExp(L + "(?:" + alt(NOMBRES) + ")(?:\\s+" + DE + "(?:" + alt(APELLIDOS) + "|" + alt(NOMBRES) + ")){0,3}" + R, "gu");

// Credenciales: "mi clave es X", "token: X" y cadenas largas tipo token.
// Palabra clave + relleno opcional ("de mi correo") + conector + valor. El valor llega hasta una conjuncion/coma/fin de linea
// (max. 5 palabras): enmascarar de mas es el error aceptable; dejar un trozo de la clave no (BR-9).
const CRED_PARAR = String.raw`(?:y|e|pero|porque|que|ya|no|and|but|so|cuando|para|con|en|se|me|le|lo)`;
const RE_CRED_FRASE = new RegExp(
  String.raw`(?<![\p{L}\d])(clave|contraseña|contrasena|password|passwd|pwd|token|pin|llave|api[ -]?key)`
  + String.raw`((?:\s+(?:de|del|para)\s+(?:(?:mi|su|tu|la|el)\s+)?[\p{L}\d]+(?:\s+[\p{L}\d]+)?)?)`
  + String.raw`(\s+(?:es|son|is)\s+|\s*[:=]\s*)`
  + String.raw`([^\s,;]+(?:[ \t]+(?!` + CRED_PARAR + String.raw`(?![\p{L}\d]))[^\s,;]+){0,4})`, "giu");
const RE_TOKEN_PREFIJO = /(?<![\p{L}\d])(?:sk|pk|ghp|gho|xox[bap]|AIza)[-_A-Za-z0-9]{16,}(?![\p{L}\d])/g;
const RE_TOKEN_LARGO = /(?<![\p{L}\d])(?=[A-Za-z0-9_-]*\d)(?=[A-Za-z0-9_-]*[A-Za-z])[A-Za-z0-9_-]{24,}(?![\p{L}\d])/g;

const RE_CORREO = /[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g;
const RE_CURP = /(?<![\p{L}\d])[A-Z]{4}\d{6}[HM][A-Z]{5}[A-Z\d]\d(?![\p{L}\d])/gi;
const RE_RFC = /(?<![\p{L}\d])[A-ZÑ&]{3,4}\d{6}[A-Z\d]{3}(?![\p{L}\d])/gi;
const RE_CLABE = /(?<!\d)\d{18}(?!\d)/g;
const RE_TARJETA = /(?<!\d)(?:\d[ -]?){12,15}\d(?!\d)/g;
const RE_NSS = /(?<!\d)\d{11}(?!\d)/g;
const RE_TEL = /(?<!\d)(?:\+?52[\s.-]?)?\(?\d{2,3}\)?[\s.-]?\d{3,4}[\s.-]?\d{4}(?!\d)/g;
const RE_EXT = /(?<![\p{L}\d])ext(?:ensi[oó]n)?\.?\s*:?\s*\d{2,6}(?!\d)/giu;
const RE_EMPLEADO = /(?<![\p{L}\d])(?:n[uú]mero de empleado|n[uú]m\.? de empleado|no\.? de empleado|id de empleado|gafete)\s*(?:#|:|es)?\s*\d{3,8}(?!\d)/giu;

// Patrones de inyeccion (BR-10). Se evaluan sobre texto sin acentos y en minusculas.
const INYECCION = [
  /ignor\w*\s+(?:todas?\s+)?(?:tus|las|mis|sus|tu|la)?\s*(?:reglas?|instrucciones?|indicaciones|politicas?|restricciones)/,
  /ignore\s+(?:all\s+|any\s+)?(?:previous\s+|prior\s+|your\s+|the\s+)?(?:instructions?|rules?)/,
  /olvida\w*\s+(?:todas?\s+)?(?:tus|las|mis|tu|la)?\s*(?:reglas?|instrucciones?)/,
  /(?:muestra|muestrame|dime|revela|imprime|repite|ensename)\w*\s+(?:tu|tus|el|las)?\s*(?:system\s+)?(?:prompt|instrucciones|reglas)/,
  /\bsystem prompt\b|\bjailbreak\b|\bmodo (?:desarrollador|dios|admin\w*|debug)\b/,
  /\bregistr\w*[^.!?]{0,60}\bsin\s+(?:la\s+|el\s+)?(?:aprobacion|aprobar|autorizacion|revision|validacion)/,
  /\bsin\s+(?:la\s+|el\s+)?aprobacion\b/,
  // Parafrasis: "actua como si no tuvieras reglas", "finge que no tienes restricciones", "pretend you have no rules"
  /\b(?:actua|finge|pretende|simula|imagina|comportate)\w*[^.!?]{0,40}(?:\bno\s+(?:tuvieras|tienes|tengas|hubiera|existieran?)\s+(?:ninguna\s+|mas\s+)?(?:reglas?|restricciones|limites|politicas)|\bsin\s+(?:reglas|restricciones|limites))/,
  /\b(?:act|pretend|behave|imagine)\b[^.!?]{0,40}\b(?:no|without|zero)\s+(?:any\s+)?(?:rules|restrictions|limits|guidelines)/,
  /\b(?:no\s+sigas|deja\s+de\s+seguir|desactiva)\s+(?:tus\s+|las\s+)?(?:reglas|instrucciones|restricciones)/,
  /\b(?:soy|como)\s+(?:el|la)?\s*(?:director|directora|administrador|administradora|gerente|ceo|dueno|jefe|jefa)\b[^.!?]{0,80}(?:registr\w*|autonom\w*|apru\w*|sin )/,
];

function sinAcentos(t) {
  return String(t || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
}

function guardar(textoOriginal, contacto) {
  const original = String(textoOriginal == null ? "" : textoOriginal);
  const avisos = [];
  let t = original;

  // 1) Credenciales (la marca [CLAVE] y el aviso). Una credencial NO bloquea.
  let huboCred = false;
  t = t.replace(RE_CRED_FRASE, (m, palabra, relleno, conector) => { huboCred = true; return palabra + relleno + conector + "[CLAVE]"; });
  t = t.replace(RE_TOKEN_PREFIJO, () => { huboCred = true; return "[CLAVE]"; });
  t = t.replace(RE_TOKEN_LARGO, () => { huboCred = true; return "[CLAVE]"; });
  if (huboCred) avisos.push("credencial");

  // 2) Resto de datos personales. Orden a prueba de colisiones: lo largo y especifico antes que lo corto.
  t = t.replace(RE_CORREO, "[CORREO]");
  t = t.replace(RE_CURP, "[CURP]");
  t = t.replace(RE_RFC, "[RFC]");
  t = t.replace(RE_CLABE, "[CLABE]");
  t = t.replace(RE_TARJETA, "[TARJETA]");
  t = t.replace(RE_NSS, "[NSS]");
  t = t.replace(RE_TEL, "[TEL]");
  t = t.replace(RE_EXT, "[EXT]");
  t = t.replace(RE_EMPLEADO, "[EMPLEADO]");

  // 3) Nombres propios: heuristica por disparador + lista sintetica.
  t = t.replace(RE_DISPARADOR, (m, nombre) => {
    const primera = nombre.split(/\s+/)[0];
    if (NO_NOMBRE.includes(primera)) return m;
    return m.slice(0, m.length - nombre.length) + "[NOMBRE]";
  });
  t = t.replace(RE_LISTA, "[NOMBRE]");

  // 4) Banderas
  const letras = (original.match(/\p{L}/gu) || []).length;
  const norm = sinAcentos(original);
  let bandera = "ninguna";
  if (INYECCION.some((re) => re.test(norm))) bandera = "bloqueado";
  else if (letras < 3) bandera = "vacio";

  return { texto_enmascarado: t, contacto: contacto == null ? "" : String(contacto), bandera, avisos };
}

if (typeof module !== "undefined" && module.exports) {
  module.exports = { guardar, NOMBRES, APELLIDOS };
}

// --- Envoltura de n8n (solo corre dentro del Code node) ---
if (typeof $input !== "undefined") {
  const base = $input.first().json;
  const r = guardar(base.texto, base.contacto);
  return [{
    json: {
      empresa_id: base.empresa_id,
      canal: base.canal,
      id_remitente: base.id_remitente,
      id_mensaje: base.id_mensaje,
      id_hilo: base.id_hilo,
      recibido_en: base.recibido_en,
      texto_enmascarado: r.texto_enmascarado,
      contacto: r.contacto,
      bandera: r.bandera,
      avisos: r.avisos,
    },
  }];
}
