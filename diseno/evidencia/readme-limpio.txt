Corrida del README desde un clon limpio (ODD readme-entrega)
Fecha: 2026-12-07 21:37 · Windows 11 (10.0.26300)
Commit probado: 2bcde56 (rama odd/readme-entrega)
Python 3.13.5 · uv 0.11.17 (a33a629d6 2026-05-28 x86_64-pc-windows-msvc) · Node v24.16.0 · npm 11.13.0 · Chrome 158.0.8127.108
Variables del proyecto heredadas de la terminal (solo nombres, se descartan): ninguna

Diferencias con la lectura literal del README:
- La URL del clon es la ruta local del worktree, no <url-del-repositorio>.
- `copy .env.example .env` se ejecutó antes como `cp` (Git Bash). Nadie leyó el contenido del archivo.
- No se editó .env: ARIADNA_AGENTES=simulados, las tres claves y MESA_TOKEN se pasan como variables del proceso,
  que tienen prioridad sobre --env-file. Por eso GOOGLE_API_KEY va vacía y LANGSMITH_TRACING=false.
- Las órdenes que no son del README (consultas HTTP, comprobaciones) van marcadas como [comprobación].
[OK] [comprobación] puerto 8080 libre antes de empezar
[OK] [comprobación] puerto 5173 libre antes de empezar
[OK] [comprobación] puerto 8000 libre antes de empezar

=== 1. Instalación e inicio rápido ===

(frontend) $ npm ci
added 22 packages, and audited 23 packages in 2s

8 packages are looking for funding
  run `npm fund` for details

found 0 vulnerabilities
[OK] npm ci -> código 0 (esperado 0)

(frontend) $ npm run build
> ariadna-frontend@0.1.0 build
> tsc --noEmit && vite build

vite v8.4.1 building client environment for production...
transforming...
✓ 75 modules transformed.
rendering chunks...
computing gzip size...
dist/index.html                              0.49 kB │ gzip:  0.32 kB
dist/assets/Figtree-700-th6qEP7c.woff2      11.37 kB
dist/assets/Figtree-400-g7Dtegnw.woff2      11.38 kB
dist/assets/Figtree-500-BWnGEVsr.woff2      11.43 kB
dist/assets/Figtree-600-Cv_xCTDl.woff2      11.54 kB
dist/assets/IBMPlexMono-400-DMJ8VG8y.woff2  14.70 kB
dist/assets/IBMPlexMono-500-DSY6xOcd.woff2  14.88 kB
dist/assets/LTRemark-400-BXrbANCs.woff2     32.78 kB
dist/assets/LTRemark-700-DICJFCwn.woff2     35.18 kB
dist/assets/index-BkoKC0QL.css              71.03 kB │ gzip: 11.88 kB
dist/assets/index-CmDr-kqm.js               89.85 kB │ gzip: 28.28 kB

✓ built in 187ms
[OK] npm run build -> código 0 (esperado 0)

(backend) $ uv sync
... (84 líneas anteriores omitidas)
 + pywin32==312
 + pyyaml==6.0.4
 + referencing==0.37.0
 + requests==2.34.2
 + requests-toolbelt==1.0.0
 + rich==15.0.0
 + rich-rst==2.2.0
 + rpds-py==2026.9.1
 + sniffio==1.3.1
 + sqlite-vec==0.1.9
 + sse-starlette==3.7.1
 + starlette==1.10.0
 + tenacity==9.1.4
 + truststore==0.10.5
 + typing-extensions==4.16.0
 + typing-inspection==0.4.5
 + tzdata==2026.6
 + uncalled-for==0.6.4
 + urllib3==2.8.0
 + uuid-utils==0.20.0
 + uvicorn==0.55.0
 + watchfiles==1.3.0
 + websockets==17.4
 + xxhash==4.1.0
 + zstandard==0.25.0
[OK] uv sync -> código 0 (esperado 0)

(backend) $ uv run python -m scripts.generar_secretos
MESA_TOKEN: generado
ARIADNA_CLAVE_USUARIO: generado
ARIADNA_CLAVE_TI: generado
ARIADNA_CLAVE_SUPERVISOR: generado
Reinicia el servidor mesa y la API para que lean los valores nuevos.
[OK] uv run python -m scripts.generar_secretos -> código 0 (esperado 0)

