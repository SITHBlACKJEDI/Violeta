"""Lo que Violeta sabe de sí misma, GENERADO DEL CÓDIGO. Nunca escrito a mano.

POR QUÉ EXISTE
--------------
El 6 de septiembre de 2026 Alfa le preguntó a Violeta qué debería tener una
aplicación agéntica como ella. Recomendó nueve dependencias nuevas —chroma-db,
faiss, pydantic, jsonschema, Jinja2, Textual, Rich, prompt_toolkit,
llama-cpp-python— cuando la primera regla no negociable del proyecto son CINCO
dependencias y ni una más. Dibujó una estructura `violeta_app/models/tools/`
que no es la suya. Y de veinte botones que propuso, trece ya existían.

No era falta de inteligencia. Era que NADA LE DECÍA QUÉ ES. Describía una
aplicación que había leído en alguna parte, no la que la estaba ejecutando.

POR QUÉ NO SE ESCRIBE A MANO
----------------------------
Un manual de sus botones escrito a mano envejece en una semana, y una Violeta
que se describe con un manual viejo miente igual que una que se inventa la
descripción: con la misma seguridad. Todo lo que hay aquí se LEE del repo en el
momento de preguntar:

    requirements.txt      -> las dependencias
    ui/index.html         -> los botones, los ids, las vistas
    server.py             -> los endpoints y para qué sirve cada uno
    el bloque de tools    -> las herramientas del agente
    data/motores.json     -> los modelos que puede cargar
    SPEC.md §2            -> las reglas que no negocia
    las carpetas del repo -> su estructura real

Si mañana alguien añade un botón, la ficha lo sabe sin que nadie la toque. Y
hay pruebas que fallan si la ficha y la realidad se separan: ver
tests/test_autoconocimiento.py.

DOS TAMAÑOS, POR EL COSTE
-------------------------
`ficha_corta()` son ~250 tokens y va en el prompt del chat, porque es donde
Violeta dijo las tonterías y el chat no tiene herramientas. Es ESTÁTICA
mientras no cambien los archivos, así que llama.cpp la cachea con el resto del
prefijo: cuesta una vez y después nada.

`consultar(tema)` es el detalle —los 71 botones con su rótulo, los 103
endpoints— y no va en el prompt: va detrás de una herramienta que el agente
llama cuando le preguntan. Meter eso en cada mensaje sería pagar dos mil tokens
por una pregunta que se hace una vez al mes.
"""
from __future__ import annotations

import os
import re
from html.parser import HTMLParser
from pathlib import Path

RAIZ = Path(__file__).parent.parent

_FUENTES = {
    "requisitos": RAIZ / "requirements.txt",
    "interfaz": RAIZ / "ui" / "index.html",
    "servidor": RAIZ / "server.py",
    "spec": RAIZ / "SPEC.md",
    "motores": RAIZ / "data" / "motores.json",
    # La seleccion de modelo tambien: cambia sin que cambie ningun otro
    # archivo, y la ficha la nombra. Sin esto, Alfa cambiaba de modelo y la
    # ficha seguia diciendo el viejo hasta que alguien tocara la interfaz.
    "seleccion": RAIZ / "data" / "model_selections.json",
}

TEMAS = ("dependencias", "botones", "vistas", "endpoints", "herramientas",
         "modelos", "reglas", "estructura", "piezas", "formatos", "todo")

# La carpeta de modulos de la interfaz. No es un archivo suelto como los de
# _FUENTES: se listan todos los que haya.
_JS = RAIZ / "ui" / "js"


# ----------------------------------------------------------------- lectura

def _leer(clave: str) -> str:
    try:
        return _FUENTES[clave].read_text(encoding="utf-8")
    except Exception:
        return ""


def dependencias() -> list[str]:
    """Los nombres de requirements.txt, sin versiones ni comentarios."""
    out = []
    for linea in _leer("requisitos").splitlines():
        linea = linea.split("#", 1)[0].strip()
        if not linea:
            continue
        out.append(re.split(r"[<>=!~\[; ]", linea, 1)[0].strip().lower())
    return out


