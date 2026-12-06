// Tipos mínimos de Node para las pruebas (no se instala @types/node: no está entre las dependencias autorizadas).
declare module "node:fs" {
  export function readFileSync(ruta: string, codificacion: "utf-8"): string;
  export function readdirSync(ruta: string): string[];
  export function statSync(ruta: string): { isDirectory(): boolean };
  export function existsSync(ruta: string): boolean;
}
declare module "node:path" {
  export function join(...partes: string[]): string;
  export function resolve(...partes: string[]): string;
  export function dirname(ruta: string): string;
}
declare module "node:child_process" {
  export function execSync(orden: string, opciones?: { cwd?: string; encoding?: "utf-8"; stdio?: "pipe" | "ignore" }): string;
}
declare module "node:url" {
  export function fileURLToPath(url: string | URL): string;
}

// `Buffer` solo para crear archivos de prueba con setInputFiles.
declare const Buffer: { from(texto: string): Uint8Array };