=== 2. API con agentes simulados y frontend compilado ===

(backend) $ uv run --env-file .env uvicorn ariadna.api:crear_app --factory --host 127.0.0.1 --port 8080   # en segundo plano
  GET /api/salud -> 200
  {'estado': 'ok', 'agentes': 'simulados'}
[OK] [comprobación] /api/salud sin sesión: 200 y agentes=simulados
  GET / -> 200
[OK] [comprobación] / sirve el frontend compilado
  GET /chat -> 200
[OK] [comprobación] /chat sirve el frontend compilado
  POST /api/sesion -> 200
[OK] [comprobación] entra la cuenta de rol usuario
  POST /api/sesion -> 200
[OK] [comprobación] entra la cuenta de rol ti
  POST /api/sesion -> 200
[OK] [comprobación] entra la cuenta de rol supervisor
  GET /api/mesa/solicitudes -> 403
[OK] [comprobación] usuario no entra a la mesa (403)
  GET /api/mesa/solicitudes -> 403
[OK] [comprobación] supervisor no entra a la mesa (403)
  POST /api/hilos/c155307d-1f0a-4fd8-8eeb-cbcb2d5b703c/mensajes -> 200
  estado=en_revision datos={"extensionEmergencias": "100", "referencia": "PROV-0001", "borradorEnChat": false}
[OK] [comprobación] queda en revisión y sin folio (BR-11)
  GET /api/mesa/solicitudes -> 200
[OK] [comprobación] TI ve una solicitud pendiente
  POST /api/mesa/solicitudes/ca5d662a-c3b9-489d-a160-f88d3ab86cfe/aprobar -> 200
  {"tipo": "aprobada", "folio": "ALFA-TI-2026-000001"}
  GET /api/hilos/c155307d-1f0a-4fd8-8eeb-cbcb2d5b703c -> 200
  estado=aprobada folio=ALFA-TI-2026-000001
[OK] [comprobación] después de aprobar hay folio
salida del servidor:
*** AVISO: ARIADNA_AGENTES=simulados. Respuestas FIJAS, sin Gemini, sin mesa MCP y sin festivos. Solo para pruebas de carga y diagnóstico. ***
  empresa: ALFA
  agentes: inyectados (no se comprobó mesa ni Gemini)
  correo: SIMULADO (NotificadorSimulado); el diseño no decidió Gmail ni SMTP, no se envía nada real
  frontend: compilado servido en / (los cambios necesitan reiniciar)
INFO:     Started server process [12176]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8080 (Press CTRL+C to quit)
INFO:     127.0.0.1:64564 - "GET /api/salud HTTP/1.1" 200 OK
INFO:     127.0.0.1:64565 - "GET /api/salud HTTP/1.1" 200 OK
INFO:     127.0.0.1:64566 - "GET / HTTP/1.1" 200 OK
INFO:     127.0.0.1:64569 - "GET /chat HTTP/1.1" 200 OK
INFO:     127.0.0.1:64572 - "POST /api/sesion HTTP/1.1" 200 OK
INFO:     127.0.0.1:64573 - "POST /api/sesion HTTP/1.1" 200 OK
INFO:     127.0.0.1:64576 - "POST /api/sesion HTTP/1.1" 200 OK
INFO:     127.0.0.1:64579 - "GET /api/mesa/solicitudes HTTP/1.1" 403 Forbidden
INFO:     127.0.0.1:64580 - "GET /api/mesa/solicitudes HTTP/1.1" 403 Forbidden
INFO:     127.0.0.1:64581 - "POST /api/hilos/c155307d-1f0a-4fd8-8eeb-cbcb2d5b703c/mensajes HTTP/1.1" 200 OK
INFO:     127.0.0.1:64586 - "GET /api/mesa/solicitudes HTTP/1.1" 200 OK
INFO:     127.0.0.1:64587 - "POST /api/mesa/solicitudes/ca5d662a-c3b9-489d-a160-f88d3ab86cfe/aprobar HTTP/1.1" 200 OK
INFO:     127.0.0.1:64588 - "GET /api/hilos/c155307d-1f0a-4fd8-8eeb-cbcb2d5b703c HTTP/1.1" 200 OK