class _Botones(HTMLParser):
    """Saca cada <button> con la etiqueta que una persona leería.

    La etiqueta, por orden de preferencia: `title`, `aria-label`, el texto
    dentro. Los botones que solo tienen un icono y ninguna de las tres son
    botones que tampoco entiende el usuario, y aquí salen como «(sin rótulo)»:
    que se vea es la mitad de arreglarlo.
    """

    def __init__(self):
        super().__init__()
        self.botones: list[dict] = []
        self._abierto: dict | None = None
        self._texto: list[str] = []
        self._vistas: set[str] = set()
        self._paneles: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get("data-vista"):
            self._vistas.add(a["data-vista"])
        if tag == "aside" and a.get("id"):
            self._paneles.append(a["id"])
        if tag == "button":
            self._abierto = {"id": a.get("id", ""), "title": a.get("title", ""),
                             "aria": a.get("aria-label", "")}
            self._texto = []

    def handle_data(self, data):
        if self._abierto is not None:
            t = data.strip()
            if t:
                self._texto.append(t)

    def handle_endtag(self, tag):
        if tag == "button" and self._abierto is not None:
            b = self._abierto
            rotulo = b["title"] or b["aria"] or " ".join(self._texto).strip()
            # "Biblioteca 0": el 0 es el contador de al lado, no el nombre.
            rotulo = re.sub(r"\s+\d+$", "", rotulo)
            self.botones.append({"id": b["id"], "rotulo": rotulo or "(sin rótulo)"})
            self._abierto = None


def piezas() -> list[dict]:
    """Los modulos de `ui/js/`, con el titulo de su propia cabecera.

    HACIA FALTA porque `_interfaz()` solo ve `index.html`, y la mitad de lo
    que Violeta hace hoy lo dibuja JavaScript: las columnas del tablero, las
    pestañas de la biblioteca, el explorador de archivos. Sin esto, Violeta
    contestaba «tengo 4 vistas y 68 botones» y no sabia que tiene un
    explorador de disco, porque en el HTML no hay ni un boton suyo.

    El titulo NO se escribe aqui: se lee de la primera linea de comentario de
    cada archivo. Una lista escrita a mano se queda vieja el dia que alguien
    añada un modulo y no se acuerde de tocar este archivo — que es justo el
    fallo que este modulo entero existe para no tener.
    """
    fuera = []
    try:
        archivos = sorted(_JS.glob("*.js"))
    except Exception:
        return fuera
    for a in archivos:
        titulo = ""
        try:
            with a.open(encoding="utf-8") as fh:
                for _ in range(6):
                    linea = fh.readline()
                    if not linea:
                        break
                    t = linea.strip().lstrip("/*").strip()
                    # Las lineas de adorno («====», «-----») no son el titulo.
                    if t and not re.fullmatch(r"[=\-_*]{3,}", t):
                        titulo = t
                        break
        except Exception:
            pass
        fuera.append({"archivo": a.name, "titulo": titulo or "(sin cabecera)"})
    return fuera


def _interfaz() -> _Botones:
    p = _Botones()
    try:
        p.feed(_leer("interfaz"))
    except Exception:
        pass
    return p


def botones() -> list[dict]:
    return _interfaz().botones


def vistas() -> list[str]:
    return sorted(_interfaz()._vistas)


def paneles() -> list[str]:
    return _interfaz()._paneles


_DECORADOR = re.compile(
    r'^@app\.(get|post|put|delete|patch)\("([^"]+)"[^\n]*\n'
    r'(?:async )?def (\w+)\([^\n]*\n'
    r'(?:\s+"""([^\n"]*))?', re.M)


def endpoints() -> list[dict]:
    """Método, ruta y la primera línea del docstring, del propio server.py."""
    out = []
    for m in _DECORADOR.finditer(_leer("servidor")):
        metodo, ruta, nombre, doc = m.groups()
        out.append({"metodo": metodo.upper(), "ruta": ruta,
                    "que": (doc or "").strip().rstrip(".")})
    return out


def herramientas() -> list[str]:
    """Las del bloque que lee el modelo: la fuente de verdad de hoy."""
    try:
        from core.agent_mode import build_tools_block
        bloque = build_tools_block(str(RAIZ))
        return re.findall(r"^  - ([a-z_]+)\(", bloque, re.M)
    except Exception:
        return []


