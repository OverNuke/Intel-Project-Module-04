import "./ds/ticketguia/tokens.css";
import "./ds/ticketguia/components/bundle.css";
import "./ds/ticketguia-ext/oscuro.css";
import "./styles/tokens-ext.css";
import "./styles/app.css";

import type { Api } from "./api/api.ts";
import { crearApiHttp } from "./api/http-api.ts";
import type { Escenario, RolInicial } from "./api/mock-api.ts";
import { instalarSprite } from "./core/icono.ts";
import { relojReal } from "./core/reloj.ts";
import { instalarCierreDeTooltips } from "./core/tooltip.ts";
import { iniciarRouter, instalarEnlaces, navegar, type Ruta } from "./core/router.ts";
import { fijarSesion, marcarExpirada, recordarDestino } from "./core/sesion.ts";
import { iniciarVigilancia } from "./core/vigilancia.ts";
import { montarNoEncontrada } from "./screens/no-encontrada.ts";
import { crearAvisoDeSesion } from "./screens/aviso-sesion.ts";
import { aplicarTema } from "./core/tema.ts";
import { esUuid, nuevoUuid } from "./core/uuid.ts";
import { crearRutas } from "./rutas.ts";

// Producción usa siempre el cliente real. En desarrollo (y en las pruebas) se usa el simulado, con
// `?escenario=normal|vacia|error|lento|tarde|ya-decidida|sin-sesion|sin-acceso|bloqueada` y `?rol=usuario|ti|
// supervisor|ninguno` (quién tiene sesión al abrir; por omisión TI); `?api=real` fuerza el real. Con
// `import.meta.env.DEV` falso, este bloque y el módulo del simulado (con sus datos de ejemplo) salen del paquete.
/** La API respondió 401 en una pantalla de datos: la sesión terminó. Se explica una vez en «Inicia sesión». */
function sesionTerminada(): void {
  fijarSesion(null);
  marcarExpirada();
  recordarDestino(location.pathname);
  navegar("/acceso", { reemplazar: true });
}
/** La API respondió 403: la cuenta no entra a eso. */
function sinAcceso(): void {
  navegar("/sin-acceso", { reemplazar: true });
}

async function elegirApi(): Promise<Api> {
  const avisos = { alSinSesion: sesionTerminada, alSinAcceso: sinAcceso };
  if (import.meta.env.DEV) {
    const consulta = new URLSearchParams(location.search);
    if (consulta.get("api") !== "real") {
      const { crearApiSimulada, ESCENARIOS, ROLES_INICIALES } = await import("./api/mock-api.ts");
      const pedido = consulta.get("escenario") as Escenario;
      const rol = consulta.get("rol") as RolInicial;
      return crearApiSimulada({
        reloj: relojReal,
        escenario: ESCENARIOS.includes(pedido) ? pedido : "normal",
        rol: ROLES_INICIALES.includes(rol) ? rol : "ti",
        // `?vida=300`: la sesión simulada dura 300 s (para probar el aviso sin esperar media hora).
        ...(Number(consulta.get("vida")) > 0 ? { vidaDeSesionMs: Number(consulta.get("vida")) * 1000 } : {}),
        ...avisos,
      });
    }
  }
  return crearApiHttp(avisos);
}

const api = await elegirApi();
// ¿Hay sesión? Sin ella (o sin red) la app abre sin sesión y las puertas llevan a «Inicia sesión».
fijarSesion(await api.sesionActual().catch(() => null));

aplicarTema();
instalarSprite();

const rutas: Ruta[] = crearRutas(api, relojReal);

// Galería de componentes: solo en desarrollo. Con `import.meta.env.DEV` falso (producción) este bloque, y con él
// el módulo importado, se elimina del paquete.
if (import.meta.env.DEV) {
  rutas.push({
    patron: "/dev/galeria",
    clave: "galeria",
    montar: async (c) => (await import("./screens/galeria.ts")).montarGaleria(c, api),
  });
}

const raiz = document.getElementById("app");
if (raiz) {
  instalarEnlaces();
  instalarCierreDeTooltips();
  const salir = async (): Promise<void> => {
    try {
      await api.cerrarSesion();
    } catch {
      // Igual se sale: la cookie vence sola por inactividad (SDD 007).
    }
    fijarSesion(null);
    navegar("/sesion-cerrada");
  };
  const aviso = crearAvisoDeSesion({ api, reloj: relojReal, raiz, alCerrarSesion: () => void salir() });
  iniciarVigilancia({
    reloj: relojReal,
    alCambiar: () => aviso.cerrar(),
    alAvisar: (sesion) => aviso.mostrar(sesion),
    alVencer: () => {
      // El servidor manda: si todavía hay sesión (otra pestaña la renovó), se toma su nuevo vencimiento.
      void api.sesionActual().then((s) => (s ? fijarSesion(s) : sesionTerminada()), () => sesionTerminada());
    },
  });

  // `/chat`, `/chat/nuevo` o cualquier id que no sea UUID: hilo nuevo, con su id en la URL.
  const chat = /^\/chat(?:\/([^/]*))?\/?$/.exec(location.pathname);
  if (api.capacidades.hiloConUuid && chat && !esUuid(chat[1] ?? "")) navegar(`/chat/${nuevoUuid()}`, { reemplazar: true });
  iniciarRouter(raiz, rutas, { patron: "*", clave: "no-encontrada", montar: (c) => montarNoEncontrada(c) });
}
