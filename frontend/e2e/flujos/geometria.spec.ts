// SDD 014: layout defects, checked by measuring geometry (a screenshot alone proves nothing).
import { expect, test, type Locator, type Page } from "@playwright/test";

/** How many of 6 points of the visible tooltip are not covered by anything else. */
async function puntosLibresDelGlobo(page: Page, boton: Locator): Promise<number> {
  // Tooltips ignore the pointer, so hit testing needs it switched on. Stacking order does not change.
  await page.addStyleTag({ content: "[data-tooltip]::after { pointer-events: auto !important; }" });
  await boton.hover();
  return boton.evaluate((el) => {
    const s = getComputedStyle(el, "::after");
    const n = (v: string): number => parseFloat(v) || 0;
    const b = el.getBoundingClientRect();
    const ancho = n(s.width) + (s.boxSizing === "border-box" ? 0 : n(s.paddingLeft) + n(s.paddingRight));
    const alto = n(s.height) + (s.boxSizing === "border-box" ? 0 : n(s.paddingTop) + n(s.paddingBottom));
    const izquierda = b.left + n(s.left);
    const arriba = b.top + b.height / 2 - alto / 2;
    const puntos = [4, ancho / 2, ancho - 4].flatMap((x) => [3, alto - 3].map((y) => [izquierda + x, arriba + y] as const));
    return puntos.filter(([x, y]) => el.contains(document.elementFromPoint(x, y))).length;
  });
}

test.describe("RC-1: el globo del menú queda encima del contenido", () => {
  for (const [rol, ruta] of [["ti", "/ti"], ["supervisor", "/supervisor"], ["usuario", "/inicio"]] as const) {
    for (const ancho of [768, 1024, 1100]) {
      test(`${rol} a ${ancho} px`, async ({ page }) => {
        await page.setViewportSize({ width: ancho, height: 900 });
        await page.goto(`${ruta}?rol=${rol}`);
        const botones = page.locator(".rail .rail-btn");
        await expect(botones.first()).toBeVisible();
        for (let i = 0; i < (await botones.count()); i++) {
          expect(await puntosLibresDelGlobo(page, botones.nth(i)), `botón ${i}`).toBe(6);
        }
      });
    }
  }

  test("con el aviso de emergencia debajo, el globo queda encima", async ({ page }) => {
    await page.setViewportSize({ width: 768, height: 500 });
    await page.goto("/chat/emergencia?rol=usuario");
    await expect(page.getByRole("alert")).toBeVisible();
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    expect(await puntosLibresDelGlobo(page, page.locator(".rail .rail-btn").nth(1))).toBe(6);
  });

  test("una ventana modal sigue por encima del menú", async ({ page }) => {
    await page.setViewportSize({ width: 1024, height: 900 });
    await page.goto("/mesa/solicitudes/PROV-0039?rol=ti");
    await expect(page.getByRole("dialog")).toBeVisible();
    const caja = await page.locator(".rail .rail-btn").first().boundingBox();
    const encima = await page.evaluate(([x, y]) => !!document.elementFromPoint(x!, y!)?.closest(".scrim"), [caja!.x + caja!.width / 2, caja!.y + caja!.height / 2]);
    expect(encima).toBe(true);
  });
});

const ANCHOS = [320, 375, 768, 1024, 1100, 1101, 1440, 1920] as const;
const exceso = (page: Page): Promise<number> => page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);

test.describe("RC-6: la mesa no desplaza la página en horizontal", () => {
  for (const ruta of ["/mesa/solicitudes", "/mesa/solicitudes/PROV-0039", "/mesa/solicitudes/PROV-0039/resultado"]) {
    test(ruta, async ({ page }) => {
      await page.goto(`${ruta}?rol=ti`);
      await expect(page.locator("[data-ref]").first()).toBeAttached();
      for (const ancho of ANCHOS) {
        await page.setViewportSize({ width: ancho, height: 900 });
        expect(await exceso(page), `${ancho} px`).toBe(0);
      }
    });
  }
});

/** Distance from each row icon to the inner left edge of its card. */
const sangrias = (card: Locator): Promise<number[]> =>
  card.evaluate((c) => [...c.querySelectorAll(".rail-row > .icon")].map((i) => Math.round(i.getBoundingClientRect().left - c.getBoundingClientRect().left - parseFloat(getComputedStyle(c).borderLeftWidth))));
const token = (page: Page, nombre: string): Promise<number> => page.evaluate((n) => parseFloat(getComputedStyle(document.documentElement).getPropertyValue(n)), nombre);

