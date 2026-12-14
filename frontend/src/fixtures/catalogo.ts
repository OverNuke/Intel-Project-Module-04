// Sample catalog for the mock API: two rows with the shape of `GET /api/catalogo`.
import type { CatalogoDeFormulario } from "../domain/index.ts";

export const CATALOGO_DE_EJEMPLO: CatalogoDeFormulario = {
  categorias: [
    {
      categoria: "Red y VPN", subcategoria: "VPN", requeridos: ["que_ocurre", "desde_cuando"],
      campos: [
        { nombre: "sistema_operativo", etiqueta: "sistema operativo" },
        { nombre: "tipo_conexion", etiqueta: "tipo de conexión" },
        { nombre: "mensaje_error", etiqueta: "mensaje de error" },
      ],
    },
    {
      categoria: "Telefonía", subcategoria: "Diadema o audio", requeridos: ["que_ocurre"],
      campos: [{ nombre: "extension_o_equipo", etiqueta: "extensión o equipo" }],
    },
  ],
  generales: [
    { nombre: "que_ocurre", etiqueta: "Qué ocurre", largo: 400 },
    { nombre: "donde", etiqueta: "Dónde", largo: 200 },
    { nombre: "desde_cuando", etiqueta: "Desde cuándo", largo: 100 },
    { nombre: "afectados", etiqueta: "A quién afecta", largo: 200 },
    { nombre: "ya_intentado", etiqueta: "Qué intentaste", largo: 400 },
  ],
  largoDeCampo: 100,
};
