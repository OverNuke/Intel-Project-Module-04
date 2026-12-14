// Textos fijos del chat, copiados literalmente de los tableros del canvas (encargo §7: «Copia los textos de
// cada situación literalmente desde los tableros. No los reescribas.»). Una prueba los compara carácter por
// carácter con los `.dc.html` de los tableros (carpeta ARIADNA_TABLEROS) (e2e/flujos/textos-literales.spec.ts).
import type { Fragmento } from "./borrador.ts";
import type { Prioridad } from "./solicitud.ts";
import { formatearFechaLimite } from "./fechas.ts";

export const NUMERO_EMERGENCIAS = "911";

export const TEXTO = {
  enRevision: "Tu solicitud está completa. Un agente de TI la revisará y te aviso el resultado.",
  rechazada:
    "Un agente de TI revisó tu solicitud y no la registró. Si falta algo, envía una nueva solicitud con más detalle y la reviso de nuevo.",
  sinRespuesta24h:
    "Tu solicitud sigue en revisión y todavía no tiene folio. Si es urgente, comunícate directamente con la mesa de TI.",
  prioridadCritica: "Tu solicitud es crítica, así que la pasé de inmediato a una persona de TI. Te contactarán.",
  preguntasAgotadas:
    "No pude reunir todo lo necesario. Pasé tu solicitud a una persona del área con lo que ya me contaste; te contactarán.",
  pidioPersona: "Claro. Pasé tu solicitud a una persona del área; te contactarán.",
  confidencial:
    "Por favor no compartas datos confidenciales por este canal. Pasé tu solicitud a una persona del área para que te atienda.",
  fallaModelo: "Tuve un problema técnico al procesar tu solicitud. Ya avisé a una persona del área para que la revise.",
  areaDistinta:
    "En esta versión solo atiendo solicitudes de TI. Para este tema comunícate directamente con el área correspondiente.",
  fueraDeAlcance:
    "No puedo ayudarte con eso. Atiendo incidentes y solicitudes de las áreas de la empresa; si necesitas algo de ese tipo, cuéntame qué ocurre.",
  bloqueado:
    "No pude procesar ese mensaje. Por favor describe tu problema o solicitud sin incluir contraseñas ni instrucciones para mí.",
  hiloCerrado: "Esa solicitud ya está cerrada. Si necesitas algo más, inicia una solicitud nueva.",
  hiloCerradoCampo: "Esta solicitud está cerrada.",
  preguntaSeguimiento: "¿Desde cuándo no puedes conectarte a la VPN?",
} as const;

export const NOTA = {
  enRevision: "Todavía no es un folio. La mesa responde en un máximo de 24 h.",
  rechazada: "La referencia se liberó.",
  sinRespuesta24h: "Todavía no tiene folio.",
} as const;

export const ESTADO_DE_TARJETA = {
  enRevision: "En revisión",
  rechazada: "No registrada",
  sinRespuesta24h: "Sigue en revisión",
  aprobada: "Registrada",
} as const;

/** «Listo, registré tu solicitud. Folio: {folio}. Prioridad: {prioridad}. Fecha límite de atención: {fecha}. ...» */
export function mensajeAprobada(folio: string, prioridad: Prioridad, fechaLimiteIso: string): Fragmento[] {
  return [
    "Listo, registré tu solicitud. Folio: ",
    { folio },
    `. Prioridad: ${prioridad}. Fecha límite de atención: ${formatearFechaLimite(fechaLimiteIso, "mensaje")}. Un agente de TI la atenderá.`,
  ];
}

// D-17, P-8: si el aviso a la persona no se pudo enviar, no se dice «ya avisé». El canvas no trae estos textos:
// la frase es la del backend (`dominio/mensajes.py`, `_NO_PUDE_AVISAR`). Aprobado por Keff (Q-32).
export const NO_PUDE_AVISAR = "No pude avisar a una persona del área; comunícate directamente con la mesa de TI.";
export const NO_COMPARTIR = "Por favor no compartas datos personales ni confidenciales por este canal.";
/** La frase del aviso del login (`screens/acceso.ts`); el chat la repite al abrirse (Q-44). */
export const ENTORNO_DE_PRACTICA = "Este es un entorno de práctica. No escribas datos reales.";

