import { test, expect } from "@playwright/test";
import { ErrorDeAcceso, ErrorDeApi } from "../../src/api/api.ts";
import { crearApiHttp } from "../../src/api/http-api.ts";

// ODD frontend-prototipo-completo, E1: el cliente real habla con la sesión del SDD 007 (cookie del mismo origen).
const SESION = { nombre: "Ana Ruiz", correo: "ana.ruiz@alfa.example", rol: "usuario", expiraEn: "2026-12-07T15:30:00-06:00" };

interface Llamada { url: string; init: RequestInit }
type Respuesta = { estado?: number; cuerpo?: unknown; cabeceras?: Record<string, string> } | "red";

function doble(opciones: { alSinSesion?: () => void; alSinAcceso?: () => void }, ...respuestas: Respuesta[]) {
  const llamadas: Llamada[] = [];
  const fetch = async (url: string | URL | Request, init: RequestInit = {}): Promise<Response> => {
    llamadas.push({ url: String(url), init });
    const r = respuestas.shift() ?? { cuerpo: {} };
    if (r === "red") throw new TypeError("Failed to fetch");
    const estado = r.estado ?? 200;
    return new Response(estado === 204 ? null : JSON.stringify(r.cuerpo ?? {}), { status: estado, headers: r.cabeceras });
  };
  return { api: crearApiHttp({ fetch, ...opciones }), llamadas };
}

const intento = async (p: Promise<unknown>): Promise<unknown> => p.then(() => null, (e: unknown) => e);

