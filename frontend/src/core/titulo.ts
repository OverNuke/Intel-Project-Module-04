// Título de la pestaña (WCAG 2.4.2): «<Pantalla> · Ariadna». La portada conserva el título de index.html.
const SUFIJO = " · Ariadna";

export function fijarTitulo(nombre: string): void {
  document.title = `${nombre}${SUFIJO}`;
}