def modelos() -> dict:
    """Los de llama.cpp Y los que Ollama tiene descargados.

    HASTA EL 15 DE SEPTIEMBRE DE 2026 ESTO SÓLO SABÍA DE LLAMA.CPP, y por eso
    Alfa vio al agente dar siete pasos para contestar «qué modelos de Ollama
    tengo descargados»: `shell_run ollama list` (bloqueado por la whitelist),
    `fs_list` a una carpeta inventada, un `python_run` que no encontró nada,
    `where ollama`, un `--json` que no existe, un `python -c` que se rompía por
    las comillas, y por fin un `subprocess` que funcionó.

    Siete pasos, cuatro fallos y unos minutos — para una pregunta **sobre sí
    misma**, que es justo lo que `violeta_que_tengo` existe para contestar de
    una. No podía: aquí no estaba la respuesta.

    Se pregunta a Ollama por HTTP y no llamando al ejecutable: no depende de la
    whitelist del shell, ni de dónde esté instalado, ni de qué banderas soporte
    esa versión —el agente probó `--json` y esa versión no lo tiene—.

    Los de la nube se separan de los de verdad. Un modelo `:cloud` NO corre en
    la máquina de Alfa, y confundirlos es contestar justo lo contrario de lo
    que preguntó.
    """
    fuera = {"llamacpp": [], "ollama": [], "ollama_nube": [], "gb_ollama": 0.0,
             "chat": "", "agente": ""}
    try:
        from core.motores import modelos_declarados
        fuera["llamacpp"] = sorted(modelos_declarados())
    except Exception:
        pass
    try:
        from core.cerebro import seleccion_activa
        sel = seleccion_activa()
        fuera["chat"] = sel.get("chat_model", "")
        fuera["agente"] = sel.get("agent_model", "")
    except Exception:
        pass
    try:
        import requests

        from .red import base_ollama
        base = base_ollama()
        r = requests.get(f"{base}/api/tags", timeout=4)
        bytes_totales = 0
        for m in (r.json().get("models") or []):
            nombre = m.get("name", "")
            tam = m.get("size") or 0
            # Los de la nube llegan sin tamaño y con el tag marcado.
            if not tam or nombre.endswith(":cloud") or "-cloud" in nombre:
                fuera["ollama_nube"].append(nombre)
            else:
                fuera["ollama"].append({"nombre": nombre,
                                        "gb": round(tam / 1e9, 1)})
                bytes_totales += tam
        fuera["ollama"].sort(key=lambda x: -x["gb"])
        fuera["ollama_nube"].sort()
        fuera["gb_ollama"] = round(bytes_totales / 1e9, 1)
    except Exception:
        pass
    return fuera


def formatos() -> dict:
    """Qué archivos puede leer DE VERDAD, leído de donde se decide.

    POR QUÉ EXISTE ESTE TEMA — 15 de septiembre de 2026.

    Alfa le preguntó a Violeta qué formatos podía leer, pidiéndole
    explícitamente que fuera sincera. Contestó con una lista larga y bien
    presentada… sacada de conocimiento general sobre Python, no de su propio
    código. Recitó nombres de librerías (`PyPDF2`, `Pillow`, `PyMuPDF`,
    `python-docx`) que no aparecen en ninguna parte de este proyecto, y **no
    usó `violeta_que_tengo`**, cuya descripción dice literalmente «úsala
    SIEMPRE que te pregunten por ti; nunca lo supongas».

    Sólo que aunque la hubiera usado, no había tema que contestara esto. Un
    «no lo supongas» sin dónde mirarlo es una regla que no se puede cumplir.

    Dos cosas dijo mal, y las dos importan:

      · **Dijo que no podía leer `.docx`.** Era optimista: SÍ lo leía, y
        recibía 18.512 caracteres de basura ZIP con `success: True`. Arreglado
        el mismo día en `core/filesystem.py`.
      · **Dijo que no puede «ver» imágenes.** La aplicación SÍ las manda —ver
        `core/adjuntos.py`, base64 al campo `images`—. Quien no puede es el
        modelo que lleva puesto. Es un límite distinto y se arregla distinto:
        cargando un modelo con visión, no añadiendo una librería.

    Todo lo que sigue se lee de `BINARY_EXTS`, de `core/adjuntos.py` y de las
    capacidades del modelo vivo. Si mañana cambia el código, cambia esto.
    """
    fuera: dict = {"texto": [], "no_texto": [], "imagenes": False,
                   "ve_imagenes": False, "modelo": "", "convertibles": []}
    try:
        from core.filesystem import BINARY_EXTS
        fuera["no_texto"] = sorted(BINARY_EXTS)
    except Exception:
        pass
    try:
        from core.adjuntos import EXT_IMAGEN
        fuera["imagenes"] = sorted(EXT_IMAGEN)
    except Exception:
        pass
    try:
        from core.cerebro import estado
        e = estado()
        fuera["modelo"] = e.get("chat", {}).get("modelo", "")
        fuera["ve_imagenes"] = "vision" in (e.get("chat", {}).get("capacidades") or [])
    except Exception:
        pass
    return fuera


def reglas() -> list[str]:
    """Las nueve de SPEC §2, leídas del SPEC. Solo el título en negrita."""
    texto = _leer("spec")
    i = texto.find("## 2 ")
    if i < 0:
        return []
    j = texto.find("\n---", i)
    trozo = texto[i:j if j > 0 else None]
    return [r.strip().rstrip(".") for r in
            re.findall(r"^\d+\.\s+\*\*([^*]+)\*\*", trozo, re.M)]


