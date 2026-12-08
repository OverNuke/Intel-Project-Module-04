// Cuentas de EJEMPLO del cliente simulado (solo desarrollo y pruebas; nunca entran al paquete de producción).
// Datos sintéticos (BR-12): el dominio `alfa.example` no existe. La clave solo sirve contra el simulado; las
// cuentas reales viven en la base del backend y sus claves llegan por `.env` (SDD 007), no por este archivo.
import type { Rol } from "../api/api.ts";

export interface CuentaDeEjemplo {
  nombre: string;
  correo: string;
  rol: Rol;
  /** Área que el prototipo muestra junto al nombre. */
  area: string;
}

export const CLAVE_DE_EJEMPLO = "clave-de-ejemplo-2026";

export const CUENTAS_DE_EJEMPLO: Readonly<Record<Rol, CuentaDeEjemplo>> = {
  usuario: { nombre: "Ana Ruiz", correo: "ana.ruiz@alfa.example", rol: "usuario", area: "Finanzas" },
  ti: { nombre: "Luis Herrera", correo: "luis.herrera@alfa.example", rol: "ti", area: "Mesa de ayuda" },
  supervisor: { nombre: "Sara Molina", correo: "sara.molina@alfa.example", rol: "supervisor", area: "Supervisión" },
};
