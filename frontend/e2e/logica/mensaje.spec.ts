import { expect, test } from "@playwright/test";
import { fragmentosDeTexto } from "../../src/domain/index.ts";

test.describe("fragmentosDeTexto", () => {
  test("un texto sin marcas queda intacto", () => {
    expect(fragmentosDeTexto("Primera línea")).toEqual(["Primera línea"]);
    expect(fragmentosDeTexto("Desde ayer")).toEqual(["Desde ayer"]);
  });

  test("convierte solo las marcas conocidas", () => {
    expect(fragmentosDeTexto("Mi contraseña es [CLAVE] y no entro.")).toEqual(["Mi contraseña es ", { marca: "CLAVE" }, " y no entro."]);
    expect(fragmentosDeTexto("Eso [NO_ES_MARCA] queda como texto")).toEqual(["Eso [NO_ES_MARCA] queda como texto"]);
  });

  test("varias marcas seguidas", () => {
    expect(fragmentosDeTexto("[NOMBRE][EXT]")).toEqual([{ marca: "NOMBRE" }, { marca: "EXT" }]);
  });
});