test.describe("RC-3: las filas de datos no tocan el borde de su tarjeta", () => {
  for (const ruta of ["/tickets/seguimiento", "/tickets/aprobada"]) {
    test(`detalle ${ruta}`, async ({ page }) => {
      await page.goto(`${ruta}?rol=usuario`);
      const card = page.locator(".card:has(> .rail-rows)");
      await expect(card).toBeVisible();
      const margen = await token(page, "--space-5");
      const medidas = await sangrias(card);
      expect(medidas.length).toBeGreaterThan(0);
      expect(medidas).toEqual(medidas.map(() => margen));
    });
  }

  test("la tarjeta de estado del chat conserva su margen", async ({ page }) => {
    await page.goto("/chat/aprobada?rol=usuario");
    const card = page.locator(".tarjeta-estado");
    await expect(card).toBeVisible();
    const margen = await token(page, "--space-4");
    const medidas = await sangrias(card);
    expect(medidas).toEqual(medidas.map(() => margen));
  });
});

test.describe("RC-9: como máximo dos columnas de tarjetas hasta 1100 px", () => {
  const anchosDeColumna = (page: Page): Promise<number[]> =>
    page.locator(".grid-3").first().evaluate((g) => getComputedStyle(g).gridTemplateColumns.split(" ").map(parseFloat));

  for (const ruta of ["/inicio", "/tickets", "/equipo"]) {
    test(ruta, async ({ page }) => {
      await page.goto(`${ruta}?rol=usuario`);
      await expect(page.locator(".grid-3 .card").first()).toBeVisible();
      const minimo = await token(page, "--size-card-min");
      for (const [ancho, columnas] of [[767, 1], [768, 2], [1100, 2], [1101, 3]] as const) {
        await page.setViewportSize({ width: ancho, height: 900 });
        const anchos = await anchosDeColumna(page);
        expect(anchos.length, `columnas a ${ancho} px`).toBe(columnas);
        // At 1101 px the labelled menu takes 240 px and the three columns are 239 px wide: outside the approved criterion.
        if (ancho <= 1100) expect(Math.min(...anchos), `ancho a ${ancho} px`).toBeGreaterThanOrEqual(minimo);
      }
    });
  }
});

test.describe("RC-2: los rótulos del menú se leen completos y caben en su botón", () => {
  for (const [rol, ruta] of [["ti", "/ti"], ["supervisor", "/supervisor"]] as const) {
    test(rol, async ({ page }) => {
      await page.goto(`${ruta}?rol=${rol}`);
      await expect(page.locator(".rail-label").first()).toBeVisible();
      for (const ancho of [1101, 1440, 1920]) {
        await page.setViewportSize({ width: ancho, height: 900 });
        const malos = await page.locator(".rail-label").evaluateAll((rotulos) =>
          rotulos.filter((r) => {
            const t = r.getBoundingClientRect();
            const b = r.closest(".rail-btn")!.getBoundingClientRect();
            return r.scrollWidth > r.clientWidth || t.top < b.top - 0.5 || t.bottom > b.bottom + 0.5;
          }).map((r) => r.textContent));
        expect(malos, `${ancho} px`).toEqual([]);
      }
    });
  }
});

test.describe("RC-5: en «Mi equipo» los valores de cada tarjeta empiezan en la misma posición", () => {
  test("a 320, 768, 1440 y 1920 px", async ({ page }) => {
    await page.goto("/equipo?rol=usuario");
    await expect(page.locator(".rcard").first()).toBeVisible();
    for (const ancho of [320, 768, 1440, 1920]) {
      await page.setViewportSize({ width: ancho, height: 900 });
      const diferencias = await page.locator(".rcard .rail-rows").evaluateAll((listas) =>
        listas.map((l) => {
          const x = [...l.querySelectorAll("dd")].map((d) => d.getBoundingClientRect().left);
          return Math.round(Math.max(...x) - Math.min(...x));
        }));
      expect(diferencias, `${ancho} px`).toEqual(diferencias.map(() => 0));
      expect(await exceso(page), `desborde a ${ancho} px`).toBe(0);
    }
  });
});

/** Visible references that break into more than one line. */
const foliosPartidos = (page: Page): Promise<string[]> =>
  page.locator(".t-id:visible").evaluateAll((ids) =>
    ids.filter((el) => {
      const r = document.createRange();
      r.selectNodeContents(el);
      return new Set([...r.getClientRects()].filter((c) => c.width > 1 && c.height > 1).map((c) => Math.round(c.top))).size > 1;
    }).map((el) => el.textContent ?? ""));

test.describe("RC-8: cada folio en una sola línea", () => {
  for (const [ruta, rol] of [["/ti", "ti"], ["/ti/ALFA-TI-2026-000118", "ti"], ["/mesa/solicitudes", "ti"], ["/inicio", "usuario"], ["/tickets", "usuario"]] as const) {
    test(ruta, async ({ page }) => {
      await page.goto(`${ruta}?rol=${rol}`);
      await expect(page.locator(".t-id:visible").first()).toBeVisible();
      for (const ancho of ANCHOS) {
        await page.setViewportSize({ width: ancho, height: 900 });
        expect(await foliosPartidos(page), `${ancho} px`).toEqual([]);
        expect(await exceso(page), `desborde a ${ancho} px`).toBe(0);
      }
    });
  }
});

