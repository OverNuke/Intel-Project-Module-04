import { test, expect } from "@playwright/test";
import { estadoSla, textoRestante, MINUTO_MS, HORA_MS } from "../../src/domain/sla.ts";

// Regla del encargo (§7): «error si queda menos de 1 h o ya venció; advertencia si queda menos de 4 h;
// neutro en el resto». El tablero usa la clase tone-muted para «el resto» (Q-19).
test.describe("SLA: color por tiempo restante", () => {
  test("ya venció: error y aviso «(urgente)»", () => {
    expect(estadoSla(0)).toMatchObject({ tono: "error", aviso: " (urgente)" });
    expect(estadoSla(-5 * MINUTO_MS)).toMatchObject({ tono: "error", aviso: " (urgente)" });
  });
  test("menos de 1 h: error", () => {
    expect(estadoSla(52 * MINUTO_MS)).toMatchObject({ tono: "error", texto: "Vence en 52 min", aviso: " (urgente)" });
    expect(estadoSla(HORA_MS - 1)).toMatchObject({ tono: "error" });
  });
  test("exactamente 1 h ya es advertencia", () => {
    expect(estadoSla(HORA_MS)).toMatchObject({ tono: "warning", aviso: " (atención)" });
  });
  test("entre 1 h y 4 h: advertencia", () => {
    expect(estadoSla(130 * MINUTO_MS)).toMatchObject({ tono: "warning", texto: "Vence en 2 h 10 min", aviso: " (atención)" });
    expect(estadoSla(220 * MINUTO_MS)).toMatchObject({ tono: "warning", texto: "Vence en 3 h 40 min" });
    expect(estadoSla(4 * HORA_MS - 1)).toMatchObject({ tono: "warning" });
  });
  test("exactamente 4 h o más: neutro (tone-muted) y sin aviso", () => {
    expect(estadoSla(4 * HORA_MS)).toMatchObject({ tono: "muted", aviso: "" });
    expect(estadoSla(555 * MINUTO_MS)).toMatchObject({ tono: "muted", texto: "Vence en 9 h 15 min", aviso: "" });
    expect(estadoSla(17 * HORA_MS)).toMatchObject({ tono: "muted", texto: "Vence en 17 h" });
    expect(estadoSla(22 * HORA_MS)).toMatchObject({ tono: "muted", texto: "Vence en 22 h" });
  });
});

test.describe("SLA: texto del tiempo restante", () => {
  test("redondea hacia arriba para que no baje a los pocos segundos", () => {
    expect(textoRestante(52 * MINUTO_MS - 3000)).toBe("52 min");
    expect(textoRestante(2 * HORA_MS + 10 * MINUTO_MS - 3000)).toBe("2 h 10 min");
  });
});
