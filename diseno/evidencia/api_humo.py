"""Corrida de humo de la API (spec 006): arranca el servidor de verdad, habla con `curl` y guarda la evidencia.

    cd backend && uv run --env-file .env python ../diseno/evidencia/api_humo.py correr simulados <salida.txt>
    cd backend && uv run --env-file .env python ../diseno/evidencia/api_humo.py correr gemini <salida.txt>

- La clave de la mesa se genera al azar en cada corrida, va a `curl` por su entrada estandar y NO se escribe.
- La mesa MCP va por stdio local y el trazado de LangSmith apagado: la unica llamada con llave es a Gemini.
- En modo gemini el servidor corre con un contador de llamadas al modelo (misma tecnica que
  `sesion_consola_con_conteo.py`); en modo simulados, con la orden documentada `uvicorn ... --factory`.
- Antes de guardar se comprueba que la salida no lleve ningun valor secreto del entorno; los correos se tapan.
"""

import json
import os
import re
import secrets
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime
from pathlib import Path

ESTE = Path(__file__).resolve()
BACKEND = ESTE.parents[2] / "backend"
MENSAJE = (
    "Desde esta mañana la VPN no conecta desde casa por Wi-Fi en mi laptop con Windows 11; aparece el error "
    "«tiempo de espera agotado». Solo me pasa a mí, no puedo entrar a los sistemas internos y ya reinicié."
)
NOMBRES_SECRETOS = ("GOOGLE_API_KEY", "MESA_TOKEN", "LANGSMITH_API_KEY", "MESA_URL")


def servidor(puerto: int) -> None:
    """Solo para el modo gemini: cuenta cada llamada de generacion y despues arranca uvicorn."""
    import uvicorn
    from langchain_google_genai import ChatGoogleGenerativeAI

    original = ChatGoogleGenerativeAI._generate
    numero = [0]

    def contado(self, *args, **kwargs):  # noqa: ANN001, ANN002, ANN003, ANN202
        numero[0] += 1
        modelo = str(getattr(self, "model", "?")).removeprefix("models/")
        print(f"CONTEO llamada {numero[0]}: {modelo}", flush=True)
        try:
            return original(self, *args, **kwargs)
        except Exception as falla:
            print(f"CONTEO llamada {numero[0]}: error ({type(falla).__name__})", flush=True)
            raise

    ChatGoogleGenerativeAI._generate = contado
    uvicorn.run("ariadna.api:crear_app", factory=True, host="127.0.0.1", port=puerto)


class Corrida:
    def __init__(self, base: str, usuario: str, clave: str, carpeta: Path) -> None:
        self.base, self.usuario, self.clave, self.carpeta = base, usuario, clave, carpeta
        self.lineas: list[str] = []
        self.fallos: list[str] = []

    def anotar(self, texto: str = "") -> None:
        self.lineas.append(texto)

    def comprobar(self, condicion: bool, que: str) -> None:
        self.anotar(f"  [{'OK' if condicion else 'FALLA'}] {que}")
        if not condicion:
            self.fallos.append(que)

    def curl(self, metodo: str, ruta: str, *, credenciales: bool = False, cuerpo: dict | None = None,
             cabeceras: tuple[str, ...] = (), mostrar: bool = True, resumir: bool = False):
        orden = ["curl", "-sS", "-i", "--max-time", "600", "-X", metodo]
        for cabecera in cabeceras:
            orden += ["-H", cabecera]
        if cuerpo is not None:
            archivo = self.carpeta / "cuerpo.json"
            archivo.write_text(json.dumps(cuerpo, ensure_ascii=False), encoding="utf-8")
            orden += ["-H", "Content-Type: application/json", "--data-binary", f"@{archivo}"]
        entrada = f'user = "{self.usuario}:{self.clave}"\n' if credenciales else ""
        hecho = subprocess.run(
            [*orden, "-K", "-", self.base + ruta], input=entrada.encode(), capture_output=True, check=False
        )
        crudo = hecho.stdout.decode("utf-8", errors="replace").replace("\r\n", "\n")
        cabeza, _, texto = crudo.partition("\n\n")
        estado = int(cabeza.split()[1]) if cabeza.startswith("HTTP/") else 0
        if mostrar:
            visibles = " ".join(f"-H '{c}'" for c in cabeceras)
            quien = "(con credenciales) " if credenciales else "(sin credenciales) " if "mesa" in ruta else ""
            self.anotar(f"$ curl -X {metodo} {quien}{visibles} {ruta}".replace("  ", " "))
            self.anotar(f"  HTTP {estado}")
            for linea in cabeza.split("\n")[1:]:
                if linea.lower().startswith(("www-authenticate", "cache-control", "content-type")):
                    self.anotar(f"  {linea}")
            self.anotar(f"  {texto[:120] + ' ...' if resumir else texto}")
        try:
            return estado, json.loads(texto)
        except ValueError:
            return estado, texto


