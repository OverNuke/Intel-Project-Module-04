import { test, expect } from "@playwright/test";
import { formatearFechaLimite } from "../../src/domain/fechas.ts";

// Los tableros escriben la misma fecha de dos maneras: en la tarjeta («Dom 6 dic 2026 · 10:00»)
// y dentro del mensaje de Ariadna («dom 6 dic 2026, 10:00»). Siempre en hora de la Ciudad de México.
test.describe("fecha límite", () => {
  const iso = "2026-12-06T10:00:00-06:00";
  test("estilo tarjeta", () => {
    expect(formatearFechaLimite(iso, "tarjeta")).toBe("Dom 6 dic 2026 · 10:00");
  });
  test("estilo mensaje", () => {
    expect(formatearFechaLimite(iso, "mensaje")).toBe("dom 6 dic 2026, 10:00");
  });
  test("convierte a hora de la Ciudad de México aunque llegue en UTC", () => {
    expect(formatearFechaLimite("2026-12-06T16:00:00Z", "tarjeta")).toBe("Dom 6 dic 2026 · 10:00");
  });
});
