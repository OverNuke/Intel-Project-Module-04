// Esc oculta el tooltip visible sin mover el foco ni el cursor (WCAG 1.4.13; sistema de diseño §4, `tip-off`).
// No consume la tecla: la ventana que esté abierta o «Detener» siguen recibiendo su Esc. El tooltip vuelve a
// mostrarse en cuanto el foco o el cursor salen del control y regresan.
export function instalarCierreDeTooltips(): void {
  document.addEventListener("keydown", (e) => {
    if (e.key !== "Escape") return;
    document.querySelectorAll("[data-tooltip]:hover, [data-tooltip]:focus-visible").forEach((el) => el.classList.add("tip-off"));
  });
  // Solo cuando el cursor o el foco salen del control: moverse entre sus hijos (icono, texto) no lo restaura.
  const restaurar = (e: Event): void => {
    const el = e.target instanceof Element ? e.target.closest("[data-tooltip]") : null;
    const destino = (e as MouseEvent | FocusEvent).relatedTarget;
    if (el && !(destino instanceof Node && el.contains(destino))) el.classList.remove("tip-off");
  };
  document.addEventListener("focusout", restaurar);
  document.addEventListener("mouseout", restaurar);
}