def recorrido(c: Corrida, modo: str) -> None:
    hilo = str(uuid.uuid4())
    estado, salud = c.curl("GET", "/api/salud")
    c.comprobar(estado == 200 and salud["agentes"] == modo, f"salud responde y dice agentes={modo}")

    cuerpo = {"id_mensaje": str(uuid.uuid4()), "texto": MENSAJE}
    c.anotar(f"\n# Cuerpo del mensaje (sintético): {json.dumps(cuerpo, ensure_ascii=False)}")
    inicio = time.monotonic()
    estado, chat = c.curl("POST", f"/api/hilos/{hilo}/mensajes", cuerpo=cuerpo)
    c.anotar(f"  tiempo de respuesta: {time.monotonic() - inicio:.1f} s")
    en_revision = estado == 200 and chat["estado"] == "en_revision"
    c.comprobar(en_revision, "el mensaje queda en_revision")
    if not en_revision:
        c.anotar("  Se detiene aquí: no se manda otro mensaje (no se gastan más llamadas).")
        return
    c.comprobar("folio" not in chat["datos"], "antes de aprobar no hay folio, solo la referencia provisional")

    estado, _ = c.curl("GET", "/api/mesa/solicitudes")
    c.comprobar(estado == 401, "la lista de la mesa sin credenciales da 401")
    estado, lista = c.curl("GET", "/api/mesa/solicitudes", credenciales=True)
    propia = next((s for s in lista if s["referencia"] == chat["datos"]["referencia"]), None)
    c.comprobar(estado == 200 and propia is not None, "con credenciales la lista trae la solicitud")
    base = f"/api/mesa/solicitudes/{propia['id']}"
    estado, borrador = c.curl("GET", base, credenciales=True)
    c.comprobar(estado == 200 and len(borrador["descripcion"]) == 5, "el borrador trae las cinco líneas")
    estado, _ = c.curl("POST", f"{base}/aprobar", credenciales=True, cabeceras=("Sec-Fetch-Site: cross-site",))
    c.comprobar(estado == 403, "aprobar desde otro sitio se niega")

    estado, primera = c.curl("POST", f"{base}/aprobar", credenciales=True)
    c.comprobar(estado == 200 and primera["tipo"] == "aprobada", "aprobar devuelve el folio")
    estado, segunda = c.curl("POST", f"{base}/aprobar", credenciales=True)
    c.comprobar(
        segunda.get("tipo") == "ya_decidida" and segunda.get("folio") == primera.get("folio"),
        "la segunda aprobación responde ya_decidida con el mismo folio",
    )
    estado, chat = c.curl("GET", f"/api/hilos/{hilo}")
    c.comprobar(chat["estado"] == "aprobada" and chat["datos"]["folio"] == primera["folio"], "el chat ve el folio")

    with sqlite3.connect(BACKEND / "estado-api" / "mesa.db") as base_de_datos:
        folios = [f[0] for f in base_de_datos.execute("SELECT folio FROM tickets WHERE id_hilo = ?", (hilo,))]
    c.anotar(f"$ SELECT folio FROM tickets WHERE id_hilo = '{hilo}'  ->  {folios}")
    c.comprobar(folios == [primera["folio"]], "en mesa.db hay exactamente un ticket y un folio de ese hilo")


