import { expect, test } from "@playwright/test";
import { formatearDuracion } from "../../src/domain/metricas.ts";

test("el tiempo se lee en segundos, minutos u horas", () => {
  expect([45, 90, 720, 3599, 7500].map(formatearDuracion)).toEqual(["45 s", "2 min", "12 min", "1 h 0 min", "2 h 5 min"]);
});
