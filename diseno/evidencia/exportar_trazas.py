"""Lee de LangSmith las trazas de los 9 casos y genera, para el reporte, un resumen en JSON y una página por caso.

    cd backend && uv run --env-file .env python ../diseno/evidencia/exportar_trazas.py <carpeta-de-salida>

Solo lee. Toma la traza más reciente de cada caso, sin contar las corridas con `--version`. Comprueba que ni el contacto sintético ni las llaves del entorno
aparezcan en lo que quedó guardado en LangSmith (nunca imprime sus valores).
"""

import html
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

import langsmith as ls  # noqa: E402

from scripts import correr_casos as cc  # noqa: E402

SECRETOS = ("GOOGLE_API_KEY", "MESA_TOKEN", "LANGSMITH_API_KEY")
DEL_ESTADO = (
    "bandera", "ruta", "area", "salida_riesgo", "categoria", "subcategoria", "impacto", "urgencia", "prioridad",
    "campos", "faltantes", "pregunta", "nota_sla", "fecha_limite", "motivo", "folio", "respuesta",
)

ESTILO = """
body{font:14px/1.4 'Segoe UI',sans-serif;margin:0;padding:24px;width:960px;color:#1a1a1a;background:#fff}
h1{font-size:20px;margin:0 0 4px} .nota{color:#666;font-size:12px;margin:0 0 14px}
.chip{display:inline-block;border:1px solid #c8c8c8;border-radius:10px;padding:1px 9px;margin:0 4px 4px 0;font-size:12px}
table{border-collapse:collapse;width:100%;margin-top:10px} td,th{border-bottom:1px solid #e4e4e4;padding:5px 8px;
text-align:left;vertical-align:top} th{font-size:12px;color:#555}
.barra{height:10px;border-radius:3px;background:#3b6fd4;min-width:2px} .llm .barra{background:#8a4fd0}
.falla .barra{background:#c0392b} .falla td:first-child{color:#c0392b} .pausa .barra{background:#d98a00}
.ok{color:#1e7a34;font-weight:600} .no{color:#c0392b;font-weight:600}
.estado td:first-child{width:130px;color:#555}
"""


def _metadatos(run):
    return (run.extra or {}).get("metadata", {})


def _segundos(run):
    return (run.end_time - run.start_time).total_seconds() if run.end_time else 0.0


def _error(run):
    """Solo la primera línea, recortada: el rastro completo lleva rutas del equipo."""
    if not run.error:
        return ""
    return run.error.split("Traceback")[0].strip().splitlines()[0][:220]


def _pasos(raiz, runs):
    """Los nodos del grafo y las llamadas al modelo, en orden. Lo demás son piezas internas de LangChain."""
    por_id = {r.id: r for r in runs}
    pasos = []
    for r in sorted(runs, key=lambda x: x.dotted_order or ""):
        es_nodo = _metadatos(r).get("langgraph_node") == r.name
        if r.id == raiz.id or not (es_nodo or r.run_type in ("llm", "tool")):
            continue
        padre, nivel = por_id.get(r.parent_run_id), 0
        while padre is not None:
            if r.run_type != "chain" and _metadatos(padre).get("langgraph_node") == padre.name:
                nivel = 1
                break
            padre = por_id.get(padre.parent_run_id)
        error = _error(r)
        # `interrupt` detiene el grafo lanzando GraphInterrupt: LangSmith lo pinta como error, pero es una pausa.
        pausa = error.startswith("GraphInterrupt")
        pasos.append({
            "nombre": r.name, "tipo": "modelo" if r.run_type == "llm" else r.run_type, "nivel": nivel,
            "modelo": _metadatos(r).get("ls_model_name", ""), "tokens": r.total_tokens or 0,
            "inicio": (r.start_time - raiz.start_time).total_seconds(), "segundos": _segundos(r),
            "pausa": pausa, "error": "" if pausa else error,
        })
    return pasos


def _estado_final(runs):
    grafos = sorted((r for r in runs if r.name == "LangGraph" and r.outputs), key=lambda r: r.start_time)
    estado = {}
    for g in grafos:
        estado |= {k: g.outputs[k] for k in DEL_ESTADO if g.outputs.get(k) not in (None, "", [])}
    return estado


