import { defineConfig } from "vite";

// SPA con enrutado en el cliente: el servidor devuelve index.html para cualquier ruta.
export default defineConfig({
  appType: "spa",
  server: { port: 5173, strictPort: true },
  preview: { port: 4173, strictPort: true },
  build: { target: "es2022" },
});
