// Cliente real de la Api. La fuente de verdad de rutas, JSON y códigos es la spec 006-api-http (fuera del repo; resumen en frontend/docs/api-contract.md).
// El servidor sirve la web y la API desde el mismo origen. La identidad es una cookie de sesión HttpOnly (SDD 007):
// el código no la lee ni la guarda; solo manda `credentials: "same-origin"`.
//
// Sin tiempo límite a propósito: un mensaje puede tardar minutos si el modelo falla (spec §8: no cortar antes de
// 10 minutos). Tampoco se pasa `signal` a `fetch`: cortar la petición no cancela el trabajo del servidor.
import type { Borrador, Hilo, Resultado, ResultadoDeCierre, Solicitud, TicketDetalle, TicketResumen } from "../domain/index.ts";
import { nuevoUuid } from "../core/uuid.ts";
import type { Api, Sesion, SolicitudPropia } from "./api.ts";
import { ErrorDeAcceso, ErrorDeApi } from "./api.ts";

export interface OpcionesApiHttp {
  fetch?: (url: string, init: RequestInit) => Promise<Response>;
  /** Se llama cuando una ruta que no es de inicio de sesión responde 401: la sesión terminó. */
  alSinSesion?: () => void;
  /** Se llama cuando la API responde 403: la cuenta no tiene acceso a eso. */
  alSinAcceso?: () => void;
}