=== 3. Frontend en desarrollo con ?api=real (proxy al 8080) ===

(backend) $ uv run --env-file .env uvicorn ariadna.api:crear_app --factory --host 127.0.0.1 --port 8080   # en segundo plano

(frontend) $ npm run dev   # en segundo plano
  GET /?api=real -> 200
[OK] [comprobación] el servidor de desarrollo responde
  GET /api/salud -> 200
  {'estado': 'ok', 'agentes': 'simulados'}
[OK] [comprobación] /api/ del 5173 llega a la API
  POST /api/sesion -> 200
[OK] [comprobación] se puede iniciar sesión a través del 5173
salida del servidor:
> ariadna-frontend@0.1.0 dev
> vite


  VITE v8.4.1  ready in 213 ms

  ➜  Local:   http://localhost:5173/
  ➜  Network: use --host to expose
salida del servidor:
*** AVISO: ARIADNA_AGENTES=simulados. Respuestas FIJAS, sin Gemini, sin mesa MCP y sin festivos. Solo para pruebas de carga y diagnóstico. ***
  empresa: ALFA
  agentes: inyectados (no se comprobó mesa ni Gemini)
  correo: SIMULADO (NotificadorSimulado); el diseño no decidió Gmail ni SMTP, no se envía nada real
  frontend: compilado servido en / (los cambios necesitan reiniciar)
INFO:     Started server process [39704]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8080 (Press CTRL+C to quit)
INFO:     127.0.0.1:64610 - "GET /api/salud HTTP/1.1" 200 OK
INFO:     127.0.0.1:64617 - "GET /api/salud HTTP/1.1" 200 OK
INFO:     127.0.0.1:64620 - "POST /api/sesion HTTP/1.1" 200 OK

=== 4. Consola sin variables de Gemini ===

(backend) $ uv run --env-file .env python -m ariadna.consola
Configuración inválida: faltan variables de entorno: GOOGLE_API_KEY, ARIADNA_MODELO_PRINCIPAL, ARIADNA_MODELO_RESPALDO, ARIADNA_MODELO_REDACTOR
[OK] uv run --env-file .env python -m ariadna.consola -> código 2 (esperado 2)
[OK] [comprobación] nombra las variables que faltan

(backend) $ uv run --env-file .env python -m ariadna.consola --guion ../diseno/evidencia/sesion-consola.txt
Configuración inválida: faltan variables de entorno: GOOGLE_API_KEY, ARIADNA_MODELO_PRINCIPAL, ARIADNA_MODELO_RESPALDO, ARIADNA_MODELO_REDACTOR
[OK] uv run --env-file .env python -m ariadna.consola --guion ../diseno/evidencia/sesion-consola.txt -> código 2 (esperado 2)
[OK] [comprobación] nombra las variables que faltan

(backend) $ uv run python -m ariadna.consola --help
usage: python -m ariadna.consola [-h] [--hilo HILO] [--guion GUION]
                                 [--carpeta CARPETA] [--contacto CONTACTO]

Consola de Ariadna (empresa ALFA).

options:
  -h, --help           show this help message and exit
  --hilo HILO          id del hilo; sin él se genera uno
  --guion GUION        archivo con un mensaje o comando por línea
  --carpeta CARPETA    carpeta de mesa.db y estado.db (*.db no se sube a git)
  --contacto CONTACTO  contacto sintético del solicitante (nunca uno real)
[OK] uv run python -m ariadna.consola --help -> código 0 (esperado 0)

=== 5. Servidor mesa por HTTP en 127.0.0.1 (NO es 'en línea') ===

(backend) $ uv run --env-file .env python -m mcp_mesa --http   # en segundo plano

(backend) $ [comprobación] elegir_mesa contra http://127.0.0.1:8000/mcp
mesa (http): responde; herramientas: consultar_catalogo
respondio por http en localhost: True
[OK] [comprobación] elegir_mesa contra http://127.0.0.1:8000/mcp -> código 0 (esperado 0)
[OK] [comprobación] ofrece solo consultar_catalogo por HTTP local
salida del servidor:
[12/07/26 21:38:35] INFO     Starting MCP server 'mesa' with   transport.py:358
                             transport 'http' on
                             http://127.0.0.1:8000/mcp
