"""El crítico de Violeta: que «hecho» signifique hecho.

POR QUÉ EXISTE
--------------
Hasta el 7 de septiembre de 2026 el bucle del agente decía «hecho» porque el
modelo decía «hecho». Así nació el CustomTkinter «100% funcional» que no abría
—solo había comprobado que compilara— y así el 2 de septiembre la carpeta del
Snake quedó vacía con un «¡ya está!» encima. SPEC §6 lo llamaba «verificación
que EJECUTA, no que lee», y estaba en la lista de lo que faltaba.

Esto es el Gauntlet Loop de Matt Shumer metido dentro del bucle, con UNA pieza
y UNA ronda porque hay un solo GPU a 33 tok/s y cada ronda son minutos:

  1. COMPROBACIÓN MECÁNICA, sin modelo, en segundos. ¿Existe el archivo que
     dijo escribir? ¿Compila el .py? ¿Parsea el .json? ¿El .html cierra lo que
     abre, y su JavaScript pasa `node --check`? Determinista. Caza la mentira
     al nivel de «ni siquiera parsea».

  2. UN CRÍTICO CON CONTEXTO LIMPIO. Otra llamada al modelo que recibe la
     instrucción original, los archivos —su contenido REAL, recortado— y los
     veredictos mecánicos. Y nada más: NI EL HISTORIAL NI LAS RAZONES DEL
     CONSTRUCTOR. El constructor ha visto cada decisión que tomó y es muy bueno
     explicando por qué su trabajo es razonable. No queremos razonable:
     queremos un juicio que no le deba nada.

LO QUE NO HACE, A PROPÓSITO
---------------------------
No EJECUTA el código que el modelo escribió. Compilar es leer; ejecutar es
actuar, y la regla 2 del SPEC dice que actuar pide permiso. Cuando Alfa pide
«ejecútalo», ya existe `python_run` con su confirmación. Aquí se llega hasta
donde se puede llegar sin tocar nada: compilar, parsear, comprobar sintaxis.

Y nunca tumba la tarea. Un crítico que se cae y deja al agente mudo es peor
que no tener crítico. Todo aquí devuelve algo, siempre.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

from .filesystem import is_path_allowed

ESCRIBEN = ("fs_write", "fs_edit")

# Cuánto del archivo ve el crítico. Un Snake son 300 líneas; con 80 se ve la
# estructura, los ids del canvas y el bucle del juego. Más es pagar tokens
# para que el modelo se salte lo del medio.
LINEAS_AL_CRITICO = 80
CARACTERES_AL_CRITICO = 6000


# ------------------------------------------------------------ qué se escribió

def artefactos_escritos(history, cwd: str) -> list[str]:
    """Las rutas que la tarea escribió o editó, en orden y sin repetir.

    Relativas se resuelven contra el cwd del agente, con barras hacia delante
    porque así las escribe el modelo y así las compara todo lo demás.
    """
    vistos: list[str] = []
    for h in history or []:
        if h.get("action") not in ESCRIBEN:
            continue
        ruta = str((h.get("args") or {}).get("path") or "").strip()
        if not ruta:
            continue
        if not Path(ruta).is_absolute():
            ruta = f"{str(cwd).rstrip('/').rstrip(chr(92))}/{ruta}"
        ruta = ruta.replace("\\", "/")
        if ruta not in vistos:
            vistos.append(ruta)
    return vistos


# --------------------------------------------------------- comprobación mecánica

def _res(ruta, tipo, ok, detalle) -> dict:
    return {"ruta": str(ruta), "tipo": tipo, "ok": ok, "detalle": detalle}


class _Estructura(HTMLParser):
    """Cuenta lo que abre y lo que cierra, y guarda los <script> inline.

    No es un validador de HTML: es lo mínimo para pillar un <body> sin cerrar
    o un <div> de más, que es lo que rompe una página «que no abre».
    """
    CONTENEDORES = {"html", "head", "body", "div", "section", "main", "canvas",
                    "script", "style", "table", "ul", "ol", "form", "header",
                    "footer", "nav", "article", "aside", "span", "p", "button"}

    def __init__(self):
        super().__init__()
        self.abiertos: dict[str, int] = {}
        self.scripts: list[str] = []
        self._en_script = False
        self._script: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.CONTENEDORES:
            self.abiertos[tag] = self.abiertos.get(tag, 0) + 1
        if tag == "script" and not any(k == "src" for k, _ in attrs):
            self._en_script = True
            self._script = []

    def handle_endtag(self, tag):
        if tag in self.CONTENEDORES:
            self.abiertos[tag] = self.abiertos.get(tag, 0) - 1
        if tag == "script" and self._en_script:
            self._en_script = False
            codigo = "".join(self._script).strip()
            if codigo:
                self.scripts.append(codigo)

    def handle_data(self, data):
        if self._en_script:
            self._script.append(data)


def _node() -> str | None:
    return shutil.which("node")


def _js_compila(codigo: str) -> tuple[bool | None, str]:
    """`node --check` sobre un archivo temporal. None si no hay node."""
    node = _node()
    if not node:
        return None, "sin node: el JavaScript no se comprobó"
    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False,
                                         encoding="utf-8") as f:
            f.write(codigo)
            tmp = f.name
        p = subprocess.run([node, "--check", tmp], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=20,
                           creationflags=(subprocess.CREATE_NO_WINDOW
                                          if sys.platform == "win32" else 0))
        if p.returncode == 0:
            return True, "javascript: sintaxis correcta"
        # La primera línea útil del error, sin la ruta del temporal.
        err = (p.stderr or "").strip().splitlines()
        util = next((l for l in err if l.strip() and tmp not in l), err[0] if err else "?")
        return False, f"javascript: {util.strip()[:200]}"
    except Exception as e:
        return None, f"javascript: no se pudo comprobar ({e})"
    finally:
        try:
            if tmp:
                Path(tmp).unlink(missing_ok=True)
        except Exception:
            pass


def _comprobar_uno(ruta_str: str, cwd: str) -> dict:
    if not isinstance(ruta_str, str) or not ruta_str.strip():
        return _res(ruta_str, "?", None, "ruta vacía")
    ruta = Path(ruta_str)
    if not ruta.is_absolute():
        ruta = Path(cwd) / ruta

    # Leer fuera del sandbox es tan prohibido como escribir fuera.
    if not is_path_allowed(str(ruta)):
        return _res(ruta, "?", None, "fuera del sandbox: no se abre")

    # El fallo más importante de todos: dijo que lo escribió y no está.
    if not ruta.exists():
        return _res(ruta, "?", False, "no existe: la tarea dijo escribirlo y no está en el disco")
    if not ruta.is_file():
        return _res(ruta, "?", None, "es una carpeta, no un archivo")

    ext = ruta.suffix.lower()
    try:
        texto = ruta.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return _res(ruta, "?", False, f"no se pudo leer: {e}")

    if ext == ".py":
        try:
            compile(texto, str(ruta), "exec")   # parsea, NO ejecuta
            return _res(ruta, "python", True, "compila")
        except SyntaxError as e:
            return _res(ruta, "python", False,
                        f"no compila: línea {e.lineno}: {e.msg}")
        except Exception as e:
            return _res(ruta, "python", False, f"no compila: {e}")

    if ext == ".json":
        try:
            json.loads(texto)
            return _res(ruta, "json", True, "json válido")
        except Exception as e:
            return _res(ruta, "json", False, f"json inválido: {str(e)[:160]}")

    if ext in (".js", ".mjs"):
        ok, det = _js_compila(texto)
        return _res(ruta, "javascript", ok, det)

    if ext in (".html", ".htm"):
        p = _Estructura()
        try:
            p.feed(texto)
            p.close()
        except Exception as e:
            return _res(ruta, "html", False, f"html ilegible: {e}")
        sin_cerrar = [t for t, n in p.abiertos.items() if n > 0]
        de_mas = [t for t, n in p.abiertos.items() if n < 0]
        problemas = []
        if sin_cerrar:
            problemas.append("sin cerrar: " + ", ".join(f"<{t}>" for t in sin_cerrar))
        if de_mas:
            problemas.append("cierres de más: " + ", ".join(f"</{t}>" for t in de_mas))
        if problemas:
            return _res(ruta, "html", False, "html mal formado — " + "; ".join(problemas))
        # La estructura está bien: ahora el JavaScript de dentro, que es lo
        # que hace que una página «no abra» aunque el HTML sea perfecto.
        notas = ["html bien formado"]
        for i, codigo in enumerate(p.scripts, 1):
            ok, det = _js_compila(codigo)
            if ok is False:
                return _res(ruta, "html", False,
                            f"html bien formado pero el <script> {i} no: {det}")
            notas.append(det if ok is None else f"<script> {i} correcto")
        return _res(ruta, "html", True, "; ".join(notas))

    return _res(ruta, ext.lstrip(".") or "?", None,
                "sin comprobación aplicable a este tipo de archivo")


def comprobar(rutas, cwd: str) -> list[dict]:
    """Una comprobación por ruta. Nunca lanza; siempre devuelve una por entrada."""
    salida = []
    for r in rutas or []:
        try:
            salida.append(_comprobar_uno(r, cwd))
        except Exception as e:
            salida.append(_res(r, "?", None, f"la comprobación falló: {e}"))
    return salida


# ------------------------------------------------------------------ el crítico

SISTEMA_CRITICO = (
    "Eres un revisor independiente. No has hecho este trabajo y no conoces "
    "las razones de quien lo hizo: solo ves lo que te pongo. Tu tarea es decir "
    "si los archivos CUMPLEN lo que el usuario pidió, mirando su contenido "
    "real y las comprobaciones mecánicas. Sé duro: «bastante bien» no cumple. "
    "Si un archivo no existe o no compila, NO cumple. "
    "Contesta SOLO con un objeto JSON, sin nada más, con esta forma exacta: "
    '{"cumple": true o false, "hueco": "el mayor problema que queda, en una frase, '
    'o cadena vacía si cumple", "motivo": "por qué, en una frase"}'
)


def _recortar(texto: str) -> str:
    lineas = texto.splitlines()
    corte = "\n".join(lineas[:LINEAS_AL_CRITICO])
    if len(lineas) > LINEAS_AL_CRITICO:
        corte += f"\n… (+{len(lineas) - LINEAS_AL_CRITICO} líneas)"
    if len(corte) > CARACTERES_AL_CRITICO:
        corte = corte[:CARACTERES_AL_CRITICO] + "\n… (recortado)"
    return corte


def _prompt_critico(instruccion: str, comprobaciones: list[dict]) -> str:
    partes = [f"LO QUE PIDIÓ EL USUARIO:\n{instruccion}\n",
              "LOS ARCHIVOS QUE LA TAREA PRODUJO, con la comprobación mecánica de cada uno:"]
    for c in comprobaciones:
        ok = c.get("ok")
        veredicto = "OK" if ok is True else "NO" if ok is False else "SIN COMPROBACIÓN"
        partes.append(f"\n--- {c['ruta']}  [{c.get('tipo','?')}]  {veredicto}: {c.get('detalle','')}")
        ruta = Path(str(c["ruta"]))
        if ok is not None and ruta.is_file() and is_path_allowed(str(ruta)):
            try:
                partes.append(_recortar(ruta.read_text(encoding="utf-8", errors="replace")))
            except Exception:
                partes.append("(no se pudo leer el contenido)")
    partes.append("\n¿Cumplen estos archivos lo que pidió el usuario? Contesta con el JSON.")
    return "\n".join(partes)


def _extraer_json(texto: str) -> dict | None:
    if not texto:
        return None
    texto = re.sub(r"```(?:json)?", "", texto)
    i = texto.find("{")
    j = texto.rfind("}")
    if i < 0 or j <= i:
        return None
    try:
        d = json.loads(texto[i:j + 1])
        return d if isinstance(d, dict) else None
    except Exception:
        return None


def criticar(instruccion: str, comprobaciones: list[dict], router) -> dict:
    """Un juicio con contexto limpio. Devuelve {cumple, hueco, motivo}. Nunca lanza.

    `cumple` es True, False o None (no concluyente: el modelo no contestó en
    formato, o falló). None nunca se convierte en «hecho»: se dice tal cual.
    """
    if not comprobaciones:
        return {"cumple": None, "hueco": "nada que verificar: la tarea no escribió archivos",
                "motivo": ""}

    # Si la mecánica ya dice NO, el crítico lo ve en mayúsculas. Pero se le
    # pregunta igual: el hueco que nombre es lo que se le devuelve al
    # constructor, y «no compila» solo no dice qué arreglar.
    try:
        r = router.generate(_prompt_critico(instruccion, comprobaciones),
                            SISTEMA_CRITICO, 0.0, grammar=None)
    except Exception as e:
        return {"cumple": None, "hueco": f"el crítico falló: {e}", "motivo": ""}

    contenido = (r or {}).get("content") if isinstance(r, dict) else None
    d = _extraer_json(contenido or "")
    if not d or "cumple" not in d:
        return {"cumple": None,
                "hueco": "el crítico no contestó en el formato pedido; no se da por verificado",
                "motivo": (contenido or "")[:200]}

    cumple = d.get("cumple")
    if isinstance(cumple, str):
        cumple = cumple.strip().lower() in ("true", "sí", "si", "yes")
    return {"cumple": bool(cumple) if cumple is not None else None,
            "hueco": str(d.get("hueco") or ""),
            "motivo": str(d.get("motivo") or "")}
