// Comportamiento de la ventana modal (encargo §8): atrapa el foco, cierra con Esc sin decidir,
// devuelve el foco a quien la abrió y marca el fondo como inerte.
const FOCALIZABLES =
  'a[href], button:not([disabled]), input:not([disabled]):not([type="hidden"]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])';

export function focalizables(raiz: HTMLElement): HTMLElement[] {
  return Array.from(raiz.querySelectorAll<HTMLElement>(FOCALIZABLES)).filter((el) => !el.hasAttribute("inert") && el.getClientRects().length > 0);
}

export interface OpcionesModal {
  dialogo: HTMLElement;
  /** Todo lo que queda detrás: se marca `inert` mientras la ventana está abierta. */
  fondo: HTMLElement;
  /** Se llama con Esc. Cerrar no decide nada. */
  alCerrar(): void;
  /** A quién se devuelve el foco al cerrar. */
  devolverFoco(): HTMLElement | null;
}

// Ventanas abiertas, de la más antigua a la de arriba. Solo la de arriba atiende el teclado: así el aviso de sesión
// puede abrirse encima de un borrador sin que las dos se disputen el foco ni se cierren con una sola tecla.
const abiertas: OpcionesModal[] = [];

export function activarModal(o: OpcionesModal): () => void {
  abiertas.push(o);
  o.fondo.setAttribute("inert", "");
  document.documentElement.classList.add("sin-desplazamiento");

  const alTeclear = (e: KeyboardEvent) => {
    if (abiertas[abiertas.length - 1] !== o) return;
    if (e.key === "Escape") {
      e.preventDefault();
      o.alCerrar();
      return;
    }
    if (e.key !== "Tab") return;
    const lista = focalizables(o.dialogo);
    const primero = lista[0];
    const ultimo = lista[lista.length - 1];
    if (!primero || !ultimo) {
      e.preventDefault();
      return;
    }
    const activo = document.activeElement;
    if (e.shiftKey && (activo === primero || !o.dialogo.contains(activo))) {
      e.preventDefault();
      ultimo.focus();
    } else if (!e.shiftKey && (activo === ultimo || !o.dialogo.contains(activo))) {
      e.preventDefault();
      primero.focus();
    }
  };
  document.addEventListener("keydown", alTeclear);
  // El foco inicial va al diálogo (anuncia su título); el primer Tab llega al primer control.
  o.dialogo.setAttribute("tabindex", "-1");
  o.dialogo.focus();

  return () => {
    document.removeEventListener("keydown", alTeclear);
    const posicion = abiertas.indexOf(o);
    if (posicion >= 0) abiertas.splice(posicion, 1);
    // El fondo y el bloqueo de desplazamiento se sueltan solo si ninguna otra ventana abierta los sigue necesitando.
    if (!abiertas.some((otra) => otra.fondo === o.fondo)) o.fondo.removeAttribute("inert");
    if (abiertas.length === 0) document.documentElement.classList.remove("sin-desplazamiento");
    o.devolverFoco()?.focus();
  };
}