INFO:     Started server process [19008]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)

=== 6. Instalación sin uv ===

(backend) $ python -m venv .venv   # creado fuera del clon para no pisar el de uv

[OK] python -m venv .venv   # creado fuera del clon para no pisar el de uv -> código 0 (esperado 0)

(backend) $ pip install -r requirements.txt
... (318 líneas anteriores omitidas)
Successfully built ariadna
Installing collected packages: sqlite-vec, pyperclip, filetype, zstandard, xxhash, websockets, uuid-utils, urllib3, uncalled-for, tzdata, typing-extensions, truststore, tenacity, sniffio, rpds-py, pyyaml, pywin32, python-multipart, python-dotenv, pyjwt, pygments, pycparser, pyasn1, pluggy, platformdirs, pathable, packaging, ormsgpack, orjson, mdurl, jsonref, jsonpointer, iniconfig, idna, h11, griffelib, exceptiongroup, docstring-parser, dnspython, distro, colorama, click, charset-normalizer, certifi, caio, cachetools, beartype, attrs, annotated-types, annotated-doc, aiosqlite, uvicorn, typing-inspection, requests, referencing, pytest, pydantic-core, pyasn1-modules, py-key-value-aio, opentelemetry-api, markdown-it-py, langchain-protocol, jsonpatch, httpcore2, httpcore, email-validator, cffi, anyio, aiofile, watchfiles, starlette, rich, requests-toolbelt, pydantic, jsonschema-specifications, jsonschema-path, httpx2, httpx, cryptography, sse-starlette, rich-rst, pydantic-settings, openapi-pydantic, mcp-types, langsmith, jsonschema, joserfc, google-auth, fastapi, mcp, langchain-core, fastmcp-slim, cyclopts, langgraph-sdk, langgraph-checkpoint, google-genai, langgraph-prebuilt, langgraph-checkpoint-sqlite, langchain-google-genai, fastmcp, langgraph, ariadna
Successfully installed aiofile-3.12.3 aiosqlite-0.22.1 annotated-doc-0.0.7 annotated-types-0.8.0 anyio-4.16.0 ariadna-0.1.0 attrs-26.1.0 beartype-0.23.1 cachetools-8.0.5 caio-0.12.10 certifi-2026.11.20 cffi-2.1.1 charset-normalizer-3.5.3 click-8.5.1 colorama-0.4.6 cryptography-51.0.0 cyclopts-5.7.2 distro-1.9.0 dnspython-2.9.2 docstring-parser-0.18.0 email-validator-2.4.0 exceptiongroup-1.3.2 fastapi-0.165.2 fastmcp-4.2.6 fastmcp-slim-4.2.6 filetype-1.2.0 google-auth-2.63.3 google-genai-3.7.0 griffelib-2.4.1 h11-0.16.0 httpcore-1.0.9 httpcore2-2.17.0 httpx-0.29.0 httpx2-2.17.0 idna-3.20 iniconfig-2.3.1 joserfc-1.8.0 jsonpatch-1.48 jsonpointer-3.12 jsonref-1.1.0 jsonschema-4.26.0 jsonschema-path-0.5.0 jsonschema-specifications-2025.9.1 langchain-core-1.8.5 langchain-google-genai-4.5.4 langchain-protocol-0.0.22 langgraph-1.2.24 langgraph-checkpoint-4.3.2 langgraph-checkpoint-sqlite-3.1.3 langgraph-prebuilt-1.1.3 langgraph-sdk-0.4.14 langsmith-0.16.6 markdown-it-py-4.3.0 mcp-2.3.0 mcp-types-2.3.0 mdurl-0.1.2 openapi-pydantic-0.6.0 opentelemetry-api-1.45.3 orjson-3.13.0 ormsgpack-1.13.1 packaging-26.4 pathable-0.6.0 platformdirs-4.14.9 pluggy-1.7.0 py-key-value-aio-0.5.0 pyasn1-0.6.5 pyasn1-modules-0.4.2 pycparser-3.12 pydantic-2.14.4 pydantic-core-2.50.5 pydantic-settings-2.16.4 pygments-2.21.0 pyjwt-2.15.1 pyperclip-1.11.0 pytest-9.2.0 python-dotenv-1.2.4 python-multipart-0.0.34 pywin32-312 pyyaml-6.0.4 referencing-0.37.0 requests-2.34.2 requests-toolbelt-1.0.0 rich-15.0.0 rich-rst-2.2.0 rpds-py-2026.9.1 sniffio-1.3.1 sqlite-vec-0.1.9 sse-starlette-3.7.1 starlette-1.10.0 tenacity-9.1.4 truststore-0.10.5 typing-extensions-4.16.0 typing-inspection-0.4.5 tzdata-2026.6 uncalled-for-0.6.4 urllib3-2.8.0 uuid-utils-0.20.0 uvicorn-0.55.0 watchfiles-1.3.0 websockets-17.4 xxhash-4.1.0 zstandard-0.25.0

