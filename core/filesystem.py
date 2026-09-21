"""Filesystem tools for Violeta — CRUD seguro con sandbox.

Sandbox por defecto: C:\\AI, C:\\DISCOPLUTON, C:\\Users\\USUARIO\\Documents.
Cualquier path fuera de esas raíces es rechazado.
Operaciones destructivas requieren confirmación explícita del usuario.
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import List, Optional


def _guardar_version(path_str: str, accion: str) -> None:
    """Guarda cómo estaba el archivo antes de pisarlo, para poder deshacer.

    Import perezoso: core.versiones no debe ser un requisito duro de este
    módulo, y así no hay ciclo de imports. Si falla, la escritura sigue —
    perder el undo es malo, perder el trabajo del usuario es peor.
    """
    try:
        from .versiones import guardar_version
        guardar_version(path_str, accion)
    except Exception:
        pass


# Raíces permitidas (case-insensitive en Windows)
# LAS CARPETAS YA NO VIVEN AQUI.
#
# Estaban escritas a mano —C:/AI, C:/DISCOPLUTON, C:/Users/USUARIO/Documents—
# y son carpetas de Oscar. El 7 de septiembre de 2026 Marc entro al
# repositorio, clono Violeta y la arranco en su maquina: ahi ese sandbox
# apuntaba a un disco que no tiene.
#
# Ahora salen de `core/carpetas.py`, que las lee de `data/carpetas.json` —que
# no se versiona, regla 8— y cuando no hay archivo las CALCULA para el usuario
# que este delante. Cada uno tiene las suyas y nadie hereda las de nadie.
#
# Los cinco sitios que las leian —`core/agent_prompt.py` para contarle al
# modelo donde puede moverse, `server.py`, `core/carpetas.py` y dos pruebas—
# llaman ahora a `raices()`, que devuelve la lista del usuario cacheada para no
# leer el JSON en cada comprobacion de ruta.

_RAICES_CACHE: list | None = None


def raices() -> list:
    """Las carpetas permitidas ahora mismo. Cacheadas hasta que alguien las cambie."""
    # La raíz de UNA corrida (Gauntlet) manda sobre las globales, y sólo en el
    # hilo que la fijó. Ver `fijar_corrida` más abajo.
    if getattr(_CORRIDA, "raiz", None) is not None:
        return [_CORRIDA.raiz]
    global _RAICES_CACHE
    if _RAICES_CACHE is None:
        try:
            from .carpetas import leer
            _RAICES_CACHE = leer()
        except Exception:
            # Si el modulo de carpetas falla, Violeta tiene que poder al menos
            # leerse a si misma: sin esto, un JSON corrupto la deja ciega.
            _RAICES_CACHE = [Path(__file__).parent.parent.resolve()]
    return _RAICES_CACHE


def olvidar_raices() -> None:
    """La lista cambio. La llama `carpetas.guardar()`."""
    global _RAICES_CACHE
    _RAICES_CACHE = None


# NO HAY `ALLOWED_ROOTS`, Y ES A PROPOSITO.
#
# Lo intente primero: una subclase de `list` que se releia al usarse, para no
# tocar los cinco sitios que hacian `from .filesystem import ALLOWED_ROOTS`.
# Se llamaba a si misma —`_refrescar()` hacia `list(self)`, que entra por
# `__iter__`, que llama a `_refrescar()`— y reventó con una recursion infinita
# a la primera prueba.
#
# La leccion no es que faltara un guardia. Es que una constante que cambia no
# es una constante, y disfrazarla de constante para no tocar cinco lineas
# cuesta mas que tocarlas. Se llama `raices()`, se ve que es una llamada, y
# quien la lee sabe que el valor puede ser otro la proxima vez.

# Tamaño máximo de archivo para lectura (1 MB)
MAX_READ_BYTES = 1_000_000

# Extensiones que NO se pueden editar/escribir (binarios)
BINARY_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico",
    ".pdf", ".zip", ".rar", ".7z", ".tar", ".gz",
    ".exe", ".dll", ".bin", ".so", ".dylib",
    ".mp4", ".mp3", ".wav", ".avi", ".mov",
    # OFIMATICA, añadida el 2026-09-15. Faltaban, y el fallo no era que no se
    # leyeran: era que SI se leian. Un .docx es un ZIP, asi que `is_binary`
    # decia que no, `read_text(errors="replace")` no protestaba, y el modelo
    # recibia 18.512 caracteres que empiezan por `PK\x03\x04...
    # [Content_Types].xml` con `success: True` y ni un aviso.
    #
    # Eso es peor que no poder leerlos. Un modelo al que le dan 18 KB de basura
    # sin decirle que es basura puede resumirla como si significara algo, y
    # Alfa no tiene forma de saber que lo que esta leyendo es una alucinacion
    # sobre ruido. Violeta le dijo «no puedo leer .docx», y era optimista.
    ".docx", ".doc", ".docm", ".dotx",
    ".xlsx", ".xls", ".xlsm", ".xlsb",
    ".pptx", ".ppt", ".pptm", ".ppsx",
    ".odt", ".ods", ".odp", ".epub",
    # Y los que se colaban por el mismo agujero.
    ".db", ".sqlite", ".sqlite3", ".pyc", ".pyd", ".class", ".jar",
    ".woff", ".woff2", ".ttf", ".otf", ".psd", ".mkv", ".flac", ".ogg",
}

# Cuantos bytes se miran para decidir si es binario de verdad.
_OLFATO = 4096


# --- La raíz de UNA corrida, por hilo ---------------------------------------
# 17 de septiembre de 2026, Dimensión V. Un Gauntlet tiene que ser autónomo
# dentro de su workspace y pedir permiso fuera. Las raíces globales son de
# Alfa; la de la corrida es del hilo que la corre. Por hilo y no global: el
# chat y el agente normal siguen viendo las carpetas de Alfa mientras la
# corrida sólo ve la suya.
import threading as _th

_CORRIDA = _th.local()


def fijar_corrida(raiz: str) -> None:
    _CORRIDA.raiz = Path(raiz).resolve()


def soltar_corrida() -> None:
    if hasattr(_CORRIDA, "raiz"):
        del _CORRIDA.raiz


def _normalize(path_str: str) -> Path:
    """Normaliza un path a Path absoluto."""
    p = Path(path_str).expanduser().resolve()
    return p


def is_path_allowed(path_str: str) -> bool:
    """Devuelve True si el path está dentro de una raíz permitida."""
    try:
        p = _normalize(path_str)
    except Exception:
        return False
    p_str = str(p).lower()
    # `raices()` y no `ALLOWED_ROOTS`: esta funcion se llama en cada operacion
    # de archivo, asi que va directa a la lista cacheada.
    for root in raices():
        root_str = str(root.resolve()).lower()
        if p_str == root_str or p_str.startswith(root_str + "/") or p_str.startswith(root_str + "\\"):
            return True
    return False


def is_binary(path: Path) -> bool:
    """Binario por extensión, o binario porque lo dice el contenido.

    LA LISTA SOLA NO BASTA, y esa es la lección del 15 de septiembre. Faltaban
    los de ofimática y nadie lo notó porque el fallo no daba error: daba basura
    con `success: True`. Una lista de extensiones SIEMPRE se queda corta —el día
    que alguien suelte un `.blend`, un `.dwg` o un `.heic` volvemos a empezar—,
    así que además se huele el archivo.

    La señal es el byte cero. No aparece en texto de ninguna codificación viva
    —ni UTF-8, ni UTF-16 con BOM que ya se detecta aparte, ni cp1252— y está en
    la cabecera de prácticamente todo lo binario. Es la misma regla que usa
    `git` para decidir si un archivo es binario, y lleva décadas funcionando.

    Se miran 4 KB. Si un archivo esconde su primer NUL más allá del kilobyte
    cuatro, es texto para lo que nos importa.
    """
    if path.suffix.lower() in BINARY_EXTS:
        return True
    try:
        with open(path, "rb") as f:
            cabeza = f.read(_OLFATO)
    except OSError:
        # Si no se puede ni abrir, que lo diga quien lee, no esta funcion.
        return False
    return b"\x00" in cabeza


def list_dir(path_str: str, show_hidden: bool = False) -> dict:
    """Lista contenido de un directorio. Devuelve {success, entries, error}."""
    if not path_str:
        return {"success": False, "error": "Path vacío"}
    if not is_path_allowed(path_str):
        return {"success": False, "error": f"Path fuera del sandbox: {path_str}"}
    p = _normalize(path_str)
    if not p.exists():
        return {"success": False, "error": f"No existe: {p}"}
    if not p.is_dir():
        return {"success": False, "error": f"No es un directorio: {p}"}
    try:
        entries = []
        for child in sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
            if not show_hidden and child.name.startswith("."):
                continue
            try:
                size = child.stat().st_size if child.is_file() else None
            except Exception:
                size = None
            entries.append({
                "name": child.name,
                "type": "dir" if child.is_dir() else "file",
                "size": size,
                "path": str(child),
            })
        # Las cuentas van HECHAS. El 2026-09-02 Alfa pidió contar las carpetas
        # de C:\AI: la herramienta devolvió 14 entradas y el modelo contestó
        # "15", enumeró 16 y partió "APPS STUDIOS CURSO" en tres. Contar una
        # lista es aritmética, y la aritmética la hace el código.
        dirs = sum(1 for e in entries if e["type"] == "dir")
        return {"success": True, "path": str(p), "entries": entries,
                "count": len(entries), "dirs": dirs, "files": len(entries) - dirs}
    except PermissionError:
        return {"success": False, "error": f"Sin permisos para leer: {p}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def read_file(path_str: str, start_line: int = 0, max_lines: int = 500) -> dict:
    """Lee contenido de un archivo. Si es binario, devuelve info sin contenido."""
    if not path_str:
        return {"success": False, "error": "Path vacío"}
    if not is_path_allowed(path_str):
        return {"success": False, "error": f"Path fuera del sandbox: {path_str}"}
    p = _normalize(path_str)
    if not p.exists():
        return {"success": False, "error": f"No existe: {p}"}
    if not p.is_file():
        return {"success": False, "error": f"No es un archivo: {p}"}
    if is_binary(p):
        try:
            size = p.stat().st_size
            return {"success": True, "path": str(p), "binary": True, "size": size,
                    "content": f"[BINARIO · {size} bytes · {p.suffix}]"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        total = len(lines)
        sliced = lines[start_line:start_line + max_lines]
        truncated = total > (start_line + len(sliced))
        return {
            "success": True,
            "path": str(p),
            "binary": False,
            "size": p.stat().st_size,
            "total_lines": total,
            "start_line": start_line,
            "lines_returned": len(sliced),
            "truncated": truncated,
            "content": "\n".join(sliced),
        }
    except UnicodeDecodeError:
        return {"success": False, "error": "No se pudo decodificar como texto"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def write_file(path_str: str, content: str, overwrite: bool = False) -> dict:
    """Escribe contenido a un archivo. Requiere overwrite=True si existe."""
    if not path_str:
        return {"success": False, "error": "Path vacío"}
    if not is_path_allowed(path_str):
        return {"success": False, "error": f"Path fuera del sandbox: {path_str}"}
    p = _normalize(path_str)
    if is_binary(p):
        return {"success": False, "error": f"No se puede escribir archivo binario: {p.suffix}"}
    exists = p.exists()
    if exists and not overwrite:
        return {
            "success": False,
            "needs_confirmation": True,
            "error": f"El archivo ya existe: {p}. Usa overwrite=true para sobrescribir.",
        }
    try:
        _guardar_version(str(p), "escribir")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return {
            "success": True,
            "path": str(p),
            "created": not exists,
            "overwritten": exists,
            "size": len(content),
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def edit_file(path_str: str, old_text: str, new_text: str, replace_all: bool = False) -> dict:
    """Edita un archivo reemplazando old_text por new_text."""
    if not path_str:
        return {"success": False, "error": "Path vacío"}
    if not is_path_allowed(path_str):
        return {"success": False, "error": f"Path fuera del sandbox: {path_str}"}
    p = _normalize(path_str)
    if not p.exists():
        return {"success": False, "error": f"No existe: {p}"}
    if is_binary(p):
        return {"success": False, "error": f"No se puede editar archivo binario: {p.suffix}"}
    try:
        text = p.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        return {"success": False, "error": str(e)}
    if replace_all:
        count = text.count(old_text)
        if count == 0:
            return {"success": False, "error": "old_text no aparece en el archivo"}
        new_full = text.replace(old_text, new_text)
        _guardar_version(str(p), "editar")
        p.write_text(new_full, encoding="utf-8")
        return {"success": True, "path": str(p), "replacements": count}
    else:
        if old_text not in text:
            return {"success": False, "error": "old_text no aparece exactamente en el archivo. Prueba con replace_all=true"}
        # Reemplaza solo la primera ocurrencia
        idx = text.index(old_text)
        new_full = text[:idx] + new_text + text[idx + len(old_text):]
        _guardar_version(str(p), "editar")
        p.write_text(new_full, encoding="utf-8")
        return {"success": True, "path": str(p), "replacements": 1}


def mkdir(path_str: str, parents: bool = True) -> dict:
    """Crea un directorio."""
    if not path_str:
        return {"success": False, "error": "Path vacío"}
    if not is_path_allowed(path_str):
        return {"success": False, "error": f"Path fuera del sandbox: {path_str}"}
    p = _normalize(path_str)
    try:
        p.mkdir(parents=parents, exist_ok=True)
        return {"success": True, "path": str(p), "created": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


def delete(path_str: str, confirm: bool = False) -> dict:
    """Borra un archivo o directorio. Requiere confirm=True."""
    if not path_str:
        return {"success": False, "error": "Path vacío"}
    if not is_path_allowed(path_str):
        return {"success": False, "error": f"Path fuera del sandbox: {path_str}"}
    if not confirm:
        return {
            "success": False,
            "needs_confirmation": True,
            "error": "Operación destructiva. Pasa confirm=true para confirmar.",
        }
    p = _normalize(path_str)
    if not p.exists():
        return {"success": False, "error": f"No existe: {p}"}
    try:
        if p.is_dir():
            # Un árbol entero no se puede resucitar desde una sola versión:
            # se avisa, pero no se finge que hay vuelta atrás.
            shutil.rmtree(p)
            return {"success": True, "path": str(p), "deleted": "directory",
                    "reversible": False}
        else:
            _guardar_version(str(p), "borrar")
            p.unlink()
            return {"success": True, "path": str(p), "deleted": "file",
                    "reversible": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


# --- Buscar TEXTO dentro de los archivos ------------------------------------
# Carpetas que no se miran nunca. No es optimizacion: son las que hacen que una
# busqueda de dos segundos tarde treinta y devuelva ruido. `__pycache__` tiene
# una copia compilada de cada .py, asi que CADA coincidencia saldria dos veces.
SALTAR_CARPETAS = {
    "__pycache__", ".git", ".hg", ".svn", "node_modules", ".venv", "venv",
    "env", ".idea", ".vscode", "dist", "build", ".mypy_cache", ".pytest_cache",
    ".ruff_cache", "site-packages", ".next", ".cache",
}

# Una linea de un .js minificado son 200 KB. Entera, en el prompt, se come el
# contexto de una tanda. Se recorta ALREDEDOR de la coincidencia, no al
# principio: el trozo que importa es el que se buscaba.
MAX_LINEA_GREP = 240

# Archivos mas grandes que esto no se leen para buscar. Un volcado de 80 MB no
# es codigo, y leerlo bloquea la busqueda de lo que si lo es.
MAX_GREP_BYTES = 2_000_000

# Tope duro de archivos revisados, para que una carpeta con medio disco dentro
# no deje a Violeta colgada sin decir por que.
MAX_GREP_ARCHIVOS = 4000


def _recortar_linea(linea: str, donde: int, largo: int) -> str:
    """El trozo de la linea que rodea la coincidencia, con puntos si se corto."""
    linea = linea.rstrip()
    if len(linea) <= MAX_LINEA_GREP:
        return linea.strip()
    margen = max(0, (MAX_LINEA_GREP - largo) // 2)
    ini = max(0, donde - margen)
    fin = min(len(linea), donde + largo + margen)
    trozo = linea[ini:fin].strip()
    return ("..." if ini > 0 else "") + trozo + ("..." if fin < len(linea) else "")


def grep_files(path_str: str, texto: str, max_results: int = 60,
               ignorar_caso: bool = True, extension: str = "") -> dict:
    """Busca TEXTO dentro de los archivos y devuelve archivo, linea y el trozo.

    POR QUE EXISTE, con fecha y coste — 21 de septiembre de 2026. Alfa le pidio
    al agente «busca en core donde aparece TECHO_RAZONAR» y le costo CUATRO
    pasos y 3 minutos 45: `fs_search` no encontro nada porque busca por NOMBRE
    de archivo, `findstr /S /I` por la shell devolvio `exit 1` porque no lee
    UTF-8, y lo resolvio un `os.walk` improvisado con `python_run`. El modelo
    acerto las cuatro veces: la que faltaba era esta funcion.

    LO QUE HACE Y UN GREP PELADO NO HARIA:
      - lee UTF-8 y no se cae con lo que no lo sea (por eso fallo `findstr`);
      - se salta binarios --un .docx es un ZIP y daria basura con exito-- y las
        carpetas de basura, empezando por `__pycache__`, que duplicaria cada
        coincidencia;
      - recorta la linea ALREDEDOR de lo encontrado, no al principio;
      - devuelve `count` con el TOTAL y `truncated` cuando no caben todas. Un
        recorte callado es peor que no ensenar nada (regla del 15 de sept).

    Acepta una carpeta o un archivo suelto. Nunca lanza.
    """
    texto = (texto or "").strip()
    if not path_str:
        return {"success": False, "error": "Falta la carpeta o el archivo donde buscar."}
    if not texto:
        return {"success": False,
                "error": "Falta el texto que hay que buscar dentro de los archivos."}
    if not is_path_allowed(path_str):
        return {"success": False, "error": f"Path fuera del sandbox: {path_str}"}

    raiz = _normalize(path_str)
    if not raiz.exists():
        return {"success": False, "error": f"No existe: {raiz}"}

    aguja = texto.lower() if ignorar_caso else texto
    sufijo = ("." + extension.lstrip(".").lower()) if extension else ""

    def candidatos():
        if raiz.is_file():
            yield raiz
            return
        for actual, dirs, archivos in os.walk(raiz):
            # Poda IN PLACE: `os.walk` respeta lo que se quite de `dirs`, asi
            # que node_modules no se recorre, no es que se descarte despues.
            dirs[:] = [d for d in dirs
                       if d not in SALTAR_CARPETAS and not d.startswith(".")]
            for nombre in archivos:
                if sufijo and not nombre.lower().endswith(sufijo):
                    continue
                yield Path(actual) / nombre

    resultados, total, revisados, saltados = [], 0, 0, 0
    for archivo in candidatos():
        if revisados >= MAX_GREP_ARCHIVOS:
            break
        try:
            if archivo.stat().st_size > MAX_GREP_BYTES or is_binary(archivo):
                saltados += 1
                continue
            contenido = archivo.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError, ValueError):
            # Un archivo ilegible se salta: tumbar la busqueda entera por uno
            # es perder las coincidencias de los otros mil.
            saltados += 1
            continue
        revisados += 1
        if aguja not in (contenido.lower() if ignorar_caso else contenido):
            continue
        for n, linea in enumerate(contenido.splitlines(), 1):
            donde = (linea.lower() if ignorar_caso else linea).find(aguja)
            if donde < 0:
                continue
            total += 1
            if len(resultados) < max_results:
                resultados.append({
                    "archivo": str(archivo).replace(chr(92), "/"),
                    "linea": n,
                    "texto": _recortar_linea(linea, donde, len(texto)),
                })

    return {"success": True, "path": str(raiz), "texto": texto,
            "count": total, "results": resultados,
            "revisados": revisados, "saltados": saltados,
            "truncated": total > len(resultados)}


def search_files(path_str: str, pattern: str, max_results: int = 100) -> dict:
    """Búsqueda simple por nombre (glob-like). pattern es substring."""
    if not path_str or not pattern:
        return {"success": False, "error": "Path y pattern requeridos"}
    if not is_path_allowed(path_str):
        return {"success": False, "error": f"Path fuera del sandbox: {path_str}"}
    root = _normalize(path_str)
    if not root.exists():
        return {"success": False, "error": f"No existe: {root}"}
    pattern_lower = pattern.lower()
    results = []
    try:
        for child in root.rglob("*"):
            if pattern_lower in child.name.lower():
                results.append(str(child))
                if len(results) >= max_results:
                    break
        return {"success": True, "path": str(root), "pattern": pattern,
                "count": len(results), "results": results, "truncated": len(results) >= max_results}
    except Exception as e:
        return {"success": False, "error": str(e)}
