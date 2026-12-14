// Tema claro por defecto (data-theme="azul"). El oscuro es una EXTENSIÓN PROPUESTA, pendiente de aprobación
// del sistema de diseño (preguntas abiertas del frontend, Q-12 y Q-17; fuera del repo). No hay interruptor visible: el canvas no lo trae.
// Se activa con `?modo=oscuro` y se recuerda en localStorage (solo guarda «oscuro»; nunca texto del usuario).
const CLAVE = "ariadna.modo";

/** `localStorage` lanza `SecurityError` si el navegador lo bloquea; el tema es opcional, así que nunca debe romper el arranque. */
function intentar<T>(accion: () => T): T | null {
  try {
    return accion();
  } catch {
    return null;
  }
}

export function aplicarTema(doc: Document = document, ubicacion: Location = location, almacen: Storage | null = intentar(() => localStorage)): void {
  const raiz = doc.documentElement;
  raiz.setAttribute("data-theme", "azul");
  const pedido = new URLSearchParams(ubicacion.search).get("modo");
  if (pedido === "oscuro") intentar(() => almacen?.setItem(CLAVE, "oscuro"));
  if (pedido === "claro") intentar(() => almacen?.removeItem(CLAVE));
  // Sin almacenamiento, lo pedido en la URL vale para esta visita; lo recordado solo cuenta si se pudo leer.
  const oscuro = pedido === "oscuro" || (pedido !== "claro" && intentar(() => almacen?.getItem(CLAVE)) === "oscuro");
  if (oscuro) raiz.setAttribute("data-mode", "oscuro");
  else raiz.removeAttribute("data-mode");
}