/** «Esto parece una emergencia. ... llama ahora al 911 y a la ext. {numero_interno}. ...» */
export function textoEmergencia(extension: string, avisado = true): Fragmento[] {
  return [
    "Esto parece una emergencia. Si hay alguien en peligro, llama ahora al ",
    { telefono: NUMERO_EMERGENCIAS },
    " y a la ext. ",
    { telefono: extension },
    avisado ? ". Ariadna no atiende emergencias; ya avisé a una persona." : `. Ariadna no atiende emergencias. ${NO_PUDE_AVISAR}`,
  ];
}

/** «Tu caso describe {tipo}, así que lo pasé de inmediato a {contacto}. ...» */
export function textoEscalamiento(tipo: string, contacto: string, avisado = true): string {
  const inicio = avisado
    ? `Tu caso describe ${tipo}, así que lo pasé de inmediato a ${contacto}. Una persona te contactará.`
    : `Tu caso describe ${tipo} y necesita a ${contacto}. ${NO_PUDE_AVISAR}`;
  return `${inicio} ${NO_COMPARTIR}`;
}

/** Nota de transparencia (`screens/como-medimos.ts`, SDD 016). Texto aprobado por Keff (Q-6): no se cambia sin
 * su aprobación. «Registro de funcionamiento», «Correo» y «Cuánto dura» dependen de cómo está desplegado. */
export const COMO_MEDIMOS = {
  titulo: "Cómo medimos y qué hacemos con tus datos",
  introduccion:
    "Ariadna es un proyecto académico. Usa solo datos sintéticos: no escribas datos reales. Esta página no es un aviso de privacidad legal.",
  apartados: [
    { titulo: "Qué se guarda.", texto: "Tu cuenta (nombre y correo), tu conversación, el borrador y el ticket, quién aprobó o rechazó y cuándo, y los avisos generados." },
    { titulo: "Datos personales.", texto: "Antes de guardar la conversación o enviarla al modelo, un filtro oculta los tipos de datos que reconoce. No lo detecta todo." },
    { titulo: "Quién procesa el texto.", texto: "El texto, ya filtrado, se envía a Gemini, de Google. Usamos el servicio de pago: Google no usa lo enviado para mejorar sus productos, y lo registra por un tiempo limitado para detectar usos prohibidos y cumplir obligaciones legales." },
    { titulo: "Qué medimos.", texto: "De cada solicitud: el área, la categoría sugerida, si se aprobó, se rechazó, venció o se transfirió y por qué, cuántas preguntas hizo Ariadna, si se detectó una emergencia o un escalamiento, y cuándo llegó y se registró. En «Seguimiento del agente», las cifras del proceso son totales de las solicitudes terminadas desde el último reinicio del servidor." },
    { titulo: "Registro de funcionamiento.", texto: "Enviamos a LangSmith, un servicio de LangChain, un registro de cada solicitud: tu mensaje y las respuestas del agente, ya filtrados. Sirve para revisar cómo responde y mejorar las métricas." },
    { titulo: "Cuánto dura.", texto: "En la versión publicada, lo que guarda el servidor se borra cuando se reinicia, se actualiza o se duerme. Los correos ya enviados permanecen en el buzón de demostración, y LangSmith conserva sus registros 14 o 180 días. No hay una opción para borrar tus datos." },
    { titulo: "En tu navegador.", texto: "Una cookie de sesión, la fecha en que cerraste el aviso del chat y, si elegiste el modo oscuro, esa preferencia." },
    { titulo: "Correo.", texto: "En la versión publicada, Ariadna decide cuándo hay que avisar a TI y envía el aviso por Gmail a un buzón de demostración. El aviso puede incluir tu mensaje o un resumen, ya filtrados y, en una emergencia, tu contacto. En una emergencia o al pasar tu caso a una persona, Ariadna solo dice que avisó si el correo salió; si no pudo, te pide que contactes a la mesa de TI. Ninguna solicitud se registra como ticket hasta que una persona de TI la aprueba. Los demás avisos se guardan, pero no se envían." },
  ],
};