test.describe("RC-7: la mesa se puede leer en pantallas medianas", () => {
  for (const ancho of [768, 1024, 1100]) {
    test(`a ${ancho} px son tarjetas con todos los datos`, async ({ page }) => {
      await page.setViewportSize({ width: ancho, height: 900 });
      await page.goto("/mesa/solicitudes?rol=ti");
      const tarjetas = page.locator(".vista-tarjetas li");
      await expect(tarjetas.first()).toBeVisible();
      await expect(page.locator("table")).toBeHidden();
      for (const tarjeta of await tarjetas.all()) {
        await expect(tarjeta.locator(".t-id")).toBeVisible();
        await expect(tarjeta.locator("[data-abrir]")).toBeVisible();
        await expect(tarjeta.locator("[data-vence]")).not.toBeEmpty();
        await expect(tarjeta.getByText("Por aprobar")).toBeVisible();
      }
      expect(await exceso(page)).toBe(0);
    });
  }

  test("a 1101 px hay tabla y «Resumen» conserva un ancho legible", async ({ page }) => {
    await page.setViewportSize({ width: 1101, height: 900 });
    await page.goto("/mesa/solicitudes?rol=ti");
    await expect(page.locator("table")).toBeVisible();
    const minimo = (await token(page, "--size-card-min")) * 0.75;
    const celda = await page.locator("td.td-fill").first().boundingBox();
    expect(celda!.width).toBeGreaterThanOrEqual(minimo);
    expect(await exceso(page)).toBe(0);
  });
});

/** Vertical centre of the first rendered line of an element. */
const PRIMERA_LINEA = `(el) => { const r = document.createRange(); r.selectNodeContents(el); const c = [...r.getClientRects()].find((x) => x.height > 1); return c.top + c.height / 2; }`;

test.describe("RC-4: el icono de cada fila está centrado con su etiqueta", () => {
  for (const [ruta, rol] of [["/tickets/seguimiento", "usuario"], ["/mesa/solicitudes/PROV-0039", "ti"], ["/ti/ALFA-TI-2026-000118", "ti"]] as const) {
    test(ruta, async ({ page }) => {
      await page.goto(`${ruta}?rol=${rol}`);
      await expect(page.locator(".rail-row > .icon").first()).toBeVisible();
      const diferencias = await page.evaluate(`[...document.querySelectorAll(".rail-row")].filter((f) => f.querySelector(":scope > .icon")).map((f) => {
        const i = f.querySelector(":scope > .icon").getBoundingClientRect();
        return Math.abs(i.top + i.height / 2 - (${PRIMERA_LINEA})(f.querySelector("dt")));
      })`) as number[];
      expect(diferencias.length).toBeGreaterThan(0);
      expect(Math.max(...diferencias)).toBeLessThanOrEqual(1);
    });
  }
});

test("RC-14: en la ventana, cada etiqueta está alineada con la primera línea de su valor", async ({ page }) => {
  await page.goto("/mesa/solicitudes/PROV-0039?rol=ti");
  await expect(page.getByRole("dialog").locator(".kv").first()).toBeVisible();
  const diferencias = await page.evaluate(`[...document.querySelectorAll('[role="dialog"] .kv')].map((k) =>
    Math.abs((${PRIMERA_LINEA})(k.children[0]) - (${PRIMERA_LINEA})(k.children[1])))`) as number[];
  expect(diferencias.length).toBeGreaterThan(0);
  expect(Math.max(...diferencias)).toBeLessThanOrEqual(1);
});

test("RC-13: el icono queda igual de alineado en todas las alertas", async ({ page }) => {
  const desfase = async (ruta: string): Promise<number> => {
    await page.goto(ruta);
    await expect(page.locator(".alert > .icon").first()).toBeVisible({ timeout: 15_000 });
    return page.evaluate(`(() => {
      const a = document.querySelector(".alert");
      const i = a.querySelector(":scope > .icon").getBoundingClientRect();
      return i.top + i.height / 2 - (${PRIMERA_LINEA})(a.querySelector("p"));
    })()`) as Promise<number>;
  };
  const acceso = await desfase("/acceso?rol=ninguno");
  const chat = await desfase("/chat/nuevo?rol=usuario");
  expect(Math.abs(acceso - chat)).toBeLessThanOrEqual(0.5);
});

