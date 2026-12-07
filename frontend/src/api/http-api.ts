// Cliente real de la Api. La fuente de verdad de rutas, JSON y códigos es `sdd/cambios/006-api-http/spec.md`.
// El servidor sirve la web y la API desde el mismo origen; HTTP Basic de la mesa lo resuelve el navegador.
//
// Sin tiempo límite a propósito: un mensaje puede tardar minutos si el modelo falla (spec §8: no cortar antes de
// 10 minutos). Tampoco se pasa `signal` a `fetch`: cortar la petición no cancela el trabajo del servidor.
import type { Borrador, Hilo, Resultado, Solicitud } from "../domain/index.ts";
import { nuevoUuid } from "../core/uuid.ts";
import type { Api } from "./api.ts";
import { ErrorDeApi } from "./api.ts";

export interface OpcionesApiHttp {
  fetch?: (url: string, init: RequestInit) => Promise<Response>;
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
    if (!respuesta.ok) throw new ErrorDeApi(`La API respondió ${respuesta.status}`);
    try {
      return (await respuesta.json()) as T;
    } catch {
      throw new ErrorDeApi("La API respondió algo que no es JSON");
    }
  }

  const deSolicitud = (id: string) => `mesa/solicitudes/${encodeURIComponent(id)}`;
  const deHilo = (id: string) => `hilos/${encodeURIComponent(id)}`;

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
  };
}
