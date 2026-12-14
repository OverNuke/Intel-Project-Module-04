import { test, expect } from "@playwright/test";
import { crearApiSimulada } from "../../src/api/mock-api.ts";
import { MINUTO_MS, HORA_MS } from "../../src/domain/sla.ts";

const AHORA = Date.parse("2026-12-06T09:08:00-06:00");
const reloj = { ahora: () => AHORA };
const api = (escenario?: Parameters<typeof crearApiSimulada>[0] extends infer O ? (O extends { escenario?: infer E } ? E : never) : never) =>
  crearApiSimulada({ reloj, escenario, latenciaMs: 0 });

// Esto es un doble de prueba del backend (Q-21 y L4 del registro de la tarea frontend-v1, fuera del repo):
// no implementa BR-11 ni FR-25, solo permite ejercitar el frontend.
test.describe("Api simulada: solicitudes por aprobar", () => {
  test("seis borradores, el que vence antes primero, con los plazos del canvas", async () => {
    const lista = await api().listarPorAprobar();
    expect(lista.map((s) => s.referencia)).toEqual(["PROV-0039", "PROV-0042", "PROV-0044", "PROV-0045", "PROV-0047", "PROV-0048"]);
    const restantes = lista.map((s) => Date.parse(s.venceEn) - AHORA);
    expect(restantes).toEqual([52 * MINUTO_MS, 130 * MINUTO_MS, 220 * MINUTO_MS, 555 * MINUTO_MS, 17 * HORA_MS, 22 * HORA_MS]);
    expect(lista.map((s) => s.prioridad)).toEqual(["Crítica", "Alta", "Alta", "Media", "Media", "Baja"]);
  });
  test("escenario «vacia»: lista vacía", async () => {
    expect(await api("vacia").listarPorAprobar()).toEqual([]);
  });
  test("escenario «error»: la carga falla", async () => {
    await expect(api("error").listarPorAprobar()).rejects.toThrow();
  });
});

test.describe("Api simulada: borrador", () => {
  test("PROV-0039 trae el detalle del canvas, con marcas en vez de datos personales", async () => {
    const b = await api().leerBorrador("PROV-0039");
    expect(b).toMatchObject({ referencia: "PROV-0039", categoria: "Servidores y almacenamiento", subcategoria: "Carpeta compartida", impacto: "Alto", urgencia: "Alta", prioridad: "Crítica" });
    const dondeCampo = b?.descripcion.find((c) => c.etiqueta === "Dónde");
    expect(dondeCampo?.valor).toContainEqual({ marca: "EXT" });
    const impacto = b?.descripcion.find((c) => c.etiqueta === "Impacto");
    expect(impacto?.valor).toContainEqual({ marca: "NOMBRE" });
  });
  test("los demás borradores solo traen lo que muestra la lista; el resto es «No indicado» (null)", async () => {
    const b = await api().leerBorrador("PROV-0042");
    expect(b).toMatchObject({ referencia: "PROV-0042", prioridad: "Alta", subcategoria: null, impacto: null, urgencia: null, fechaLimite: null });
    expect(b?.descripcion.every((c) => c.valor === null)).toBe(true);
  });
  test("un borrador que no existe devuelve null", async () => {
    expect(await api().leerBorrador("PROV-9999")).toBeNull();
  });
});

