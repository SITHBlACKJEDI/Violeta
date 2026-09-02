"""MCP: que Violeta use herramientas que nadie le escribió aquí.

Hasta hoy tenía veinte herramientas y las escribí yo todas a mano. Cada
capacidad nueva costaba un rato de programación, y eso pone un techo: Violeta
sabe hacer exactamente lo que a alguien le dio tiempo de enseñarle.

MCP quita ese techo. Es un protocolo para que un programa exponga herramientas
y otro las use. Hay servidores ya hechos para GitHub, Postgres, Slack, Blender,
navegadores, y para casi todo lo que se le ocurra a alguien. Se enchufan en
`data/mcp.json` y sus herramientas aparecen en la lista de Violeta como si
fueran suyas.

Deja de ser "veinte herramientas" y pasa a ser todas las que alguien escriba.

CÓMO FUNCIONA. El servidor es un proceso aparte. Se le habla por su entrada
estándar y contesta por su salida, con mensajes JSON-RPC 2.0, uno por línea.
El baile es siempre el mismo:

    initialize                -> el servidor dice quién es y qué sabe hacer
    notifications/initialized -> "recibido, empezamos"
    tools/list                -> qué herramientas tiene
    tools/call                -> úsala

Nada de esto necesita una librería: es `subprocess` y `json`, que ya vienen
con Python. En este proyecto no se añaden dependencias.

LO QUE NO PUEDE PASAR. Un servidor MCP es un programa de otro, y puede colgarse,
tardar, o no existir. Ninguna de las tres cosas puede tumbar a Violeta:

  - Todo lleva tiempo de espera. Nada bloquea para siempre.
  - Cada servidor tiene su hilo leyendo, para que un proceso mudo no congele
    a los demás.
  - El stderr se vacía aparte: si nadie lo lee, la tubería se llena y el
    servidor se queda tieso sin decir por qué.
  - Si uno falla, se anota en la bitácora y los otros siguen.
"""
from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

_POR_DEFECTO = Path(__file__).parent.parent / "data" / "mcp.json"

ESPERA_ARRANQUE = 25      # el primer npx se baja medio internet
ESPERA_PETICION = 30
ESPERA_LLAMADA = 120      # una herramienta puede tardar de verdad

# El que hablan casi todos los servidores que hay hoy. Si el servidor contesta
# con otra, se acepta la suya: quien manda es el que ya está corriendo.
VERSION_PROTOCOLO = "2024-11-05"

_SERVIDORES: dict[str, "Servidor"] | None = None
_CERROJO = threading.Lock()


def _ruta_config() -> Path:
    base = os.environ.get("VIOLETA_DATA_DIR")
    return Path(base) / "mcp.json" if base else _POR_DEFECTO


def cargar_config() -> dict:
    try:
        return json.loads(_ruta_config().read_text(encoding="utf-8"))
    except Exception:
        return {"servidores": {}}


def guardar_config(cfg: dict) -> None:
    ruta = _ruta_config()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(cfg, ensure_ascii=False, indent=2),
                    encoding="utf-8")


def _anotar(que: str) -> None:
    """A la bitácora. Un servidor que no arranca tiene que dejar rastro:
    hasta ahora el único detector de averías era Alfa."""
    try:
        from .bitacora import anotar
        anotar("mcp", que)
    except Exception:
        pass


def _resolver(comando: str) -> str:
    """En Windows `npx` es `npx.cmd`, y subprocess sin shell no lo encuentra.

    Buscarlo aquí evita tener que usar shell=True, que es peor: con shell, los
    argumentos con espacios se reinterpretan y acabas ejecutando otra cosa.
    """
    hallado = shutil.which(comando)
    if hallado:
        return hallado
    if sys.platform == "win32":
        for ext in (".cmd", ".bat", ".exe"):
            hallado = shutil.which(comando + ext)
            if hallado:
                return hallado
    return comando


