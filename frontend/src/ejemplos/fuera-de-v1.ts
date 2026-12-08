// Datos de EJEMPLO de las pantallas que el SRS no cubre («Fuera de V1»). Son sintéticos (BR-12), estáticos y no
// salen de la API: cada pantalla que los usa lleva el rótulo «Fuera de V1 · Datos de ejemplo». A diferencia de
// `fixtures/`, esto sí va en el paquete de producción, porque esas pantallas son parte de la interfaz.

export const ROTULO_FUERA_DE_V1 = "Fuera de V1 · Datos de ejemplo";

export interface ServicioDeEjemplo {
  nombre: string;
  descripcion: string;
  icono: string;
  grupo: string;
  ejemplos: readonly string[];
  teniaALaMano: string;
  /** Instalar programas necesita autorización de la jefatura. */
  necesitaAutorizacion?: boolean;
}

export const SERVICIOS: readonly ServicioDeEjemplo[] = [
  { nombre: "Cuenta y acceso", descripcion: "Contraseñas, usuarios y permisos", icono: "key-round", grupo: "Soporte de cuentas y accesos", ejemplos: ["Olvidé mi contraseña", "Necesito acceso a una carpeta", "Mi cuenta está bloqueada"], teniaALaMano: "Tu usuario y el nombre de la carpeta o del sistema." },
  { nombre: "Equipo de cómputo", descripcion: "Laptop, monitor y periféricos", icono: "monitor", grupo: "Soporte a equipos de cómputo", ejemplos: ["La laptop no enciende", "El monitor parpadea", "Necesito un mouse o un teclado"], teniaALaMano: "El número de inventario del equipo (empieza con AT-)." },
  { nombre: "Software", descripcion: "Instalar o actualizar programas", icono: "app-window", grupo: "Soporte de software", ejemplos: ["Instalar un programa", "Actualizar a una versión nueva", "Un programa se cierra solo"], teniaALaMano: "El nombre del programa y para qué lo necesitas.", necesitaAutorizacion: true },
  { nombre: "Red e internet", descripcion: "Wi-Fi, VPN y conexión", icono: "wifi", grupo: "Soporte de redes", ejemplos: ["No conecta la VPN", "El Wi-Fi está lento", "No tengo internet"], teniaALaMano: "Dónde estás: en la oficina o en casa." },
  { nombre: "Impresión", descripcion: "Impresoras y escáneres", icono: "printer", grupo: "Soporte de impresión", ejemplos: ["La impresora no imprime", "Se atora el papel", "El escáner no envía"], teniaALaMano: "El piso o el nombre de la impresora." },
  { nombre: "Otra cosa", descripcion: "Cuéntanos y te guiamos", icono: "circle-ellipsis", grupo: "Mesa de ayuda general", ejemplos: ["Algo que no está en la lista", "No sé qué área lo atiende"], teniaALaMano: "Lo que pasa, con tus palabras." },
];

export interface EquipoDeEjemplo {
  nombre: string;
  inventario: string;
  estado: string;
  icono: string;
  datos: ReadonlyArray<readonly [string, string]>;
  tickets: ReadonlyArray<{ titulo: string; estado: string }>;
}

export const EQUIPOS: readonly EquipoDeEjemplo[] = [
  {
    nombre: "Laptop Dell Latitude 5440", inventario: "AT-20871", estado: "En uso", icono: "laptop",
    datos: [["Área", "Finanzas"], ["Ubicación", "Centro Administrativo Regional Sur"], ["Asignada desde", "ene 2026"], ["Garantía hasta", "dic 2027"]],
    tickets: [{ titulo: "Sin acceso a la carpeta compartida de Finanzas", estado: "En revisión" }],
  },
  {
    nombre: "Monitor Dell 24 pulgadas", inventario: "AT-20912", estado: "En uso", icono: "monitor",
    datos: [["Área", "Finanzas"], ["Ubicación", "Centro Administrativo Regional Sur"], ["Asignado desde", "ene 2026"], ["Garantía hasta", "dic 2027"]],
    tickets: [],
  },
];

export type EstadoRemedy = "Nuevo" | "Asignado" | "En curso" | "Pendiente" | "Resuelto";
export const PASTILLA_DE_ESTADO: Readonly<Record<EstadoRemedy, { tono: "info" | "neutral" | "warning" | "success"; icono: string }>> = {
  Nuevo: { tono: "info", icono: "inbox" },
  Asignado: { tono: "neutral", icono: "user-check" },
  "En curso": { tono: "info", icono: "wrench" },
  Pendiente: { tono: "warning", icono: "circle-alert" },
  Resuelto: { tono: "success", icono: "circle-check" },
};

export const TICKETS_DE_TI: ReadonlyArray<{ folio: string; resumen: string; estado: EstadoRemedy; grupo: string; actualizado: string }> = [
  { folio: "EJEMPLO-000123", resumen: "No puedo conectarme a la VPN desde casa", estado: "En curso", grupo: "Soporte de redes", actualizado: "Hoy 11:15" },
  { folio: "EJEMPLO-000122", resumen: "La impresora del piso 2 no imprime", estado: "Asignado", grupo: "Soporte de impresión", actualizado: "Hoy 09:40" },
  { folio: "EJEMPLO-000121", resumen: "Sin acceso a la carpeta compartida de Finanzas", estado: "Pendiente", grupo: "Soporte de cuentas y accesos", actualizado: "Hoy 08:50" },
  { folio: "EJEMPLO-000119", resumen: "Instalar un programa de diseño", estado: "Nuevo", grupo: "Soporte de software", actualizado: "Ayer 17:10" },
  { folio: "EJEMPLO-000117", resumen: "El monitor parpadea", estado: "Resuelto", grupo: "Soporte a equipos de cómputo", actualizado: "Ayer 12:00" },
];

export const SEMANAS = ["S1", "S2", "S3", "S4", "S5", "S6 · actual"] as const;
export const ADOPCION = [52, 58, 61, 64, 66, 68] as const;
export const CON_CORRECCION = [22, 19, 17, 15, 13, 12] as const;