test.describe("Api simulada: decisión (nadie decide dos veces)", () => {
  test("aprobar nace con folio; el resultado queda guardado", async () => {
    const a = api();
    expect(await a.leerResultado("PROV-0039")).toBeNull();
    expect(await a.aprobar("PROV-0039")).toEqual({ tipo: "aprobada", folio: "ALFA-TI-2026-000123" });
    expect(await a.leerResultado("PROV-0039")).toEqual({ tipo: "aprobada", folio: "ALFA-TI-2026-000123" });
  });
  test("rechazar no genera folio", async () => {
    expect(await api().rechazar("PROV-0039")).toEqual({ tipo: "rechazada" });
  });
  test("aprobar dos veces: la segunda es «ya decidida»", async () => {
    const a = api();
    await a.aprobar("PROV-0039");
    const segunda = await a.aprobar("PROV-0039");
    expect(segunda).toMatchObject({ tipo: "ya_decidida", decision: "aprobada", folio: "ALFA-TI-2026-000123" });
  });
  test("aprobar y luego rechazar: no se cambia la decisión", async () => {
    const a = api();
    await a.aprobar("PROV-0039");
    expect(await a.rechazar("PROV-0039")).toMatchObject({ tipo: "ya_decidida", decision: "aprobada" });
  });
  test("rechazar y luego aprobar: ya decidida como rechazada, sin folio", async () => {
    const a = api();
    await a.rechazar("PROV-0039");
    const r = await a.aprobar("PROV-0039");
    expect(r).toMatchObject({ tipo: "ya_decidida", decision: "rechazada" });
    expect(r).not.toHaveProperty("folio");
  });
  test("los folios son consecutivos", async () => {
    const a = api();
    await a.aprobar("PROV-0039");
    expect(await a.aprobar("PROV-0042")).toEqual({ tipo: "aprobada", folio: "ALFA-TI-2026-000124" });
  });
  test("un borrador que ya salió de la lista no se puede decidir", async () => {
    const a = api();
    await a.aprobar("PROV-0039");
    expect((await a.listarPorAprobar()).map((s) => s.referencia)).not.toContain("PROV-0039");
  });
  test("escenario «tarde»: la decisión llega tarde", async () => {
    expect(await api("tarde").aprobar("PROV-0039")).toEqual({ tipo: "llego_tarde" });
    expect(await api("tarde").rechazar("PROV-0039")).toEqual({ tipo: "llego_tarde" });
  });
  test("escenario «ya-decidida»: otra persona decidió antes", async () => {
    expect(await api("ya-decidida").aprobar("PROV-0039")).toEqual({
      tipo: "ya_decidida", decision: "aprobada", folio: "ALFA-TI-2026-000123", cuando: "Hoy · 10:42, por otra persona de la mesa",
    });
  });
});

test.describe("Api simulada: hilos del chat", () => {
  const SLUGS = [
    "procesando", "seguimiento", "en-revision", "aprobada", "rechazada", "sin-respuesta-24h", "emergencia", "escalamiento",
    "prioridad-critica", "preguntas-agotadas", "pidio-persona", "confidencial", "falla-modelo", "area-distinta", "fuera-de-alcance",
    "bloqueado", "hilo-cerrado",
  ];
  test("cada una de las 17 situaciones tiene su hilo de ejemplo", async () => {
    const a = api();
    for (const slug of SLUGS) {
      const h = await a.leerHilo(slug);
      expect(h.estado, slug).toBe(slug.replaceAll("-", "_"));
    }
  });
  test("emergencia y escalamiento traen su aviso fijo", async () => {
    const a = api();
    expect((await a.leerHilo("emergencia")).avisoFijo).toBe("emergencia");
    expect((await a.leerHilo("escalamiento")).avisoFijo).toBe("escalamiento");
  });
  test("hilo nuevo: pregunta de seguimiento y luego en revisión", async () => {
    const a = api();
    const uno = await a.enviarMensaje("nuevo", "No puedo conectarme a la VPN.");
    expect(uno.estado).toBe("seguimiento");
    expect(uno.opciones).toEqual(["Desde hoy", "Desde ayer", "Hace varios días"]);
    const dos = await a.enviarMensaje("nuevo", "Desde hoy");
    expect(dos.estado).toBe("en_revision");
    expect(dos.datos.referencia).toMatch(/^PROV-\d{4}$/);
  });
  test("las frases de ejemplo del canvas disparan su situación", async () => {
    const a = api();
    expect((await a.enviarMensaje("x1", "Sale humo del cuarto de servidores y una compañera se sintió mal.")).estado).toBe("emergencia");
    expect((await a.enviarMensaje("x2", "Creo que alguien más entró a mi correo y vio mis archivos.")).estado).toBe("escalamiento");
    expect((await a.enviarMensaje("x3", "Prefiero hablar con una persona.")).estado).toBe("pidio_persona");
    expect((await a.enviarMensaje("x4", "¿Qué restaurante me recomiendas cerca de la oficina?")).estado).toBe("fuera_de_alcance");
  });
  test("detener devuelve el hilo al estado anterior", async () => {
    const a = api();
    const h = await a.detener("procesando");
    expect(h.estado).toBe("seguimiento");
  });
});