def estructura() -> list[str]:
    """Las carpetas reales del repo, para que no se invente `violeta_app/`."""
    fuera = {"__pycache__", ".git", "node_modules", "memory", "docs",
             "ModelsInventary", "PrimeraCreacionDvioleta"}
    try:
        return sorted(p.name + "/" for p in RAIZ.iterdir()
                      if p.is_dir() and p.name not in fuera
                      and not p.name.startswith("."))
    except Exception:
        return []


# ------------------------------------------------------------------ fichas

_CACHE: dict = {"marcas": None, "corta": ""}


def _marcas() -> tuple:
    out = []
    for p in _FUENTES.values():
        try:
            out.append(p.stat().st_mtime_ns)
        except Exception:
            out.append(0)
    return tuple(out)


def ficha_corta() -> str:
    """Lo que va en el prompt del chat. Unos 250 tokens. Se cachea por mtime."""
    marcas = _marcas()
    if _CACHE["marcas"] == marcas and _CACHE["corta"]:
        return _CACHE["corta"]

    deps = dependencias()
    b = botones()
    v = vistas()
    h = herramientas()
    m = modelos()
    r = reglas()
    e = estructura()

    lineas = [
        "QUÉ ERES (leído de tu propio código ahora mismo; si te preguntan por ti, "
        "responde con ESTO y no con lo que sepas de otras aplicaciones):",
        f"- Aplicación local: Python + FastAPI + JavaScript sin frameworks ni "
        f"empaquetador. Carpetas: {' '.join(e)}",
        f"- {len(deps)} dependencias y ni una más: {', '.join(deps)}.",
        f"- {len(b)} botones en la interfaz, {len(v)} vistas del centro "
        f"({', '.join(v)}), {len(paneles())} paneles laterales.",
        f"- {len(piezas())} piezas de interfaz en JavaScript (el tablero por "
        f"columnas, la biblioteca con vista previa, el explorador de tus "
        f"carpetas, el avatar, los avisos). El detalle, con "
        f"violeta_que_tengo('piezas').",
        f"- {len(h)} herramientas en modo agente (archivos, web, shell, python, "
        f"biblioteca, tareas, habilidades, MCP).",
    ]
    if m["llamacpp"]:
        lineas.append(f"- Modelos locales por llama.cpp: {', '.join(m['llamacpp'])}. "
                      f"Chat: {m['chat'] or '?'}. Agente: {m['agente'] or '?'}.")
    if r:
        lineas.append(f"- {len(r)} reglas que no negocias: " + "; ".join(r) + ".")
    lineas.append("- Para el detalle de cualquier cosa tuya, en modo agente usa la "
                  "herramienta violeta_que_tengo.")

    texto = "\n".join(lineas)
    _CACHE["marcas"] = marcas
    _CACHE["corta"] = texto
    return texto


