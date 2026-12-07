import "./ds/ticketguia/tokens.css";
import "./ds/ticketguia/components/bundle.css";
import "./ds/ticketguia-ext/oscuro.css";
import "./styles/tokens-ext.css";
import "./styles/app.css";

import type { Api } from "./api/api.ts";
import { crearApiHttp } from "./api/http-api.ts";
import type { Escenario } from "./api/mock-api.ts";
import { instalarSprite } from "./core/icono.ts";
import { relojReal } from "./core/reloj.ts";
import { iniciarRouter, navegar, type Ruta } from "./core/router.ts";
import { aplicarTema } from "./core/tema.ts";
import { esUuid, nuevoUuid } from "./core/uuid.ts";
import { montarChat } from "./screens/chat.ts";
import { montarMesa } from "./screens/mesa.ts";
import { montarResultado } from "./screens/mesa-resultado.ts";

// Producción usa siempre el cliente real. En desarrollo (y en las pruebas) se usa el simulado, con
// `?escenario=normal|vacia|error|lento|tarde|ya-decidida`; `?api=real` fuerza el real. Con `import.meta.env.DEV`
// falso, este bloque y el módulo del simulado (con sus datos de ejemplo) salen del paquete.
async function elegirApi(): Promise<Api> {
  if (import.meta.env.DEV) {
    const consulta = new URLSearchParams(location.search);
    if (consulta.get("api") !== "real") {
      const { crearApiSimulada, ESCENARIOS } = await import("./api/mock-api.ts");
      const pedido = consulta.get("escenario") as Escenario;
      return crearApiSimulada({ reloj: relojReal, escenario: ESCENARIOS.includes(pedido) ? pedido : "normal" });
    }
  }
  return crearApiHttp();
}

const api = await elegirApi();

aplicarTema();
instalarSprite();

const rutas: Ruta[] = [
  { patron: "/mesa/solicitudes", clave: "mesa", montar: (c, p) => montarMesa(c, p, api, relojReal) },
  { patron: "/mesa/solicitudes/:id", clave: "mesa", montar: (c, p) => montarMesa(c, p, api, relojReal) },
  { patron: "/mesa/solicitudes/:id/resultado", clave: "resultado", montar: (c, p) => montarResultado(c, p, api) },
  { patron: "/chat/:hilo", clave: "chat", montar: (c, p) => montarChat(c, p, api, relojReal) },
];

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
  if (location.pathname === "/") navegar("/mesa/solicitudes", { reemplazar: true });
  // `/chat`, `/chat/nuevo` o cualquier id que no sea UUID: hilo nuevo, con su id en la URL.
  const chat = /^\/chat(?:\/([^/]*))?\/?$/.exec(location.pathname);
  if (api.capacidades.hiloConUuid && chat && !esUuid(chat[1] ?? "")) navegar(`/chat/${nuevoUuid()}`, { reemplazar: true });
  iniciarRouter(raiz, rutas);
}