export function crearApiHttp(opciones: OpcionesApiHttp = {}): Api {
  // `fetch` suelto pierde su `this` en el navegador: se llama a través de una función.
  const red = opciones.fetch ?? ((url: string, init: RequestInit) => fetch(url, init));
  /** Mensaje de cada hilo que todavía no tiene respuesta: al reintentarlo se repite su id (BR-7, FR-26). */
  const pendientes = new Map<string, { texto: string; idMensaje: string }>();
  /** Respuesta del último POST de cada solicitud: `/resultado` no devuelve `ya_decidida` (spec, diferencia 3). */
  const resultados = new Map<string, Resultado>();

  async function pedir(ruta: string, init: RequestInit = {}): Promise<Response> {
    try {
      return await red(`/api/${ruta}`, { credentials: "same-origin", ...init });
    } catch {
      throw new ErrorDeApi("No hubo conexión con la API");
    }
  }

  async function json<T>(respuesta: Response): Promise<T> {
    if (respuesta.status === 401) {
      opciones.alSinSesion?.();
      throw new ErrorDeAcceso(`La API respondió ${respuesta.status}`, "sin_sesion");
    }
    if (respuesta.status === 403) {
      opciones.alSinAcceso?.();
      throw new ErrorDeAcceso(`La API respondió ${respuesta.status}`, "sin_acceso");
    }
    if (!respuesta.ok) {
      // Solo se lee el código corto de error (`{"error": "hilo_interrumpido"}`), nunca otro texto del cuerpo.
      const cuerpo: unknown = await respuesta.json().catch(() => null);
      const codigo = typeof cuerpo === "object" && cuerpo !== null && "error" in cuerpo ? (cuerpo as { error: unknown }).error : undefined;
      throw new ErrorDeApi(`La API respondió ${respuesta.status}`, typeof codigo === "string" && /^[a-z_]{1,40}$/.test(codigo) ? codigo : undefined);
    }
    try {
      return (await respuesta.json()) as T;
    } catch {
      throw new ErrorDeApi("La API respondió algo que no es JSON");
    }
  }

  const deSolicitud = (id: string) => `mesa/solicitudes/${encodeURIComponent(id)}`;
  const deHilo = (id: string) => `hilos/${encodeURIComponent(id)}`;
  const deTicket = (folio: string) => `mesa/tickets/${encodeURIComponent(folio)}`;

  async function decidir(id: string, accion: "aprobar" | "rechazar"): Promise<Resultado> {
    const resultado = await json<Resultado>(await pedir(`${deSolicitud(id)}/${accion}`, { method: "POST" }));
    resultados.set(id, resultado);
    return resultado;
  }

  return {
    // La spec no tiene `detener` ni `adjuntar`, y el id del hilo debe ser un UUID.
    capacidades: { detener: false, adjuntar: false, hiloConUuid: true },
    async listarPorAprobar() {
      return json<Solicitud[]>(await pedir("mesa/solicitudes"));
    },
    async leerBorrador(id) {
      const respuesta = await pedir(deSolicitud(id));
      // 404: no existe, ya se decidió o venció.
      return respuesta.status === 404 ? null : json<Borrador>(respuesta);
    },
    aprobar: (id) => decidir(id, "aprobar"),
    rechazar: (id) => decidir(id, "rechazar"),
    async leerResultado(id) {
      const guardado = resultados.get(id);
      if (guardado) return guardado;
      const respuesta = await pedir(`${deSolicitud(id)}/resultado`);
      // 404: `sin_decision` o `no_existe`. En los dos casos no hay resultado que mostrar.
      return respuesta.status === 404 ? null : json<Resultado>(respuesta);
    },
    async leerHilo(hilo) {
      return json<Hilo>(await pedir(deHilo(hilo)));
    },
    async enviarMensaje(hilo, texto) {
      const previo = pendientes.get(hilo);
      const idMensaje = previo?.texto === texto ? previo.idMensaje : nuevoUuid();
      pendientes.set(hilo, { texto, idMensaje });
      const respuesta = await json<Hilo>(
        await pedir(`${deHilo(hilo)}/mensajes`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ id_mensaje: idMensaje, texto }),
        }),
      );
      pendientes.delete(hilo);
      return respuesta;
    },
    async detener() {
      throw new ErrorDeApi("El servidor no puede detener una respuesta en curso");
    },
    async adjuntar() {
      throw new ErrorDeApi("El servidor no recibe adjuntos");
    },
    async iniciarSesion(correo, clave) {
      const respuesta = await pedir("sesion", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ correo, clave }),
      });
      // Aquí un 401 es «correo o clave incorrectos», no «la sesión terminó»: no se avisa a nadie.
      if (respuesta.status === 401) throw new ErrorDeAcceso("Correo o clave incorrectos", "credenciales_invalidas");
      if (respuesta.status === 429) {
        const espera = respuesta.headers.get("Retry-After") ?? "";
        throw new ErrorDeAcceso("Demasiados intentos", "demasiados_intentos", /^\d+$/.test(espera) ? Number(espera) : undefined);
      }
      return json<Sesion>(respuesta);
    },
    async sesionActual() {
      const respuesta = await pedir("sesion");
      return respuesta.status === 401 ? null : json<Sesion>(respuesta);
    },
    async renovarSesion() {
      return json<Sesion>(await pedir("sesion/renovar", { method: "POST" }));
    },
    async cerrarSesion() {
      const respuesta = await pedir("sesion", { method: "DELETE" });
      // 401: ya no había sesión; el resultado que se quería es el mismo.
      if (respuesta.status === 401 || respuesta.status === 204) return;
      if (!respuesta.ok) throw new ErrorDeApi(`La API respondió ${respuesta.status}`);
    },
    async listarMisSolicitudes() {
      return json<SolicitudPropia[]>(await pedir("hilos"));
    },
    async listarTickets() {
      return json<TicketResumen[]>(await pedir("mesa/tickets"));
    },
    async leerTicket(folio) {
      const respuesta = await pedir(deTicket(folio));
      return respuesta.status === 404 ? null : json<TicketDetalle>(respuesta);
    },
    async cerrarTicket(folio, solucion): Promise<ResultadoDeCierre> {
      const respuesta = await pedir(`${deTicket(folio)}/cerrar`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ solucion }),
      });
      // Los dos rechazos que la pantalla sabe contar; el resto es un error.
      if (respuesta.status === 409) return { tipo: "ya_cerrado" };
      if (respuesta.status === 422) return { tipo: "solucion_invalida" };
      return { tipo: "cerrado", ticket: await json<TicketDetalle>(respuesta) };
    },
  };
}