test("RC-12: en «Mi equipo» ninguna línea empieza con el separador «·»", async ({ page }) => {
  await page.goto("/equipo?rol=usuario");
  await expect(page.locator(".rcard li").first()).toBeVisible();
  for (const ancho of ANCHOS) {
    await page.setViewportSize({ width: ancho, height: 900 });
    const sueltos = await page.locator(".rcard li").evaluateAll((filas) =>
      filas.filter((li) => {
        // Every visible character of the row, in reading order.
        const letras: DOMRect[] = [];
        let punto = -1;
        const recorrido = document.createTreeWalker(li, NodeFilter.SHOW_TEXT);
        for (let nodo = recorrido.nextNode(); nodo; nodo = recorrido.nextNode()) {
          [...(nodo.textContent ?? "")].forEach((c, i) => {
            if (!c.trim()) return;
            const r = document.createRange();
            r.setStart(nodo, i);
            r.setEnd(nodo, i + 1);
            if (c === "·") punto = letras.length;
            letras.push(r.getBoundingClientRect());
          });
        }
        const previo = letras[punto - 1];
        return punto > 0 && previo !== undefined && Math.abs(previo.top - letras[punto]!.top) > previo.height / 2;
      }).map((li) => li.textContent));
    expect(sueltos, `${ancho} px`).toEqual([]);
  }
});

test("RC-15: las primeras cifras de los dos paneles del supervisor empiezan a la misma altura", async ({ page }) => {
  await page.goto("/supervisor?rol=supervisor");
  await expect(page.locator(".tracker-grid .panel").first()).toBeVisible();
  for (const ancho of [1440, 1920]) {
    await page.setViewportSize({ width: ancho, height: 900 });
    const tops = await page.locator(".tracker-grid .panel").evaluateAll((p) => p.slice(0, 2).map((x) => x.querySelector(".t-metric")!.getBoundingClientRect().top));
    expect(Math.abs(tops[0]! - tops[1]!), `${ancho} px`).toBeLessThanOrEqual(1);
  }
});

for (const [rol, ruta] of [["ti", "/ti"], ["supervisor", "/supervisor"], ["usuario", "/inicio"]] as const) test(`RC-16: el nombre de la barra se lee completo en un teléfono (${rol})`, async ({ page }) => {
  await page.goto(`${ruta}?rol=${rol}`);
  const nombre = page.locator("#perfil-boton .t-strong");
  await expect(nombre).toBeVisible();
  for (const ancho of [320, 375]) {
    await page.setViewportSize({ width: ancho, height: 800 });
    expect(await nombre.evaluate((n) => n.scrollWidth - n.clientWidth), `${ancho} px`).toBeLessThanOrEqual(0);
    expect(await exceso(page), `desborde a ${ancho} px`).toBe(0);
  }
});

test.describe("RC-8: en un teléfono los tickets de TI son tarjetas", () => {
  const FOLIO = "ALFA-TI-2026-000118";

  test("a 375 px no hay tabla y cada tarjeta trae sus datos", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 800 });
    await page.goto("/ti?rol=ti");
    const tarjetas = page.getByRole("list", { name: "Tickets registrados" }).getByRole("listitem");
    await expect(tarjetas.first()).toBeVisible();
    await expect(page.locator("table")).toBeHidden();
    const tarjeta = tarjetas.filter({ hasText: FOLIO });
    await expect(tarjeta.getByRole("link", { name: FOLIO })).toBeVisible();
    await expect(tarjeta.locator(".pill")).toHaveCount(2);
    expect((await tarjeta.getByRole("link", { name: FOLIO }).boundingBox())!.height).toBeGreaterThanOrEqual(44);
  });

  for (const ancho of [375, 1024]) {
    test(`al cerrar la ventana el foco vuelve al enlace visible (${ancho} px)`, async ({ page }) => {
      await page.setViewportSize({ width: ancho, height: 800 });
      await page.goto("/ti?rol=ti");
      const enlace = page.getByRole("link", { name: FOLIO });
      await enlace.click();
      await expect(page.getByRole("dialog")).toBeVisible();
      await page.keyboard.press("Escape");
      await expect(page.getByRole("dialog")).toHaveCount(0);
      await expect(enlace).toBeFocused();
    });
  }
});

test("F-22: en la ventana, cada valor queda a la misma distancia de su etiqueta", async ({ page }) => {
  await page.goto("/mesa/solicitudes/PROV-0039?rol=ti");
  await expect(page.getByRole("dialog").locator(".datos .rail-row").first()).toBeVisible();
  for (const ancho of [768, 1024, 1440, 1920]) {
    await page.setViewportSize({ width: ancho, height: 900 });
    const huecos = await page.locator('[role="dialog"] .datos .rail-row').evaluateAll((filas) =>
      filas.map((f) => Math.round(f.querySelector("dd")!.getBoundingClientRect().top - f.querySelector("dt")!.getBoundingClientRect().bottom)));
    expect(Math.max(...huecos) - Math.min(...huecos), `${ancho} px: ${huecos.join(", ")}`).toBeLessThanOrEqual(1);
  }
});
