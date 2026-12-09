// Tema claro por defecto (data-theme="azul"). El oscuro es una EXTENSIÓN PROPUESTA, pendiente de aprobación
// del sistema de diseño (preguntas abiertas del frontend, Q-12 y Q-17; fuera del repo). No hay interruptor visible: el canvas no lo trae.
// Se activa con `?modo=oscuro` y se recuerda en localStorage (solo guarda «oscuro»; nunca texto del usuario).
const CLAVE = "ariadna.modo";

export function aplicarTema(doc: Document = document, ubicacion: Location = location, almacen: Storage = localStorage): void {
  const raiz = doc.documentElement;
  raiz.setAttribute("data-theme", "azul");
  const pedido = new URLSearchParams(ubicacion.search).get("modo");
  if (pedido === "oscuro") almacen.setItem(CLAVE, "oscuro");
  if (pedido === "claro") almacen.removeItem(CLAVE);
  if (almacen.getItem(CLAVE) === "oscuro") raiz.setAttribute("data-mode", "oscuro");
  else raiz.removeAttribute("data-mode");
}