class Servidor:
    """Un servidor MCP: su proceso, su hilo lector y sus herramientas."""

    def __init__(self, nombre: str, cfg: dict):
        self.nombre = nombre
        self.comando = cfg.get("comando") or cfg.get("command") or ""
        self.args = list(cfg.get("args") or [])
        self.env = dict(cfg.get("env") or {})
        self.cwd = cfg.get("cwd") or None
        # Un servidor puede traer catorce herramientas y que solo interesen
        # tres. Cada una que se declara son ~440 caracteres de prompt: el
        # server-filesystem solo hace crecer el prompt un 80%, y encima sus
        # herramientas duplican las suyas. Un modelo de 30B eligiendo entre
        # `fs_read` y `mcp_archivos_read_file` acaba tanteando.
        self.solo = set(cfg.get("solo") or [])
        self.excepto = set(cfg.get("excepto") or [])
        self.proceso: subprocess.Popen | None = None
        self.tools: list[dict] = []
        self.ofrecidas = 0        # cuantas trae antes de filtrar
        self.error = ""
        self.info = {}
        self._respuestas: dict[int, queue.Queue] = {}
        self._siguiente_id = 1
        self._escribir = threading.Lock()
        self._registro = threading.Lock()

    # --- el proceso --------------------------------------------------------

    def vivo(self) -> bool:
        return bool(self.proceso and self.proceso.poll() is None)

    def arrancar(self) -> bool:
        if self.vivo():
            return True
        if not self.comando:
            self.error = "sin comando"
            return False
        entorno = {**os.environ, **self.env}
        try:
            self.proceso = subprocess.Popen(
                [_resolver(self.comando), *self.args],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, cwd=self.cwd, env=entorno,
                text=True, encoding="utf-8", errors="replace", bufsize=1,
                creationflags=(subprocess.CREATE_NO_WINDOW
                               if sys.platform == "win32" else 0))
        except FileNotFoundError:
            self.error = f"no encuentro el comando '{self.comando}'"
            _anotar(f"{self.nombre}: {self.error}")
            return False
        except Exception as e:
            self.error = f"no arranca: {e}"
            _anotar(f"{self.nombre}: {self.error}")
            return False

        threading.Thread(target=self._leer, daemon=True).start()
        threading.Thread(target=self._drenar_stderr, daemon=True).start()
        return self._saludar()

    def _leer(self) -> None:
        """Un hilo por servidor leyendo su salida y repartiendo respuestas.

        Sin esto habría que leer justo cuando toca, y un servidor que tarda
        en contestar dejaría a los demás esperando su turno.
        """
        proc = self.proceso
        try:
            for linea in proc.stdout:
                linea = (linea or "").strip()
                if not linea:
                    continue
                try:
                    msg = json.loads(linea)
                except Exception:
                    continue          # muchos servidores escupen logs sueltos
                ident = msg.get("id")
                if ident is None:
                    continue          # una notificación suya; no la espera nadie
                with self._registro:
                    buzon = self._respuestas.pop(ident, None)
                if buzon:
                    buzon.put(msg)
        except Exception:
            pass

    def _drenar_stderr(self) -> None:
        """El stderr hay que vaciarlo aunque no interese. Si se llena la
        tubería, el servidor se bloquea escribiendo y parece colgado."""
        proc = self.proceso
        try:
            for linea in proc.stderr:
                if linea and self.error == "" and "error" in linea.lower():
                    self.error = linea.strip()[:200]
        except Exception:
            pass

    # --- hablar con él -----------------------------------------------------

    def _enviar(self, mensaje: dict) -> bool:
        if not self.vivo():
            return False
        try:
            with self._escribir:
                self.proceso.stdin.write(json.dumps(mensaje) + "\n")
                self.proceso.stdin.flush()
            return True
        except Exception as e:
            self.error = f"se corto la conexion: {e}"
            return False

    def pedir(self, metodo: str, params: dict | None = None,
              espera: float = ESPERA_PETICION) -> dict:
        """Una petición con respuesta. Devuelve {ok, resultado|error}."""
        with self._registro:
            ident = self._siguiente_id
            self._siguiente_id += 1
            buzon: queue.Queue = queue.Queue(maxsize=1)
            self._respuestas[ident] = buzon

        if not self._enviar({"jsonrpc": "2.0", "id": ident,
                             "method": metodo, "params": params or {}}):
            with self._registro:
                self._respuestas.pop(ident, None)
            return {"ok": False, "error": self.error or "no se pudo enviar"}

        try:
            msg = buzon.get(timeout=espera)
        except queue.Empty:
            with self._registro:
                self._respuestas.pop(ident, None)
            return {"ok": False,
                    "error": f"{self.nombre} no contesto en {espera:.0f}s"}

        if "error" in msg:
            err = msg["error"]
            return {"ok": False,
                    "error": str(err.get("message") or err)[:300]}
        return {"ok": True, "resultado": msg.get("result") or {}}

    def notificar(self, metodo: str, params: dict | None = None) -> None:
        self._enviar({"jsonrpc": "2.0", "method": metodo, "params": params or {}})

    def _saludar(self) -> bool:
        """El apretón de manos. Sin esto el servidor no acepta nada más."""
        r = self.pedir("initialize", {
            "protocolVersion": VERSION_PROTOCOLO,
            "capabilities": {},
            "clientInfo": {"name": "Violeta", "version": "1.0"},
        }, espera=ESPERA_ARRANQUE)
        if not r["ok"]:
            self.error = r["error"]
            _anotar(f"{self.nombre}: no saluda — {self.error}")
            return False
        self.info = r["resultado"].get("serverInfo") or {}
        self.notificar("notifications/initialized")
        return self.listar()

    def listar(self) -> bool:
        r = self.pedir("tools/list")
        if not r["ok"]:
            self.error = r["error"]
            _anotar(f"{self.nombre}: no lista herramientas — {self.error}")
            return False
        todas = list(r["resultado"].get("tools") or [])
        self.tools = [t for t in todas
                      if (not self.solo or t.get("name") in self.solo)
                      and t.get("name") not in self.excepto]
        self.ofrecidas = len(todas)
        return True

    def llamar(self, herramienta: str, args: dict) -> dict:
        r = self.pedir("tools/call", {"name": herramienta,
                                      "arguments": args or {}},
                       espera=ESPERA_LLAMADA)
        if not r["ok"]:
            return {"success": False, "error": r["error"]}
        res = r["resultado"]
        # La respuesta viene en trozos con tipo. Se aplana a texto: es lo que
        # el modelo puede leer, y lo que no es texto se nombra en vez de
        # colarse como un volcado ilegible.
        piezas = []
        for c in (res.get("content") or []):
            if c.get("type") == "text":
                piezas.append(c.get("text") or "")
            else:
                piezas.append(f"[{c.get('type')}]")
        texto = "\n".join(p for p in piezas if p).strip()
        if res.get("isError"):
            return {"success": False, "error": texto or "la herramienta fallo"}
        return {"success": True, "texto": texto,
                "estructurado": res.get("structuredContent")}

    def parar(self) -> None:
        if not self.proceso:
            return
        try:
            self.proceso.terminate()
            self.proceso.wait(timeout=3)
        except Exception:
            try:
                self.proceso.kill()
            except Exception:
                pass
        # Las tuberias se cierran a mano. Violeta puede encender y apagar
        # servidores durante horas, y cada uno deja tres descriptores: eso
        # acaba siendo un "too many open files" a las tres de la manana.
        for tuberia in (self.proceso.stdin, self.proceso.stdout,
                        self.proceso.stderr):
            try:
                if tuberia:
                    tuberia.close()
            except Exception:
                pass
        self.proceso = None


