import { test, expect } from "@playwright/test";
import { ErrorDeApi, ErrorDeFormulario } from "../../src/api/api.ts";
import { crearApiHttp } from "../../src/api/http-api.ts";
import { esUuid, nuevoUuid } from "../../src/core/uuid.ts";

const HILO = "0b8e6a52-7c1f-4f0e-8f2c-9d3a4b5c6d7e";
const SOLICITUD = "3d2f0c11-5a9b-4e7d-9c62-1f8a0b7e4d23";

interface Llamada {
  url: string;
  init: RequestInit;
}

/** `fetch` falso: anota cada llamada y responde en orden lo que se le dio. `"red"` = falla de red. */
function doble(...respuestas: Array<{ estado?: number; cuerpo?: unknown; crudo?: string } | "red">) {
  const llamadas: Llamada[] = [];
  const fetch = async (url: string | URL | Request, init: RequestInit = {}): Promise<Response> => {
    llamadas.push({ url: String(url), init });
    const r = respuestas.shift() ?? { cuerpo: {} };
    if (r === "red") throw new TypeError("Failed to fetch");
    return new Response(r.crudo ?? JSON.stringify(r.cuerpo ?? {}), { status: r.estado ?? 200 });
  };
  return { api: crearApiHttp({ fetch }), llamadas };
}

const idDeMensaje = (l: Llamada | undefined): string => (JSON.parse(String(l?.init.body)) as { id_mensaje: string }).id_mensaje;
const hilo = { id: HILO, estado: "seguimiento", mensajes: [], opciones: [], datos: { extensionEmergencias: "100" } };

test.describe("Api real: rutas de la spec 006", () => {
  test("cada operación pide su ruta, con las credenciales del mismo origen y sin tiempo límite", async () => {
    const { api, llamadas } = doble({ cuerpo: [] }, { cuerpo: {} }, { cuerpo: { tipo: "aprobada", folio: "F" } }, { cuerpo: { tipo: "rechazada" } }, { cuerpo: hilo }, { cuerpo: hilo });
    await api.listarPorAprobar();
    await api.leerBorrador(SOLICITUD);
    await api.aprobar(SOLICITUD);
    await api.rechazar(SOLICITUD);
    await api.leerHilo(HILO);
    await api.enviarMensaje(HILO, "No conecta la VPN", { signal: new AbortController().signal });
    expect(llamadas.map((l) => `${l.init.method ?? "GET"} ${l.url}`)).toEqual([
      "GET /api/mesa/solicitudes",
      `GET /api/mesa/solicitudes/${SOLICITUD}`,
      `POST /api/mesa/solicitudes/${SOLICITUD}/aprobar`,
      `POST /api/mesa/solicitudes/${SOLICITUD}/rechazar`,
      `GET /api/hilos/${HILO}`,
      `POST /api/hilos/${HILO}/mensajes`,
    ]);
    expect(llamadas.map((l) => l.init.credentials)).toEqual(Array(6).fill("same-origin"));
    expect(llamadas.map((l) => l.init.signal ?? null)).toEqual(Array(6).fill(null));
    expect(llamadas[2]?.init.body ?? null).toBeNull();
    const cuerpo = JSON.parse(String(llamadas[5]?.init.body)) as Record<string, string>;
    expect(Object.keys(cuerpo).sort()).toEqual(["id_mensaje", "texto"]);
    expect(cuerpo.texto).toBe("No conecta la VPN");
    expect(esUuid(cuerpo.id_mensaje ?? "")).toBe(true);
    expect(new Headers(llamadas[5]?.init.headers).get("content-type")).toBe("application/json");
  });

  test("un id con barras no puede cambiar de ruta", async () => {
    const { api, llamadas } = doble({ cuerpo: {} });
    await api.leerBorrador("../x/y");
    expect(llamadas[0]?.url).toBe("/api/mesa/solicitudes/..%2Fx%2Fy");
  });
});

test.describe("Api real: errores", () => {
  for (const estado of [401, 403, 409, 422, 429, 500]) {
    test(`${estado} es un ErrorDeApi`, async () => {
      const { api } = doble({ estado, cuerpo: { error: "x" } }, { estado, cuerpo: { error: "x" } }, { estado, cuerpo: { error: "x" } });
      await expect(api.listarPorAprobar()).rejects.toBeInstanceOf(ErrorDeApi);
      await expect(api.aprobar(SOLICITUD)).rejects.toBeInstanceOf(ErrorDeApi);
      await expect(api.enviarMensaje(HILO, "hola")).rejects.toBeInstanceOf(ErrorDeApi);
    });
  }

  test("una falla de red o un cuerpo que no es JSON son un ErrorDeApi", async () => {
    const { api } = doble("red", { crudo: "<!doctype html>" });
    await expect(api.listarPorAprobar()).rejects.toBeInstanceOf(ErrorDeApi);
    await expect(api.leerHilo(HILO)).rejects.toBeInstanceOf(ErrorDeApi);
  });

  test("404: el borrador no existe es null, pero decidir o leer la lista falla", async () => {
    const { api } = doble({ estado: 404, cuerpo: { error: "no_existe" } }, { estado: 404, cuerpo: { error: "no_existe" } }, { estado: 404, cuerpo: { error: "no_existe" } });
    expect(await api.leerBorrador(SOLICITUD)).toBeNull();
    await expect(api.aprobar(SOLICITUD)).rejects.toBeInstanceOf(ErrorDeApi);
    await expect(api.listarPorAprobar()).rejects.toBeInstanceOf(ErrorDeApi);
  });

  test("el resultado: sin_decision y no_existe son null; lo demás falla", async () => {
    const { api } = doble({ estado: 404, cuerpo: { error: "sin_decision" } }, { estado: 404, cuerpo: { error: "no_existe" } }, { estado: 401 });
    expect(await api.leerResultado(SOLICITUD)).toBeNull();
    expect(await api.leerResultado(SOLICITUD)).toBeNull();
    await expect(api.leerResultado(SOLICITUD)).rejects.toBeInstanceOf(ErrorDeApi);
  });
});