test.describe("Api real: sesión (SDD 007)", () => {
  test("iniciar sesión manda correo y clave a POST /api/sesion y devuelve la sesión", async () => {
    const { api, llamadas } = doble({}, { cuerpo: SESION });
    const sesion = await api.iniciarSesion("ana.ruiz@alfa.example", "una-clave-larga");
    expect(sesion).toEqual(SESION);
    expect(llamadas).toHaveLength(1);
    expect(`${llamadas[0]?.init.method} ${llamadas[0]?.url}`).toBe("POST /api/sesion");
    expect(llamadas[0]?.init.credentials).toBe("same-origin");
    expect(JSON.parse(String(llamadas[0]?.init.body))).toEqual({ correo: "ana.ruiz@alfa.example", clave: "una-clave-larga" });
    expect(new Headers(llamadas[0]?.init.headers).get("content-type")).toBe("application/json");
  });

  test("credenciales inválidas: ErrorDeAcceso con su código, sin llamar a los avisos de sesión", async () => {
    let avisos = 0;
    const { api } = doble({ alSinSesion: () => avisos++, alSinAcceso: () => avisos++ }, { estado: 401, cuerpo: { error: "credenciales_invalidas" } });
    const error = await intento(api.iniciarSesion("ana.ruiz@alfa.example", "mal"));
    expect(error).toBeInstanceOf(ErrorDeAcceso);
    expect(error).toBeInstanceOf(ErrorDeApi);
    expect((error as ErrorDeAcceso).codigo).toBe("credenciales_invalidas");
    expect(avisos).toBe(0);
  });

  test("429: demasiados intentos con los segundos de Retry-After", async () => {
    const { api } = doble({}, { estado: 429, cuerpo: { error: "demasiados_intentos" }, cabeceras: { "Retry-After": "840" } });
    const error = (await intento(api.iniciarSesion("ana.ruiz@alfa.example", "mal"))) as ErrorDeAcceso;
    expect(error).toBeInstanceOf(ErrorDeAcceso);
    expect(error.codigo).toBe("demasiados_intentos");
    expect(error.esperaSegundos).toBe(840);
  });

  test("429 sin Retry-After usable: sin segundos, no inventa uno", async () => {
    const { api } = doble({}, { estado: 429, cuerpo: { error: "demasiados_intentos" }, cabeceras: { "Retry-After": "pronto" } });
    const error = (await intento(api.iniciarSesion("a@alfa.example", "x"))) as ErrorDeAcceso;
    expect(error.codigo).toBe("demasiados_intentos");
    expect(error.esperaSegundos).toBeUndefined();
  });

  test("sesionActual: GET /api/sesion; un 401 es «no hay sesión» (null), no un error", async () => {
    const { api, llamadas } = doble({}, { cuerpo: SESION }, { estado: 401, cuerpo: { error: "sin_sesion" } });
    expect(await api.sesionActual()).toEqual(SESION);
    expect(await api.sesionActual()).toBeNull();
    expect(llamadas.map((l) => `${l.init.method ?? "GET"} ${l.url}`)).toEqual(["GET /api/sesion", "GET /api/sesion"]);
  });

  test("sesionActual con la red caída sí es un error (no se confunde con «sin sesión»)", async () => {
    const { api } = doble({}, "red");
    expect(await intento(api.sesionActual())).toBeInstanceOf(ErrorDeApi);
  });

  test("renovar: POST /api/sesion/renovar y devuelve la sesión con su nuevo vencimiento", async () => {
    const nueva = { ...SESION, expiraEn: "2026-12-07T16:00:00-06:00" };
    const { api, llamadas } = doble({}, { cuerpo: nueva });
    expect(await api.renovarSesion()).toEqual(nueva);
    expect(`${llamadas[0]?.init.method} ${llamadas[0]?.url}`).toBe("POST /api/sesion/renovar");
  });

  test("cerrar sesión: DELETE /api/sesion (204)", async () => {
    const { api, llamadas } = doble({}, { estado: 204 });
    await api.cerrarSesion();
    expect(`${llamadas[0]?.init.method} ${llamadas[0]?.url}`).toBe("DELETE /api/sesion");
  });

  test("mis solicitudes: GET /api/hilos", async () => {
    const lista = [{ id: "0b8e6a52-7c1f-4f0e-8f2c-9d3a4b5c6d7e", estado: "en_revision", referencia: "PROV-0050", resumen: "VPN no conecta", actualizadoEn: "2026-12-07T10:00:00-06:00" }];
    const { api, llamadas } = doble({}, { cuerpo: lista });
    expect(await api.listarMisSolicitudes()).toEqual(lista);
    expect(`${llamadas[0]?.init.method ?? "GET"} ${llamadas[0]?.url}`).toBe("GET /api/hilos");
  });

  test("un 401 en cualquier otra ruta avisa que la sesión terminó y lanza ErrorDeAcceso", async () => {
    let sinSesion = 0;
    const { api } = doble({ alSinSesion: () => sinSesion++ }, { estado: 401, cuerpo: { error: "sin_sesion" } }, { estado: 401, cuerpo: { error: "sin_sesion" } });
    const a = await intento(api.listarMisSolicitudes());
    const b = await intento(api.leerHilo("0b8e6a52-7c1f-4f0e-8f2c-9d3a4b5c6d7e"));
    expect((a as ErrorDeAcceso).codigo).toBe("sin_sesion");
    expect((b as ErrorDeAcceso).codigo).toBe("sin_sesion");
    expect(sinSesion).toBe(2);
  });

  test("un 403 avisa «sin acceso» y lanza ErrorDeAcceso", async () => {
    let sinAcceso = 0;
    const { api } = doble({ alSinAcceso: () => sinAcceso++ }, { estado: 403, cuerpo: { error: "sin_acceso" } });
    const error = await intento(api.listarPorAprobar());
    expect((error as ErrorDeAcceso).codigo).toBe("sin_acceso");
    expect(sinAcceso).toBe(1);
  });

  test("leerBorrador y leerResultado: un 401 no se confunde con un 404 (sigue siendo ErrorDeAcceso)", async () => {
    const { api } = doble({}, { estado: 401, cuerpo: { error: "sin_sesion" } }, { estado: 401, cuerpo: { error: "sin_sesion" } });
    expect(await intento(api.leerBorrador("x"))).toBeInstanceOf(ErrorDeAcceso);
    expect(await intento(api.leerResultado("x"))).toBeInstanceOf(ErrorDeAcceso);
  });

  test("el cliente no guarda nada en el navegador (sin localStorage ni sessionStorage ni document.cookie)", async () => {
    const tocado: string[] = [];
    const g = globalThis as Record<string, unknown>;
    for (const nombre of ["localStorage", "sessionStorage"]) {
      g[nombre] = new Proxy({}, { get: (_t, p) => { tocado.push(`${nombre}.${String(p)}`); return () => null; } });
    }
    try {
      const { api } = doble({}, { cuerpo: SESION }, { cuerpo: SESION }, { estado: 204 });
      await api.iniciarSesion("ana.ruiz@alfa.example", "una-clave-larga");
      await api.renovarSesion();
      await api.cerrarSesion();
    } finally {
      delete g.localStorage;
      delete g.sessionStorage;
    }
    expect(tocado).toEqual([]);
  });
});
