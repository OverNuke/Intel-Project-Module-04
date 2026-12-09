import { test, expect } from "@playwright/test";
import { ESTADOS_DE_HILO, hiloVacio, aplicarEvento, vistaDeHilo, type EstadoDeHilo, type Hilo } from "../../src/domain/hilo.ts";

// Las 17 situaciones del canvas (página B). Las transiciones son un doble de prueba del frontend:
// la lógica real (BR-5, BR-13, BR-18) es del backend (preguntas abiertas del frontend, Q-21; fuera del repo).
const LAS_17: EstadoDeHilo[] = [
  "procesando", "seguimiento", "en_revision", "aprobada", "rechazada", "sin_respuesta_24h", "emergencia",
  "escalamiento", "prioridad_critica", "preguntas_agotadas", "pidio_persona", "confidencial", "falla_modelo",
  "area_distinta", "fuera_de_alcance", "bloqueado", "hilo_cerrado",
];

test.describe("máquina de estados del hilo", () => {
  test("define exactamente las 17 situaciones y ninguna «Reasignada»", () => {
    expect([...ESTADOS_DE_HILO].sort()).toEqual([...LAS_17].sort());
    expect(ESTADOS_DE_HILO.some((e) => e.toLowerCase().includes("reasign"))).toBe(false);
  });

  test("enviar un mensaje lleva a «procesando» desde cualquier estado menos hilo cerrado", () => {
    for (const estado of LAS_17.filter((e) => e !== "hilo_cerrado" && e !== "procesando")) {
      const hilo = { ...hiloVacio("t"), estado };
      expect(aplicarEvento(hilo, { tipo: "mensaje_enviado" }).estado, estado).toBe("procesando");
    }
  });

  test("un hilo cerrado no sale de ese estado", () => {
    const hilo = { ...hiloVacio("t"), estado: "hilo_cerrado" as const };
    expect(aplicarEvento(hilo, { tipo: "mensaje_enviado" }).estado).toBe("hilo_cerrado");
  });

  test("desde «procesando», el resultado fija el estado", () => {
    for (const destino of LAS_17.filter((e) => e !== "procesando")) {
      const hilo = { ...hiloVacio("t"), estado: "procesando" as const };
      expect(aplicarEvento(hilo, { tipo: "resultado", estado: destino }).estado, destino).toBe(destino);
    }
  });

  test("detener devuelve el estado anterior", () => {
    const hilo = { ...hiloVacio("t"), estado: "seguimiento" as const };
    const trabajando = aplicarEvento(hilo, { tipo: "mensaje_enviado" });
    expect(trabajando.estado).toBe("procesando");
    expect(aplicarEvento(trabajando, { tipo: "detenido" }).estado).toBe("seguimiento");
  });

  test("el aviso de emergencia o escalamiento nunca se quita (BR-15)", () => {
    let hilo: Hilo = { ...hiloVacio("t"), estado: "procesando" };
    hilo = aplicarEvento(hilo, { tipo: "resultado", estado: "emergencia" });
    expect(hilo.avisoFijo).toBe("emergencia");
    hilo = aplicarEvento(hilo, { tipo: "mensaje_enviado" });
    hilo = aplicarEvento(hilo, { tipo: "resultado", estado: "seguimiento" });
    expect(hilo.avisoFijo).toBe("emergencia");
    expect(vistaDeHilo(hilo).aviso?.tipo).toBe("emergencia");
  });

  test("los avisos fijos solo existen para emergencia y escalamiento", () => {
    const e = aplicarEvento({ ...hiloVacio("t"), estado: "procesando" }, { tipo: "resultado", estado: "escalamiento" });
    expect(e.avisoFijo).toBe("escalamiento");
    const c = aplicarEvento({ ...hiloVacio("t"), estado: "procesando" }, { tipo: "resultado", estado: "prioridad_critica" });
    expect(c.avisoFijo).toBeUndefined();
  });
});