# --- El conjunto -----------------------------------------------------------

def servidores(refrescar: bool = False) -> dict[str, Servidor]:
    """Los servidores declarados y arrancados. Se arrancan una vez.

    Perezoso a propósito: si Alfa no usa MCP, no se lanza ni un proceso.
    """
    global _SERVIDORES
    with _CERROJO:
        if _SERVIDORES is not None and not refrescar:
            return _SERVIDORES
        if _SERVIDORES:
            for s in _SERVIDORES.values():
                s.parar()
        _SERVIDORES = {}
        for nombre, cfg in (cargar_config().get("servidores") or {}).items():
            if cfg.get("activo") is False:
                continue
            s = Servidor(nombre, cfg)
            try:
                s.arrancar()
            except Exception as e:
                s.error = str(e)[:200]
                _anotar(f"{nombre}: {s.error}")
            _SERVIDORES[nombre] = s
        return _SERVIDORES


def _limpiar(nombre: str) -> str:
    return "".join(c if c.isalnum() else "_" for c in nombre).strip("_")


def nombre_violeta(servidor: str, herramienta: str) -> str:
    """Cómo se llama aquí dentro. Con prefijo para que no choque con las
    suyas, y para que se vea de un vistazo qué viene de fuera."""
    return f"mcp_{_limpiar(servidor)}_{_limpiar(herramienta)}"


def herramientas() -> list[dict]:
    """Las de todos los servidores, con la forma que usa AGENT_TOOLS."""
    salida = []
    for nombre, s in servidores().items():
        for t in s.tools:
            esquema = t.get("inputSchema") or {}
            props = esquema.get("properties") or {}
            obligatorios = set(esquema.get("required") or [])
            args = {}
            for campo, spec in props.items():
                tipo = spec.get("type", "string")
                desc = (spec.get("description") or "").strip()
                marca = "" if campo in obligatorios else " opcional"
                args[campo] = f"{tipo}{marca}" + (f" — {desc}" if desc else "")
            salida.append({
                "name": nombre_violeta(nombre, t["name"]),
                "description": ((t.get("description") or t["name"]).strip()
                                + f" [via MCP: {nombre}]"),
                "args": args,
                "requires_confirm": True,   # es código de otro; se pregunta
                "mcp": {"servidor": nombre, "herramienta": t["name"]},
            })
    return salida


def ejecutar(nombre: str, args: dict) -> dict:
    """Llama a una herramienta MCP por su nombre de aquí dentro."""
    for srv, s in servidores().items():
        for t in s.tools:
            if nombre_violeta(srv, t["name"]) == nombre:
                if not s.vivo():
                    return {"success": False,
                            "error": f"el servidor {srv} se ha caido"}
                return s.llamar(t["name"], args)
    return {"success": False, "error": f"no existe la herramienta MCP '{nombre}'"}


def estado() -> dict:
    """Qué hay enchufado, para que ella misma pueda contarlo."""
    lista = []
    for nombre, s in servidores().items():
        lista.append({
            "servidor": nombre,
            "vivo": s.vivo(),
            "programa": (s.info.get("name") or s.comando),
            "herramientas": [t["name"] for t in s.tools],
            "cuantas": len(s.tools),
            "ofrecidas": s.ofrecidas,
            "error": s.error,
        })
    declarados = len((cargar_config().get("servidores") or {}))
    return {"servidores": lista, "declarados": declarados,
            "activos": sum(1 for x in lista if x["vivo"]),
            "herramientas_totales": sum(x["cuantas"] for x in lista)}


def parar_todos() -> None:
    global _SERVIDORES
    with _CERROJO:
        for s in (_SERVIDORES or {}).values():
            s.parar()
        _SERVIDORES = None
