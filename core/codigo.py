"""Que Violeta escriba código y lo ejecute.

En su descripción pone **autoprogramable**, y hasta hoy era lo único de su
descripción que no era verdad. Podía escribir un `.py` con `fs_write` y
lanzarlo con `shell_run`, pero eso son dos pasos, dos permisos y un archivo
que queda tirado. No podía *pensar en código*.

La diferencia importa más de lo que parece. Un agente que solo llama a
herramientas hechas está limitado a lo que alguien previó. Uno que escribe
código resuelve lo que nadie previó: sacar una media, cruzar dos listas,
convertir un formato, contar cuántas líneas de un log son del martes. Nunca
voy a escribir una herramienta para cada una de esas cosas, y no hace falta.

CÓMO SE EJECUTA. En un proceso Python aparte, nunca con `exec()` aquí dentro:

  - `exec()` comparte memoria con el servidor. Un `while True` lo cuelga
    entero, y no hay forma de matarlo sin matar a Violeta.
  - Un proceso aparte se mata cuando toca. El límite de tiempo se cumple
    de verdad y no de palabra.
  - Y si el código revienta, revienta él solo.

LO QUE SE DEVUELVE. Tres cosas, porque las tres dicen algo distinto:

    salida    lo que imprimió
    valor     lo que dio la última línea, si era una expresión
    error     la traza, RECORTADA a lo que importa

Lo del valor no es capricho: el modelo escribe `sum(x) / len(x)` sin `print`,
igual que en una consola, y sin esto la herramienta contestaría "no salió
nada" a un cálculo que salió perfecto.

Y la traza vuelve entera al modelo a propósito. Un error no es el final: es
información para que corrija y lo vuelva a intentar. Decirle solo "falló" es
quitarle justo lo que necesita.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

LIMITE = 30            # segundos; un cálculo que tarda más no es un cálculo
TOPE_SALIDA = 4000     # caracteres que vuelven al modelo

# El envoltorio. Ejecuta el código del modelo y, si la última línea es una
# expresión, enseña su valor —como una consola de Python—. Va como plantilla y
# no como f-string porque el código lleva llaves por todas partes.
_ENVOLTORIO = '''
import ast, sys, traceback

_FUENTE = open(sys.argv[1], "r", encoding="utf-8").read()


def _traza(e):
    """La traza del codigo del modelo, sin las lineas de este andamio.

    Sin filtrar salia "File tmpxk3.py, line 22, in <module>: _valor = eval(...)"
    -- que es MI envoltorio, no su codigo. Devolverle un error señalando la
    linea equivocada es peor que no devolverle nada: se pone a arreglar algo
    que no ha escrito el.
    """
    marcos = [m for m in traceback.extract_tb(e.__traceback__)
              if m.filename == "<codigo>"]
    salida = ["Traceback (tu codigo):"] if marcos else []
    salida += [l.rstrip() for l in traceback.format_list(marcos)]
    salida += [l.rstrip() for l in
               traceback.format_exception_only(type(e), e)]
    sys.stderr.write(chr(10).join(salida) + chr(10))


try:
    _arbol = ast.parse(_FUENTE)
except SyntaxError as _e:
    sys.stderr.write("".join(traceback.format_exception_only(type(_e), _e)))
    sys.exit(1)

# La ultima linea, si es una expresion, se evalua aparte para poder enseñar
# lo que vale. `sum(x)/len(x)` sin print tiene que dar un numero, no silencio.
_ultima = None
if _arbol.body and isinstance(_arbol.body[-1], ast.Expr):
    _ultima = ast.Expression(_arbol.body.pop().value)

_ambito = {"__name__": "__main__"}
try:
    exec(compile(_arbol, "<codigo>", "exec"), _ambito)
    if _ultima is not None:
        _valor = eval(compile(_ultima, "<codigo>", "eval"), _ambito)
        if _valor is not None:
            sys.stdout.write("\\n__VALOR__" + repr(_valor))
except SystemExit:
    pass
except BaseException as _e:
    _traza(_e)
    sys.exit(1)
'''


def _recortar(t: str, tope: int = TOPE_SALIDA) -> str:
    t = (t or "").strip()
    if len(t) <= tope:
        return t
    # Por los dos extremos: en una traza larga lo que importa está al final,
    # y en una salida larga, al principio. Cortar solo por un lado pierde uno
    # de los dos.
    return t[: tope // 2] + f"\n[... {len(t) - tope} caracteres de en medio ...]\n" + t[-tope // 2:]


def ejecutar(codigo: str, cwd: str = None, limite: int = LIMITE) -> dict:
    """Ejecuta código Python en un proceso aparte y devuelve qué pasó."""
    codigo = (codigo or "").strip()
    if not codigo:
        return {"success": False, "error": "No me has dado código que ejecutar."}

    tmp = None
    try:
        with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False,
                                         encoding="utf-8") as f:
            f.write(codigo)
            tmp = f.name
        with tempfile.NamedTemporaryFile("w", suffix="_run.py", delete=False,
                                         encoding="utf-8") as f:
            f.write(_ENVOLTORIO)
            envoltorio = f.name

        # El hijo tiene que escribir en UTF-8 o los acentos llegan rotos. En
        # Windows, un Python sin esto usa cp1252 para stdout, y `ñandú` vuelve
        # con interrogantes. Violeta trabaja en castellano: no es un detalle.
        entorno = {**os.environ, "PYTHONIOENCODING": "utf-8",
                   "PYTHONUTF8": "1"}
        try:
            p = subprocess.run(
                [sys.executable, envoltorio, tmp],
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=limite, cwd=cwd, env=entorno,
                creationflags=(subprocess.CREATE_NO_WINDOW
                               if sys.platform == "win32" else 0))
        except subprocess.TimeoutExpired:
            return {"success": False,
                    "error": (f"El código no termino en {limite}s y lo he "
                              f"parado. Suele ser un bucle sin salida, o algo "
                              f"que espera por la red.")}

        salida = p.stdout or ""
        valor = None
        # El envoltorio marca el valor de la última expresión con un centinela
        # en su propia línea. Se separa aquí para no mezclarlo con los prints.
        if "\n__VALOR__" in salida:
            salida, _, resto = salida.rpartition("\n__VALOR__")
            valor = resto.strip()

        if p.returncode != 0:
            return {"success": False,
                    "error": _recortar(p.stderr) or f"salio con codigo {p.returncode}",
                    "salida": _recortar(salida)}
        return {"success": True, "salida": _recortar(salida), "valor": valor,
                "aviso": _recortar(p.stderr, 500) or None}
    except Exception as e:
        return {"success": False, "error": f"No pude ejecutarlo: {e}"}
    finally:
        for ruta in (tmp, locals().get("envoltorio")):
            try:
                if ruta:
                    Path(ruta).unlink(missing_ok=True)
            except Exception:
                pass