[notice] A new release of pip is available: 25.1.1 -> 26.3
[notice] To update, run: <scratch>\venv-sin-uv\Scripts\python.exe -m pip install --upgrade pip
[OK] pip install -r requirements.txt -> código 0 (esperado 0)

(backend) $ [comprobación] python -m ariadna.consola --help
usage: python -m ariadna.consola [-h] [--hilo HILO] [--guion GUION]
                                 [--carpeta CARPETA] [--contacto CONTACTO]

Consola de Ariadna (empresa ALFA).

options:
  -h, --help           show this help message and exit
  --hilo HILO          id del hilo; sin él se genera uno
  --guion GUION        archivo con un mensaje o comando por línea
  --carpeta CARPETA    carpeta de mesa.db y estado.db (*.db no se sube a git)
  --contacto CONTACTO  contacto sintético del solicitante (nunca uno real)
[OK] [comprobación] python -m ariadna.consola --help -> código 0 (esperado 0)

=== 7. Otras órdenes ===

(backend) $ uv export --no-hashes -o requirements.txt   # escrito fuera del clon para comparar
... (340 líneas anteriores omitidas)
zstandard==0.25.0
    # via langsmith
Resolved 103 packages in 1ms
[OK] uv export --no-hashes -o requirements.txt   # escrito fuera del clon para comparar -> código 0 (esperado 0)
[OK] [comprobación] backend/requirements.txt coincide con uv.lock

(.) $ python .claude/hooks/cargar_contexto.py --texto
... (78 líneas anteriores omitidas)
- sdd/cambios/006-api-http/plan.md
- sdd/cambios/006-api-http/spec.md
- sdd/cambios/006-api-http/tareas.md
- sdd/cambios/007-sesiones-y-roles/plan.md
- sdd/cambios/007-sesiones-y-roles/spec.md
- sdd/cambios/007-sesiones-y-roles/tareas.md
[OK] python .claude/hooks/cargar_contexto.py --texto -> código 0 (esperado 0)

=== 8. Pruebas ===

(backend) $ uv run pytest
... (93 líneas anteriores omitidas)
tests\test_privacidad_aprobacion.py ...                                  [ 81%]
tests\test_privacidad_marcador.py .......                                [ 82%]
tests\test_recorte.py ...........                                        [ 82%]
tests\test_recursion_limit.py ...........                                [ 83%]
tests\test_reintentos.py .............                                   [ 83%]
tests\test_reintentos_modelo.py ........................................ [ 86%]
....................                                                     [ 87%]
tests\test_riesgo.py ................................................... [ 90%]
........................................................................ [ 94%]
...............                                                          [ 94%]
tests\test_sin_aprobacion_no_hay_ticket.py ...........                   [ 95%]
tests\test_sla.py ............................................           [ 98%]
tests\test_texto.py ....................................                 [100%]

=============== 1805 passed, 2 deselected in 204.09s (0:03:24) ================
[OK] uv run pytest -> código 0 (esperado 0)

