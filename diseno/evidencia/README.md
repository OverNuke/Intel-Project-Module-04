# Evidencia reproducible (sin llaves ni modelos)

Ejecutada el 2026-11-30 en Linux con Python 3.13, `langgraph 1.2.24`, `langgraph-checkpoint-sqlite 3.1.3`, `langchain 1.5.2`, `fastmcp 4.2.6`, `mcp 2.3.0`. **No** se probó en Windows.

```
pip install langgraph==1.2.24 langgraph-checkpoint-sqlite==3.1.3 "langchain[mcp]==1.5.2"
cd diseno/evidencia
python pausa.py iniciar      # pausado: True
python pausa.py reanudar     # {'decision': 'aprobado'} · veces que entró al nodo: 2
python cliente_mcp.py        # herramientas: ['consultar_catalogo']
python reintentos.py         # esperas (s): [10, 30, 60] y el filtro por defecto
# recursion_limit.py usa el entorno del backend: desde backend/, `uv run python ../diseno/evidencia/recursion_limit.py`
```
Borra `estado.db` y `ejecuciones.log` antes de repetir la primera prueba.

**Pruebas del código en Windows 11.** Los archivos `etapa-*-pytest.txt` y `spec-004-persistencia.txt` se ejecutaron en Windows 11 con Python 3.13.5 (comando y versiones en el encabezado de cada archivo). `etapa-2-pytest.txt` (2026-12-03) es la línea base de la etapa 2: 911 passed, con modelos y correo simulados. `spec-005-preguntas.txt` (2026-12-03): tope de preguntas configurable, 1083 passed (1049 del cambio 004 y 34 nuevas), todo simulado. `mcp-mesa-http-pytest.txt` (2026-12-03): servidor `mesa` por HTTP con token Bearer, cliente MCP con transporte configurable (stdio o http) y esquemas M8 de lectura; 1192 passed (1083 de antes y 109 nuevas, de ellas 12 sondas de una verificación independiente). `politicas-reintento-pytest.txt` (2026-12-05): reintentos del modelo, Nager.Date y `recursion_limit` derivado del grafo real, 1271 passed. `cliente-nager-pytest.txt` (2026-12-05): cliente real de Nager.Date probado contra un servidor HTTP local, 1348 passed y una prueba `en_linea` contra el servicio real. Las pruebas de HTTP usan el servidor real en `127.0.0.1`, sin TLS ni Cloud Run, y las de stdio un proceso hijo; no prueban que un modelo real elija bien la herramienta.

| Prueba | Qué demuestra | Qué no demuestra |
| --- | --- | --- |
| `pausa.py` | La pausa sobrevive a un proceso nuevo y el nodo se repite al reanudar | Concurrencia ni plazos |
| `cliente_mcp.py` | Un servidor MCP local expone una herramienta que LangChain puede llamar | Que un modelo la elija bien |
| `reintentos.py` | Los valores dan 10/30/60 s | Que la excepción de Gemini dispare el reintento |
| `recursion_limit.py` | Mínimo `recursion_limit` que no desborda en cada tramo del grafo real (14, 11, 3 y 15; el máximo es 15) y el valor por defecto de LangGraph (10007) | Que un modelo real no dé otros recorridos; el recorrido lo fija el código |
| `sesion-consola.txt` | Guion de la Figura 9: una solicitud de VPN sintética de punta a punta con `python -m ariadna.consola --guion` | Nada todavía: **no se ha ejecutado** con agentes reales; cuesta de 4 a 5 llamadas al modelo |
