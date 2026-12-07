import { expect, test } from "@playwright/test";
import { atributos, clases, crudo, escapar, html } from "../../src/core/html.ts";

// `core/html.ts` es la protección de BR-10: el texto del usuario es un dato, nunca marcado.
test.describe("html con escape automático", () => {
  test("escapa los cinco caracteres peligrosos", () => {
    expect(escapar(`<img src="x" onerror='a()'>&`)).toBe("&lt;img src=&quot;x&quot; onerror=&#39;a()&#39;&gt;&amp;");
  });

  test("todo valor interpolado se escapa", () => {
    const peligroso = '<script>alert(1)</script>';
    expect(html`<p>${peligroso}</p>`.valor).toBe("<p>&lt;script&gt;alert(1)&lt;/script&gt;</p>");
  });

  test("un texto que parece un componente ya construido tampoco pasa", () => {
    expect(html`<p>${"<b>hola</b>"}</p>`.valor).toBe("<p>&lt;b&gt;hola&lt;/b&gt;</p>");
  });

  test("solo lo marcado con crudo() o producido por html`` se inserta sin escapar", () => {
    expect(html`<p>${crudo("<b>ok</b>")}</p>`.valor).toBe("<p><b>ok</b></p>");
    expect(html`<p>${html`<b>${"<i>"}</b>`}</p>`.valor).toBe("<p><b>&lt;i&gt;</b></p>");
  });

  test("las listas se escapan elemento por elemento; null, undefined y false no escriben nada", () => {
    expect(html`${["<a>", html`<b>`]}`.valor).toBe("&lt;a&gt;<b>");
    expect(html`[${null}${undefined}${false}]`.valor).toBe("[]");
  });

  test("el 0 sí se escribe", () => {
    expect(html`${0}`.valor).toBe("0");
  });

  test("los atributos escapan comillas y no se pueden cerrar desde el valor", () => {
    expect(atributos({ title: 'a" onmouseover="x' }).valor).toBe(' title="a&quot; onmouseover=&quot;x"');
    expect(atributos({ hidden: true, off: false, nada: undefined, vacio: null, n: 3 }).valor).toBe(' hidden n="3"');
  });

  test("clases une solo lo que hay", () => {
    expect(clases("a", false, undefined, "b", null)).toBe("a b");
  });
});
