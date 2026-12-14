import { test, expect } from "@playwright/test";
import { cambioSemanal } from "../../src/domain/cambio-semanal.ts";

// SDD 016, criterion 1: the weekly change follows the data and the metric's direction. A series that gets
// worse never says «mejoró».
test.describe("Cambio semanal de una métrica", () => {
  test("sube cuando subir es mejor: mejoró", () => {
    expect(cambioSemanal([66, 68], "sube")).toEqual({ texto: "+2 pts · mejoró", tono: "success" });
  });
  test("baja cuando subir es mejor: empeoró", () => {
    expect(cambioSemanal([68, 61], "sube")).toEqual({ texto: "−7 pts · empeoró", tono: "error" });
  });
  test("baja cuando bajar es mejor: mejoró", () => {
    expect(cambioSemanal([13, 12], "baja")).toEqual({ texto: "−1 pts · mejoró", tono: "success" });
  });
  test("sube cuando bajar es mejor: empeoró", () => {
    expect(cambioSemanal([12, 15], "baja")).toEqual({ texto: "+3 pts · empeoró", tono: "error" });
  });
  test("igual: sin cambio, en los dos sentidos", () => {
    for (const mejor of ["sube", "baja"] as const) {
      expect(cambioSemanal([40, 40], mejor)).toEqual({ texto: "0 pts · sin cambio", tono: "muted" });
    }
  });
  test("con una sola semana no hay con qué comparar", () => {
    expect(cambioSemanal([52], "sube")).toEqual({ texto: "0 pts · sin cambio", tono: "muted" });
  });
});
