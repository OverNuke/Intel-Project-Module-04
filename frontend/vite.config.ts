import { defineConfig } from "vite";

// SPA con enrutado en el cliente: el servidor devuelve index.html para cualquier ruta.
export default defineConfig({
  appType: "spa",
  // `?api=real` en desarrollo: la API de la spec 006 en el 8080. `changeOrigin: false` para que aprobar no dé 403.
  server: { port: 5173, strictPort: true, proxy: { "/api/": { target: "http://localhost:8080", changeOrigin: false } } },
  preview: { port: 4173, strictPort: true },
  build: { target: "es2022" },
});