(frontend) $ npm run typecheck
> ariadna-frontend@0.1.0 typecheck
> tsc --noEmit
[OK] npm run typecheck -> código 0 (esperado 0)
[OK] [comprobación] puerto 5173 libre antes de npm test

(frontend) $ npm test
... (1000 líneas anteriores omitidas)

      103 |     console.log(`DIFF ${caso.tablero} ${(fraccion * 100).toFixed(2)}%`);
      104 |     await contexto.close();
    > 105 |     expect(fraccion).toBeLessThanOrEqual(MAXIMO_DE_DIFERENCIA);
          |                      ^
      106 |   });
      107 | }
      108 |
        at <clon>\frontend\e2e\flujos\visual.spec.ts:105:22

    Error Context: test-results\flujos-visual-B-AprobadaCompacto-↔-chat-aprobada\error-context.md

  26 failed
    e2e\flujos\visual.spec.ts:78:3 › Main ↔ /mesa/solicitudes ──────────────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › A2-Detalle ↔ /mesa/solicitudes/PROV-0039 ──────────────────────
    e2e\flujos\visual.spec.ts:78:3 › A1-Error ↔ /mesa/solicitudes?escenario=error ──────────────────
    e2e\flujos\visual.spec.ts:78:3 › A2-Rechazar ↔ /mesa/solicitudes/PROV-0039 ─────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-ProcesandoOscuro ↔ /chat/procesando?modo=oscuro ─────────────
    e2e\flujos\visual.spec.ts:78:3 › A1-Medio ↔ /mesa/solicitudes ──────────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › A1-Compacto ↔ /mesa/solicitudes ───────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-Procesando ↔ /chat/procesando ───────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-Seguimiento ↔ /chat/seguimiento ─────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-EnRevision ↔ /chat/en-revision ──────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-Aprobada ↔ /chat/aprobada ───────────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-Rechazada ↔ /chat/rechazada ─────────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-Sin24h ↔ /chat/sin-respuesta-24h ────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-Emergencia ↔ /chat/emergencia ───────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-Escalamiento ↔ /chat/escalamiento ───────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-Critica ↔ /chat/prioridad-critica ───────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-Agotadas ↔ /chat/preguntas-agotadas ─────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-Persona ↔ /chat/pidio-persona ───────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-Confidencial ↔ /chat/confidencial ───────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-FallaModelo ↔ /chat/falla-modelo ────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-AreaDistinta ↔ /chat/area-distinta ──────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-FueraAlcance ↔ /chat/fuera-de-alcance ───────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-Bloqueado ↔ /chat/bloqueado ─────────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-HiloCerrado ↔ /chat/hilo-cerrado ────────────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-EmergenciaCompacto ↔ /chat/emergencia ───────────────────────
    e2e\flujos\visual.spec.ts:78:3 › B-AprobadaCompacto ↔ /chat/aprobada ───────────────────────────
  480 passed (1.8m)
[FALLA] npm test -> código 1 (esperado 0)

=== Resumen ===
37 comprobaciones OK, 1 con falla
  FALLA: npm test -> código 1 (esperado 0)

No probado en esta corrida: consola y API con Gemini, `pytest -m en_linea`, MCP en línea (HTTPS publicado),
envío real de correo, Linux/macOS y la interfaz usada a mano en el navegador.

=== Nota sobre la falla de npm test (comprobación aparte, en el clon anterior de 8839e50) ===
Hipótesis: el clon no trae `_runtime/` (motor del lienzo, ignorado por git) y por eso fallan las comparaciones.
`npm test -- e2e/flujos/visual.spec.ts` con `_runtime/` copiado al clon: 26 failed, 4 passed. La hipótesis es falsa.
Último registro en verde de estas comparaciones: diseno/evidencia/frontend-main-merge.txt, anterior al cambio 007
(133ebaf): sus 30 casos quedaron bajo el 2 %. Que 007 sea la causa NO está comprobado.
Segunda comprobación, en el clon de 2bcde56: la carpeta del lienzo del checkout principal solo tiene además
`_runtime/` y `ds/ticketguia/tokens.json`. Con ambos copiados al clon: 26 failed, 4 passed. Los 26 rojos no se deben
a archivos que falten en el clon.