def paginas(c: Corrida) -> None:
    c.anotar("\n# El mismo servidor entrega el frontend compilado (si existe frontend/dist)")
    if not (BACKEND.parent / "frontend" / "dist" / "index.html").is_file():
        c.anotar("  frontend/dist no existe en esta máquina: no se comprueba.")
        return
    estado, _ = c.curl("GET", "/", resumir=True)
    c.comprobar(estado == 200, "/ entrega la página")
    estado, _ = c.curl("GET", "/mesa/solicitudes")
    c.comprobar(estado == 401, "/mesa/solicitudes sin credenciales da 401")
    estado, _ = c.curl("GET", "/mesa/solicitudes", credenciales=True, resumir=True)
    c.comprobar(estado == 200, "/mesa/solicitudes con credenciales entrega la página")


def correr(modo: str, destino: Path) -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    usuario, clave = "aprobador-humo", secrets.token_urlsafe(24)
    entorno = {
        **os.environ,
        "ARIADNA_AGENTES": modo, "MESA_APROBADOR_USUARIO": usuario, "MESA_APROBADOR_CLAVE": clave,
        "MESA_TRANSPORT": "stdio", "LANGSMITH_TRACING": "false", "LANGCHAIN_TRACING_V2": "false",
        "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1",
    }
    if modo == "gemini":
        orden = ["uv", "run", "--env-file", ".env", "python", str(ESTE), "servidor", str(puerto)]
        visible = "uv run --env-file .env python ../diseno/evidencia/api_humo.py servidor <puerto>"
    else:
        orden = ["uv", "run", "--env-file", ".env", "uvicorn", "ariadna.api:crear_app", "--factory",
                 "--host", "127.0.0.1", "--port", str(puerto)]
        visible = " ".join(orden[:-1]) + " <puerto>"

    with tempfile.TemporaryDirectory() as temporal:
        carpeta = Path(temporal)
        registro = carpeta / "servidor.log"
        c = Corrida(f"http://127.0.0.1:{puerto}", usuario, clave, carpeta)
        c.anotar(f"Corrida de humo de la API con ARIADNA_AGENTES={modo}, {datetime.now():%Y-%m-%d %H:%M}.")
        c.anotar(f"Servidor (desde backend/): {visible}")
        c.anotar("Entorno de la corrida: MESA_TRANSPORT=stdio, trazado de LangSmith apagado, correo simulado.")
        c.anotar("La clave de la mesa es aleatoria y no se escribe. Datos sintéticos.\n")
        with registro.open("wb") as salida_servidor:
            proceso = subprocess.Popen(orden, cwd=BACKEND, env=entorno, stdout=salida_servidor,
                                       stderr=subprocess.STDOUT)
            try:
                limite = time.monotonic() + 120
                while c.curl("GET", "/api/salud", mostrar=False)[0] != 200:
                    if proceso.poll() is not None or time.monotonic() > limite:
                        c.fallos.append("el servidor no arrancó")
                        c.anotar("  [FALLA] el servidor no arrancó")
                        break
                    time.sleep(0.5)
                else:
                    recorrido(c, modo)
                    paginas(c)
            except Exception as falla:  # noqa: BLE001 - se anota solo la clase
                c.fallos.append(type(falla).__name__)
                c.anotar(f"  [FALLA] el recorrido se cortó ({type(falla).__name__})")
            finally:
                if sys.platform == "win32":  # `uv run` crea un proceso hijo: hay que cerrar el arbol
                    subprocess.run(["taskkill", "/T", "/F", "/PID", str(proceso.pid)], capture_output=True, check=False)
                else:
                    proceso.terminate()
                proceso.wait(timeout=30)
        c.anotar("\n# Salida del servidor")
        c.anotar(registro.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").rstrip())

    c.anotar(f"\nRESULTADO: {'todo OK' if not c.fallos else 'FALLÓ: ' + '; '.join(c.fallos)}")
    texto = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[correo]", "\n".join(c.lineas) + "\n")
    secretos = [clave, *(os.environ.get(n, "") for n in NOMBRES_SECRETOS)]
    if any(len(s) >= 6 and s in texto for s in secretos) or "authorization:" in texto.lower():
        print("NO se guardó: la salida llevaba un valor secreto o la cabecera de autorización.")
        return 2
    destino.write_bytes(texto.encode("utf-8"))
    print(texto)
    return 1 if c.fallos else 0


if __name__ == "__main__":
    if sys.argv[1] == "servidor":
        servidor(int(sys.argv[2]))
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        raise SystemExit(correr(sys.argv[2], Path(sys.argv[3]).resolve()))