test.describe("Api real: ids de mensaje (idempotencia)", () => {
  test("reintentar el mismo texto repite el id; tras responder, el siguiente es nuevo", async () => {
    const { api, llamadas } = doble("red", { estado: 500 }, { cuerpo: hilo }, { cuerpo: hilo });
    await expect(api.enviarMensaje(HILO, "hola")).rejects.toThrow();
    await expect(api.enviarMensaje(HILO, "hola")).rejects.toThrow();
    await api.enviarMensaje(HILO, "hola");
    await api.enviarMensaje(HILO, "hola");
    const ids = llamadas.map(idDeMensaje);
    expect(new Set(ids.slice(0, 3)).size).toBe(1);
    expect(ids[3]).not.toBe(ids[0]);
  });

  test("otro texto u otro hilo tienen otro id", async () => {
    const { api, llamadas } = doble("red", "red", "red");
    await expect(api.enviarMensaje(HILO, "hola")).rejects.toThrow();
    await expect(api.enviarMensaje(HILO, "adiós")).rejects.toThrow();
    await expect(api.enviarMensaje(SOLICITUD, "adiós")).rejects.toThrow();
    expect(new Set(llamadas.map(idDeMensaje)).size).toBe(3);
  });
});

test.describe("Api real: resultado de la decisión", () => {
  test("lo que respondió el POST se sirve en el resultado sin volver a pedirlo (spec, diferencia 3)", async () => {
    const ya = { tipo: "ya_decidida", decision: "rechazada", cuando: "Hoy · 10:42, desde la mesa de TI" };
    const { api, llamadas } = doble({ cuerpo: ya });
    await api.aprobar(SOLICITUD);
    expect(await api.leerResultado(SOLICITUD)).toEqual(ya);
    expect(llamadas).toHaveLength(1);
  });
});

test.describe("Api real: lo que el servidor no tiene", () => {
  test("no se puede detener ni adjuntar, y no se pide nada", async () => {
    const { api, llamadas } = doble();
    expect(api.capacidades).toEqual({ detener: false, adjuntar: false, hiloConUuid: true });
    await expect(api.detener(HILO)).rejects.toBeInstanceOf(ErrorDeApi);
    await expect(api.adjuntar(HILO, { name: "a.png", type: "image/png", size: 1 })).rejects.toBeInstanceOf(ErrorDeApi);
    expect(llamadas).toHaveLength(0);
  });
});

