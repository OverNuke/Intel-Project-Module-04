import { defineConfig } from "@playwright/test";

// Se usa el Chrome instalado en el equipo (channel: "chrome"): no hace falta `playwright install`.
// La zona horaria es fija porque las fechas límite se muestran en hora de la Ciudad de México.
export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  reporter: "list",
  use: {
    baseURL: "http://localhost:5173",
    channel: "chrome",
    locale: "es-MX",
    timezoneId: "America/Mexico_City",
  },
  webServer: {
    command: "npm run dev",
    url: "http://localhost:5173",
    reuseExistingServer: true,
    timeout: 60_000,
  },
});
