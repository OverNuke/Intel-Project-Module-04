// El reloj se inyecta para poder probar los plazos (SLA) sin esperar.
export interface Reloj {
  ahora(): number;
}
export const relojReal: Reloj = { ahora: () => Date.now() };
