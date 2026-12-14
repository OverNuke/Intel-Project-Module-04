// Mapa de rutas de Ariadna y sus puertas. Cada ruta declara quién entra:
//   "publica": cualquiera (con sesión, Landing y «Inicia sesión» llevan a Inicio);
//   "sesion":  cualquier rol con sesión;
//   un rol:    solo ese rol (otro ve «Sin acceso» en la misma URL).
// Las puertas del cliente ahorran un viaje; la autoridad sigue siendo el backend (401 y 403).
import type { Api, Rol } from "./api/api.ts";
import type { Reloj } from "./core/reloj.ts";
import { navegar, type PantallaMontada, type Parametros, type Ruta } from "./core/router.ts";
import { NOMBRE_PARA_SIN_ACCESO } from "./core/secciones.ts";
import { recordarDestino, sesionActual } from "./core/sesion.ts";
import { fijarTitulo } from "./core/titulo.ts";
import { COMO_MEDIMOS } from "./domain/index.ts";
import { montarEnArmazon } from "./screens/armazon.ts";
import { montarAcceso } from "./screens/acceso.ts";
import { montarComoMedimos } from "./screens/como-medimos.ts";
import { montarChat } from "./screens/chat.ts";
import { montarEquipo } from "./screens/equipo.ts";
import { montarFormulario } from "./screens/formulario.ts";
import { montarInicio } from "./screens/inicio.ts";
import { montarNecesitas } from "./screens/necesitas.ts";
import { montarSupervisor } from "./screens/supervisor.ts";
import { montarTi } from "./screens/ti.ts";
import { montarTickets } from "./screens/tickets.ts";
import { montarDetalle } from "./screens/ticket-detalle.ts";
import { montarLanding } from "./screens/landing.ts";
import { montarSesionCerrada } from "./screens/sesion-cerrada.ts";
import { montarMesa } from "./screens/mesa.ts";
import { montarResultado } from "./screens/mesa-resultado.ts";
import { montarSinAcceso } from "./screens/sin-acceso.ts";

export type Acceso = "publica" | "sesion" | Rol;
type Montar = (contenedor: HTMLElement, params: Parametros) => PantallaMontada | Promise<PantallaMontada>;

interface Definicion {
  patron: string;
  clave: string;
  acceso: Acceso;
  /** Sección del riel que se marca; sin ella (pantallas públicas) no hay armazón. */
  seccion?: string;
  /** Título de la pestaña (Q-44). Sin él: el de la portada. */
  titulo?: string | ((params: Parametros) => string);
  montar: Montar;
}

const VACIA: PantallaMontada = { desmontar: () => undefined };

function aRuta(d: Definicion, api: Api): Ruta {
  return {
    patron: d.patron,
    clave: d.clave,
    titulo: d.titulo,
    async montar(contenedor, params) {
      const sesion = sesionActual();
      if (d.acceso === "publica") {
        // Con sesión, la Landing y «Inicia sesión» no tienen nada que mostrar: se va a Inicio.
        if (sesion && d.seccion === undefined && (d.clave === "landing" || d.clave === "acceso")) {
          navegar("/inicio", { reemplazar: true });
          return VACIA;
        }
        return d.montar(contenedor, params);
      }
      if (!sesion) {
        recordarDestino(location.pathname);
        navegar("/acceso", { reemplazar: true });
        return VACIA;
      }
      const seccion = d.seccion ?? d.clave;
      if (d.acceso !== "sesion" && sesion.rol !== d.acceso) {
        const nombre = NOMBRE_PARA_SIN_ACCESO[seccion];
        fijarTitulo("Sin acceso");
        return montarEnArmazon(contenedor, params, {
          api, sesion, seccion, montar: (c) => montarSinAcceso(c, nombre ? { seccion: nombre, rolNecesario: d.acceso as Rol } : {}),
        });
      }
      return montarEnArmazon(contenedor, params, { api, sesion, seccion, montar: d.montar });
    },
  };
}

export function crearRutas(api: Api, reloj: Reloj): Ruta[] {
  const definiciones: Definicion[] = [
    { patron: "/", clave: "landing", acceso: "publica", montar: (c) => montarLanding(c) },
    { patron: "/acceso", clave: "acceso", titulo: "Inicia sesión", acceso: "publica", montar: (c) => montarAcceso(c, api) },
    { patron: "/como-medimos", clave: "como-medimos", titulo: COMO_MEDIMOS.titulo, acceso: "publica", montar: (c) => montarComoMedimos(c) },
    { patron: "/sesion-cerrada", clave: "sesion-cerrada", titulo: "Cerraste sesión", acceso: "publica", montar: (c) => montarSesionCerrada(c) },
    { patron: "/inicio", clave: "inicio", titulo: "Inicio", acceso: "sesion", montar: (c) => montarInicio(c, api) },
    { patron: "/tickets", clave: "tickets", titulo: "Mis tickets", acceso: "sesion", montar: (c) => montarTickets(c, api) },
    { patron: "/tickets/:id", clave: "ticket", titulo: "Detalle del ticket", seccion: "tickets", acceso: "sesion", montar: (c, p) => montarDetalle(c, p, api) },
    { patron: "/necesitas", clave: "necesitas", titulo: "¿Qué necesitas?", acceso: "sesion", montar: (c) => montarNecesitas(c) },
    { patron: "/equipo", clave: "equipo", titulo: "Mi equipo", acceso: "sesion", montar: (c) => montarEquipo(c) },
    { patron: "/ti", clave: "ti", titulo: "Seguimiento de tickets", acceso: "ti", montar: (c, p) => montarTi(c, p, api) },
    { patron: "/ti/:folio", clave: "ti", titulo: (p) => `Ticket ${p.folio ?? ""}`, acceso: "ti", montar: (c, p) => montarTi(c, p, api) },
    { patron: "/supervisor", clave: "supervisor", titulo: "Seguimiento del agente", acceso: "supervisor", montar: (c) => montarSupervisor(c, api) },
    { patron: "/mesa/solicitudes", clave: "mesa", titulo: "Solicitudes por aprobar", acceso: "ti", montar: (c, p) => montarMesa(c, p, api, reloj) },
    { patron: "/mesa/solicitudes/:id", clave: "mesa", titulo: "Revisar borrador", acceso: "ti", montar: (c, p) => montarMesa(c, p, api, reloj) },
    { patron: "/mesa/solicitudes/:id/resultado", clave: "resultado", titulo: "Resultado de la decisión", seccion: "mesa", acceso: "ti", montar: (c, p) => montarResultado(c, p, api) },
    { patron: "/chat/:hilo", clave: "chat", titulo: "Tu solicitud", seccion: "inicio", acceso: "sesion", montar: (c, p) => montarChat(c, p, api, reloj) },
    { patron: "/formulario/:hilo", clave: "formulario", titulo: "Llenar la solicitud", seccion: "inicio", acceso: "sesion", montar: (c, p) => montarFormulario(c, p, api) },
    { patron: "/sin-acceso", clave: "sin-acceso", titulo: "Sin acceso", seccion: "inicio", acceso: "sesion", montar: (c) => montarSinAcceso(c) },
  ];
  return definiciones.map((d) => aRuta(d, api));
}