test.describe("UUID", () => {
  test("sin `crypto.randomUUID` (http en una IP de la red) también sale un UUID v4", () => {
    const sinRandomUuid = { getRandomValues: (bytes: Uint8Array<ArrayBuffer>) => crypto.getRandomValues(bytes) };
    const id = nuevoUuid(sinRandomUuid);
    expect(id).toMatch(/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
    expect(nuevoUuid(sinRandomUuid)).not.toBe(id);
    expect(esUuid(nuevoUuid())).toBe(true);
    expect(esUuid("en-revision")).toBe(false);
  });
});

test.describe("Api real: tickets de TI (spec 008)", () => {
  const FOLIO = "ALFA-TI-2026-000001";

  test("lista, detalle y cierre piden sus rutas; el cierre manda solo la solución", async () => {
    const { api, llamadas } = doble({ cuerpo: [] }, { cuerpo: { folio: FOLIO } }, { cuerpo: { folio: FOLIO, estado: "cerrado" } });
    await api.listarTickets();
    await api.leerTicket(FOLIO);
    const r = await api.cerrarTicket(FOLIO, "Se reinició el servicio.");
    expect(llamadas.map((l) => `${l.init.method ?? "GET"} ${l.url}`)).toEqual([
      "GET /api/mesa/tickets",
      `GET /api/mesa/tickets/${FOLIO}`,
      `POST /api/mesa/tickets/${FOLIO}/cerrar`,
    ]);
    expect(llamadas.map((l) => l.init.credentials)).toEqual(Array(3).fill("same-origin"));
    expect(JSON.parse(String(llamadas[2]?.init.body))).toEqual({ solucion: "Se reinició el servicio." });
    expect(new Headers(llamadas[2]?.init.headers).get("content-type")).toBe("application/json");
    expect(r).toEqual({ tipo: "cerrado", ticket: { folio: FOLIO, estado: "cerrado" } });
  });

  test("un folio con barras no puede cambiar de ruta y un 404 al leer es null", async () => {
    const { api, llamadas } = doble({ estado: 404, cuerpo: { error: "no_existe" } });
    expect(await api.leerTicket("../x/y")).toBeNull();
    expect(llamadas[0]?.url).toBe("/api/mesa/tickets/..%2Fx%2Fy");
  });

  test("409 es «ya cerrado» y 422 es «solución inválida»; el resto es un ErrorDeApi", async () => {
    const { api } = doble({ estado: 409, cuerpo: { error: "ya_cerrado" } }, { estado: 422, cuerpo: { error: "entrada_invalida" } }, { estado: 404 }, { estado: 500 }, "red");
    expect(await api.cerrarTicket(FOLIO, "abc")).toEqual({ tipo: "ya_cerrado" });
    expect(await api.cerrarTicket(FOLIO, "abc")).toEqual({ tipo: "solucion_invalida" });
    for (let i = 0; i < 3; i++) await expect(api.cerrarTicket(FOLIO, "abc")).rejects.toBeInstanceOf(ErrorDeApi);
  });
});

test.describe("Api real: formulario manual (SDD 015)", () => {
  const datos = { categoria: "Red y VPN", subcategoria: "VPN", valores: { que_ocurre: "No conecta" } };

  test("manda solo las claves del contrato y repite los dos ids al reintentar lo mismo", async () => {
    const { api, llamadas } = doble("red", { cuerpo: hilo }, { cuerpo: hilo });
    await expect(api.enviarFormulario(HILO, datos)).rejects.toBeInstanceOf(ErrorDeApi);
    await api.enviarFormulario(HILO, datos);
    await api.enviarFormulario(HILO, datos);
    const [primera, reintento, otra] = llamadas.map((l) => ({ url: l.url, cuerpo: JSON.parse(String(l.init.body)) as Record<string, unknown> }));
    expect(Object.keys(primera!.cuerpo).sort()).toEqual(["categoria", "hilo_origen", "id_mensaje", "subcategoria", "valores"]);
    expect(primera!.cuerpo.hilo_origen).toBe(HILO);
    expect(esUuid(String(primera!.url.split("/")[3]))).toBe(true);
    expect(primera!.url).toMatch(/^\/api\/hilos\/[0-9a-f-]+\/formulario$/);
    expect(reintento).toEqual(primera);
    expect(otra!.url).not.toBe(primera!.url); // already delivered: a new request gets new ids
    expect(otra!.cuerpo.id_mensaje).not.toBe(primera!.cuerpo.id_mensaje);
  });

  test("de un 422 solo conserva el código y los nombres de campo", async () => {
    const { api } = doble({ estado: 422, cuerpo: { error: "faltan_datos", campos: ["sistema_operativo", "<b>"], detalle: "x" } });
    const error = (await api.enviarFormulario(HILO, datos).catch((e: unknown) => e)) as ErrorDeFormulario;
    expect(error).toBeInstanceOf(ErrorDeFormulario);
    expect([error.codigoServidor, error.campos]).toEqual(["faltan_datos", ["sistema_operativo"]]);
  });

  test("pide el catálogo", async () => {
    const { api, llamadas } = doble({ cuerpo: { categorias: [], generales: [], largoDeCampo: 100 } });
    await api.leerCatalogo();
    expect(llamadas[0]?.url).toBe("/api/catalogo");
  });
});

test.describe("Api real: aprobar un borrador manual (SDD 015)", () => {
  test("solo manda cuerpo cuando TI fija impacto y urgencia", async () => {
    const { api, llamadas } = doble({ cuerpo: { tipo: "aprobada", folio: "F" } }, { cuerpo: { tipo: "transferida" } });
    await api.aprobar(SOLICITUD);
    expect(await api.aprobar(SOLICITUD, { impacto: "Alto", urgencia: "Alta" })).toEqual({ tipo: "transferida" });
    expect(llamadas[0]?.init.body).toBeUndefined();
    expect(JSON.parse(String(llamadas[1]?.init.body))).toEqual({ impacto: "Alto", urgencia: "Alta" });
    expect(await api.leerResultado(SOLICITUD)).toEqual({ tipo: "transferida" });
  });
});

test("las cifras del supervisor se piden a su ruta con la cookie", async () => {
  const { api, llamadas } = doble({ cuerpo: { terminadas: 0 } });
  await expect(api.leerMetricas()).resolves.toEqual({ terminadas: 0 });
  expect(llamadas.map((l) => `${l.init.method ?? "GET"} ${l.url}`)).toEqual(["GET /api/supervisor/metricas"]);
  expect(llamadas[0]?.init.credentials).toBe("same-origin");
});