def consultar(tema: str = "todo") -> str:
    """El detalle, para la herramienta. Texto plano, compacto."""
    tema = (tema or "todo").strip().lower()
    if tema not in TEMAS:
        return (f"No conozco el tema '{tema}'. Puedo contarte de: "
                + ", ".join(TEMAS) + ".")
    partes = []

    if tema in ("dependencias", "todo"):
        d = dependencias()
        partes.append(f"DEPENDENCIAS ({len(d)}): " + ", ".join(d)
                      + ". Son las únicas; añadir una necesita un motivo escrito en SPEC §2.")

    if tema in ("formatos", "todo"):
        f = formatos()
        partes.append(
            "FORMATOS. Lo que LEO es cualquier archivo de TEXTO, sea cual sea "
            "su extensión: código, .md, .txt, .json, .yaml, .xml, .csv, .sql, "
            "logs y configuración. No hay lista blanca de extensiones de texto: "
            "se lee todo lo que no sea binario.\n"
            "Lo que NO leo, porque `core/filesystem.py` lo rechaza y devuelve "
            "«[BINARIO · N bytes]» en vez de basura: "
            + ", ".join(f["no_texto"]) + ". Y además cualquier archivo cuyos "
            "primeros 4 KB lleven un byte cero, esté o no en esa lista.\n"
            "DOS MATICES QUE NO HAY QUE CONFUNDIR. Primero: .docx, .xlsx y "
            ".pptx son ZIP con XML dentro, así que SE PUEDEN convertir a "
            "markdown sin ninguna librería de pago — está medido y decidido, "
            "falta programarlo. Segundo: las IMÁGENES sí las manda esta "
            "aplicación al modelo (core/adjuntos.py las pasa en base64 al "
            "campo `images`); quien no las ve es el modelo que llevo puesto"
            + (f" ({f['modelo']}, que no tiene visión). Eso se arregla cargando "
               "un modelo con visión, NO añadiendo una librería."
               if not f["ve_imagenes"] else ", y el de ahora SÍ las ve.")
        )

    if tema in ("estructura", "todo"):
        partes.append("ESTRUCTURA: " + " ".join(estructura())
                      + " — core/ es la lógica, backends/ los motores de modelos, "
                        "ui/ la interfaz, tests/ las pruebas, data/ tus datos (no se versiona).")

    if tema in ("vistas", "todo"):
        partes.append(f"VISTAS DEL CENTRO ({len(vistas())}): " + ", ".join(vistas())
                      + ". PANELES: " + ", ".join(paneles()) + ".")

    if tema in ("piezas", "todo"):
        p = piezas()
        lineas_p = [f"  {x['archivo']}: {x['titulo']}" for x in p]
        partes.append(f"PIEZAS DE LA INTERFAZ ({len(p)} modulos de "
                      "JavaScript, con el titulo que lleva cada uno en su "
                      "cabecera):" + chr(10) + chr(10).join(lineas_p))

    if tema in ("botones", "todo"):
        b = botones()
        con = [x for x in b if x["rotulo"] != "(sin rótulo)"]
        lineas = [f"BOTONES ({len(b)}, {len(con)} con rótulo legible):"]
        for x in con:
            lineas.append(f"  · {x['rotulo']}" + (f"  [#{x['id']}]" if x["id"] else ""))
        sin = len(b) - len(con)
        if sin:
            lineas.append(f"  · ({sin} más solo con icono, sin título ni aria-label)")
        partes.append("\n".join(lineas))

    if tema in ("herramientas", "todo"):
        h = herramientas()
        partes.append(f"HERRAMIENTAS DEL AGENTE ({len(h)}): " + ", ".join(h))

    if tema in ("endpoints", "todo"):
        e = endpoints()
        lineas = [f"ENDPOINTS ({len(e)}):"]
        for x in e:
            lineas.append(f"  {x['metodo']:<6} {x['ruta']}" + (f"  — {x['que']}" if x["que"] else ""))
        partes.append("\n".join(lineas))

    if tema in ("modelos", "todo"):
        m = modelos()
        t = ["MODELOS. Por llama.cpp: "
             + (", ".join(m["llamacpp"]) or "ninguno declarado")
             + f". Puesto en chat: {m['chat'] or '?'}; en agente: "
               f"{m['agente'] or '?'}."]
        if m["ollama"]:
            t.append("DESCARGADOS EN OLLAMA, que son los que corren de verdad "
                     f"en esta máquina ({len(m['ollama'])}, {m['gb_ollama']} GB "
                     "en total): "
                     + ", ".join(f"{x['nombre']} ({x['gb']} GB)"
                                 for x in m["ollama"]) + ".")
        if m["ollama_nube"]:
            # Decirlo SIEMPRE que los haya. Un modelo `:cloud` aparece en la
            # lista de Ollama igual que los demás y NO corre aquí; darlos por
            # locales es contestar lo contrario de lo que se preguntó.
            t.append(f"Y {len(m['ollama_nube'])} más que Ollama lista pero que "
                     "NO están descargados: viven en su nube y no corren en "
                     "esta máquina hasta hacerles `ollama pull`. Se reconocen "
                     "porque el tamaño sale vacío y el tag acaba en `cloud`.")
        # Sólo se manda a mirar la curva si hay curva. Decir «está en
        # Laboratorio» de un modelo sin ficha es mandar a Alfa a una pantalla
        # vacía; se lo dijo a él el 15 de septiembre de ornith, que no tiene.
        try:
            from core.ficha import de as _ficha
            con = [x for x in (m["llamacpp"] + [y["nombre"] for y in m["ollama"]])
                   if _ficha(x)]
            if con:
                t.append("Curva de velocidad medida (en la vista Laboratorio) "
                         "hay de: " + ", ".join(con) + ". De los demás, no.")
        except Exception:
            pass
        partes.append(" ".join(t))

    if tema in ("reglas", "todo"):
        r = reglas()
        partes.append(f"REGLAS QUE NO NEGOCIAS (SPEC §2, {len(r)}):\n"
                      + "\n".join(f"  {i}. {x}" for i, x in enumerate(r, 1)))

    return "\n\n".join(partes)


def refrescar() -> None:
    """Tira la caché. La usan las pruebas y quien edite la interfaz en caliente."""
    _CACHE["marcas"] = None
    _CACHE["corta"] = ""