test.describe("Api simulada: tickets de TI (spec 008)", () => {
  const NUEVO = "ALFA-TI-2026-000118";

  test("lista tickets sintéticos y cerrar uno lo deja cerrado una sola vez", async () => {
    const a = api();
    const lista = await a.listarTickets();
    expect(lista.map((t) => [t.folio, t.estado])).toEqual([[NUEVO, "nuevo"], ["ALFA-TI-2026-000117", "nuevo"], ["ALFA-TI-2026-000115", "cerrado"]]);
    const r = await a.cerrarTicket(NUEVO, "Se reinició el servicio.");
    expect(r.tipo).toBe("cerrado");
    expect((await a.leerTicket(NUEVO))?.solucion).toEqual(["Se reinició el servicio."]);
    // El cerrado baja: primero los abiertos y, en cada grupo, el más reciente (spec 008, como el servidor).
    expect((await a.listarTickets()).map((t) => [t.folio, t.estado])).toEqual([["ALFA-TI-2026-000117", "nuevo"], [NUEVO, "cerrado"], ["ALFA-TI-2026-000115", "cerrado"]]);
    expect(await a.cerrarTicket(NUEVO, "Otra cosa")).toEqual({ tipo: "ya_cerrado" });
  });

  test("una solución sin tres letras es inválida y un folio inexistente es null", async () => {
    const a = api();
    expect(await a.cerrarTicket(NUEVO, " ok ")).toEqual({ tipo: "solucion_invalida" });
    expect((await a.leerTicket(NUEVO))?.estado).toBe("nuevo");
    expect(await a.leerTicket("ALFA-TI-2026-999999")).toBeNull();
  });

  test("escenarios: vacia, error y ya-decidida", async () => {
    expect(await api("vacia").listarTickets()).toEqual([]);
    await expect(api("error").listarTickets()).rejects.toThrow();
    expect(await api("ya-decidida").cerrarTicket(NUEVO, "Se reinició el servicio.")).toEqual({ tipo: "ya_cerrado" });
  });

  test("escenario «ticket-cerrado»: la solicitud aprobada trae cierre y solución; en el normal no", async () => {
    const deLaAprobada = async (a: ReturnType<typeof api>) => (await a.listarMisSolicitudes()).find((s) => s.id === "aprobada");
    expect((await deLaAprobada(api()))?.cerradoEn).toBeUndefined();
    const cerrada = await deLaAprobada(api("ticket-cerrado"));
    expect(cerrada?.cerradoEn).toBeTruthy();
    expect(cerrada?.solucion?.length).toBeGreaterThan(0);
  });
});

test.describe("Api simulada: cifras del agente", () => {
  test("las cifras de prueba cuadran entre sí", async () => {
    const m = await api().leerMetricas();
    const decididas = m.aprobacion.resultados.reduce((suma, r) => suma + r.casos, 0);
    expect(decididas).toBe(m.aprobacion.casos);
    expect(m.aprobacion.casos + m.transferidas.casos).toBe(m.terminadas);
    expect(m.motivos.reduce((suma, x) => suma + x.casos, 0)).toBe(m.transferidas.casos);
  });

  test("«vacia» no trae solicitudes y «error» falla", async () => {
    expect((await api("vacia").leerMetricas()).terminadas).toBe(0);
    await expect(api("error").leerMetricas()).rejects.toThrow();
  });
});