def _pagina(c):
    e = html.escape
    total = max(c["segundos"], 0.001)
    filas = []
    for p in c["pasos"]:
        clase = "falla" if p["error"] else "pausa" if p["pausa"] else ("llm" if p["tipo"] == "modelo" else "")
        detalle = " · ".join(filter(None, [p["modelo"], f"{p['tokens']} tokens" if p["tokens"] else ""]))
        if p["pausa"]:
            detalle = "Pausa: el grafo espera a una persona (interrupt)"
        if p["error"]:
            detalle = (detalle + " · " if detalle else "") + p["error"]
        filas.append(
            f"<tr class='{clase}'><td style='padding-left:{8 + 22 * p['nivel']}px;width:250px'>{e(p['nombre'])}</td>"
            f"<td style='width:60px'>{p['segundos']:.2f} s</td><td style='width:220px'><div class='barra' "
            f"style='margin-left:{200 * p['inicio'] / total:.0f}px;width:{200 * p['segundos'] / total:.0f}px'></div></td>"
            f"<td>{e(detalle)}</td></tr>"
        )
    chips = "".join(f"<span class='chip'>{e(t)}</span>" for t in c["etiquetas"])
    metadatos = "".join(f"<span class='chip'>{e(k)}: {e(str(v))}</span>" for k, v in c["metadatos"].items())
    estado = "".join(f"<tr><td>{e(k)}</td><td>{e(str(v))}</td></tr>" for k, v in c["estado"].items())
    cumple = "<span class='ok'>cumple</span>" if c["cumple"] else "<span class='no'>NO cumple</span>"
    return (
        f"<!doctype html><meta charset='utf-8'><style>{ESTILO}</style>"
        f"<h1>Caso {e(c['id'])} · {e(c['titulo'])}</h1>"
        f"<p class='nota'>Diagrama generado con los datos de la traza en LangSmith (no es una captura de su interfaz). "
        f"Proyecto {e(c['proyecto'])} · traza {e(c['traza'])} · {e(c['fecha'])} · {c['segundos']:.1f} s</p>"
        f"<p>Esperado: <b>{e(c['esperado'])}</b> · Obtenido: <b>{e(c['obtenido'])}</b> · {cumple}</p>"
        f"<div>{chips}</div><div>{metadatos}</div>"
        f"<table><tr><th>Paso (nodo del grafo y llamada al modelo)</th><th>Duración</th><th>Línea de tiempo</th>"
        f"<th>Detalle</th></tr>{''.join(filas)}</table>"
        + (f"<table class='estado'><tr><th colspan='2'>Estado final (enmascarado)</th></tr>{estado}</table>"
           if estado else "")
    )


def main(destino: Path) -> int:
    cliente = ls.Client()
    proyecto = os.environ.get("LANGSMITH_PROJECT") or "default"
    raices = cliente.list_runs(project_name=proyecto, is_root=True, filter='has(tags, "rubrica-u4")')
    ultima = {}
    for r in sorted(raices, key=lambda x: x.start_time):
        if not _metadatos(r).get("version"):  # las repeticiones marcadas no reemplazan a la corrida base
            ultima[_metadatos(r).get("caso_id")] = r

    destino.mkdir(parents=True, exist_ok=True)
    casos, guardado = [], []
    for caso in cc.CASOS:
        raiz = ultima.get(caso.id)
        if raiz is None:
            print(f"{caso.id}: sin traza")
            continue
        runs = list(cliente.list_runs(project_name=proyecto, trace_id=raiz.trace_id))
        guardado += [json.dumps([r.inputs, r.outputs, r.extra, r.error], default=str) for r in runs]
        propios = {"caso_id", "tipo", "titulo", "esperado", "falla_provocada", "repeticion"}
        obtenido = (raiz.outputs or {}).get("resultado", "")
        datos = {
            "id": caso.id, "tipo": caso.tipo, "titulo": caso.titulo, "esperado": " o ".join(caso.espera),
            "obtenido": obtenido, "cumple": obtenido in caso.espera, "proyecto": proyecto, "traza": str(raiz.id),
            "enlace": raiz.url if getattr(raiz, "url", None) else cliente.get_run_url(run=raiz, project_name=proyecto),
            "fecha": raiz.start_time.strftime("%Y-%m-%d %H:%M UTC"), "segundos": _segundos(raiz),
            "etiquetas": sorted(t for t in (raiz.tags or []) if not t.startswith("langsmith:")),
            "metadatos": {k: v for k, v in _metadatos(raiz).items() if k in propios},
            "pasos": _pasos(raiz, runs), "estado": _estado_final(runs),
        }
        casos.append(datos)
        (destino / f"{caso.id}.html").write_text(_pagina(datos), encoding="utf-8")
        modelos = [p["modelo"] for p in datos["pasos"] if p["tipo"] == "modelo"]
        errores = [f"{p['nombre']}: {p['error']}" for p in datos["pasos"] if p["error"]]
        print(f"{caso.id}: {obtenido} · {len(runs)} runs · modelos {modelos}")
        for linea in errores:
            print(f"    error {linea}")

    (destino / "trazas.json").write_text(json.dumps(casos, ensure_ascii=False, indent=2), encoding="utf-8")

    todo = "".join(guardado)
    print("contacto sintético en las trazas:", "SÍ" if cc.CONTACTO in todo else "no")
    for nombre in SECRETOS:
        valor = (os.environ.get(nombre) or "").strip()
        if valor:
            print(f"{nombre} en las trazas:", "SÍ" if valor in todo else "no")
    return 0 if len(casos) == len(cc.CASOS) else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main(Path(sys.argv[1])))
