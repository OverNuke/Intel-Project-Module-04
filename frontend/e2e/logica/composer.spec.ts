import { test, expect } from "@playwright/test";
import { accionDeTeclado, motivoEnvioDeshabilitado, validarAdjunto, MAX_ADJUNTO_BYTES } from "../../src/domain/composer.ts";

test.describe("campo de mensaje: teclado", () => {
  test("Enter envía", () => {
    expect(accionDeTeclado({ key: "Enter", shiftKey: false, isComposing: false }, false)).toBe("enviar");
  });
  test("Mayús + Enter agrega una línea (no envía)", () => {
    expect(accionDeTeclado({ key: "Enter", shiftKey: true, isComposing: false }, false)).toBe("nueva_linea");
  });
  test("Enter durante una composición de texto (IME) no envía", () => {
    expect(accionDeTeclado({ key: "Enter", shiftKey: false, isComposing: true }, false)).toBeNull();
  });
  test("Esc detiene solo mientras Ariadna trabaja", () => {
    expect(accionDeTeclado({ key: "Escape", shiftKey: false, isComposing: false }, true)).toBe("detener");
    expect(accionDeTeclado({ key: "Escape", shiftKey: false, isComposing: false }, false)).toBeNull();
  });
  test("mientras Ariadna trabaja, Enter no envía", () => {
    expect(accionDeTeclado({ key: "Enter", shiftKey: false, isComposing: false }, true)).toBeNull();
  });
});

test.describe("campo de mensaje: enviar deshabilitado con motivo", () => {
  test("vacío o solo espacios: «Escribe un mensaje para enviar»", () => {
    expect(motivoEnvioDeshabilitado({ texto: "", cerrado: false })).toBe("Escribe un mensaje para enviar");
    expect(motivoEnvioDeshabilitado({ texto: "  \n ", cerrado: false })).toBe("Escribe un mensaje para enviar");
  });
  test("con texto: se puede enviar", () => {
    expect(motivoEnvioDeshabilitado({ texto: "hola", cerrado: false })).toBeNull();
  });
  test("hilo cerrado: «Hilo cerrado», aunque haya texto", () => {
    expect(motivoEnvioDeshabilitado({ texto: "hola", cerrado: true })).toBe("Hilo cerrado");
  });
});

test.describe("adjuntar captura: PNG o JPG, hasta 5 MB", () => {
  const ok = (type: string, size: number) => validarAdjunto({ name: "x", type, size });
  test("acepta PNG y JPG", () => {
    expect(ok("image/png", 1000).ok).toBe(true);
    expect(ok("image/jpeg", 1000).ok).toBe(true);
  });
  test("5 MB exactos se aceptan; un byte más no", () => {
    expect(ok("image/png", MAX_ADJUNTO_BYTES).ok).toBe(true);
    const r = ok("image/png", MAX_ADJUNTO_BYTES + 1);
    expect(r).toEqual({ ok: false, motivo: "PNG o JPG · hasta 5 MB" });
  });
  test("rechaza otros tipos", () => {
    expect(ok("image/gif", 10)).toEqual({ ok: false, motivo: "PNG o JPG · hasta 5 MB" });
    expect(ok("application/pdf", 10).ok).toBe(false);
    expect(ok("", 10).ok).toBe(false);
  });
});
