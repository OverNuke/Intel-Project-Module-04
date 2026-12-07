import "./ds/ticketguia/tokens.css";
import "./ds/ticketguia/components/bundle.css";
import "./ds/ticketguia-ext/oscuro.css";
import "./styles/tokens-ext.css";
import "./styles/app.css";

import { crearApiSimulada, ESCENARIOS, type Escenario } from "./api/mock-api.ts";
import { instalarSprite } from "./core/icono.ts";
import { relojReal } from "./core/reloj.ts";
import { iniciarRouter, navegar, type Ruta } from "./core/router.ts";
import { aplicarTema } from "./core/tema.ts";
import { montarChat } from "./screens/chat.ts";
import { montarMesa } from "./screens/mesa.ts";
import { montarResultado } from "./screens/mesa-resultado.ts";

// El cliente de datos es el simulado (`?escenario=normal|vacia|error|lento|tarde|ya-decidida`) hasta que
// exista el backend: solo cambia esta línea (frontend/docs/api-contract.md).
const pedido = new URLSearchParams(location.search).get("escenario");
const escenario = ESCENARIOS.includes(pedido as Escenario) ? (pedido as Escenario) : "normal";
const api = crearApiSimulada({ reloj: relojReal, escenario });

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
  iniciarRouter(raiz, rutas);
}
