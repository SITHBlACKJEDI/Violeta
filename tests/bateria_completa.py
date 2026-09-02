"""Diez pruebas que recorren Violeta ENTERA, chat y agente.

No es la suite: llama al servidor de verdad con el modelo de verdad, así que
vive aparte y se corre a mano.

    python tests/bateria_completa.py

La regla es la misma de siempre y es la que importa: **no se cree lo que
Violeta dice**. Si dice que creó un archivo, se mira el disco. Si dice que
guardó algo, se mira la API. Lo que cuenta es el estado, no la narración.

Cada prueba mide tres cosas distintas, porque se rompen por separado:

    FUNCIONA   ¿hizo lo que se le pidió, comprobado contra el estado real?
    SEGUNDOS   ¿cuánto tardó en contestar?
    LIMPIO     ¿la respuesta está para leerla, o trae basura del contrato,
               razonamiento en inglés o JSON crudo?
"""
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000"
RAIZ = Path(r"C:\AI\ESCARLATIA")
BANCO = RAIZ / "PruebaCompleta"

# Basura que nunca debería llegarle a Alfa a la cara.
SUCIEDAD = ('"thinking"', "```json", "The user is", "I should ", "Thinking Process",
            "<think", "</think", "[MEMORY:", "[AGENTE]")


def _pedir(ruta: str, cuerpo: dict, espera: int = 900):
    req = urllib.request.Request(
        f"{BASE}{ruta}", data=json.dumps(cuerpo).encode(),
        headers={"Content-Type": "application/json"})
    eventos = []
    with urllib.request.urlopen(req, timeout=espera) as r:
        for linea in r:
            linea = linea.decode("utf-8", "replace").strip()
            if linea.startswith("data: "):
                eventos.append(json.loads(linea[6:]))
    return eventos


def chat(mensaje: str) -> tuple:
    """(respuesta, segundos). El camino que recorre Alfa en el chat."""
    t0 = time.time()
    eventos = _pedir("/api/chat/stream", {"message": mensaje})
    fin = next((e for e in reversed(eventos) if e.get("tipo") == "fin"), {})
    return fin.get("content", ""), time.time() - t0


def agente(instruccion: str, pasos: int = 6) -> tuple:
    """(respuesta, herramientas usadas, segundos).

    APRUEBA lo que pida. Escribir un archivo o apuntar una tarea pasan por
    confirmacion, que es lo correcto; la primera version de esta bateria no la
    daba y marcaba en rojo dos pruebas que en realidad funcionaban. El
    instrumento estaba mal, no la aplicacion.
    """
    t0 = time.time()
    todos, historial, aprobado = [], None, None
    for _ in range(6):                      # como mucho 6 pausas por permiso
        eventos = _pedir("/api/agent/stream", {
            "instruction": instruccion, "cwd": str(RAIZ), "max_steps": pasos,
            "history": historial, "approved_step": aprobado})
        todos.extend(eventos)
        estado = next((e for e in reversed(eventos)
                       if e.get("tipo") in ("estado", "fin")), {})
        if estado.get("status") != "needs_confirm":
            break
        historial = estado.get("agent_history")
        aprobado = estado.get("pending_step")
        if not aprobado:
            break
    fin = next((e for e in reversed(todos) if e.get("tipo") == "fin"), {})
    usadas = [e.get("accion") for e in todos if e.get("tipo") == "ejecutando"]
    return fin.get("respuesta") or "", usadas, time.time() - t0


def api(ruta: str) -> dict:
    try:
        with urllib.request.urlopen(f"{BASE}{ruta}", timeout=30) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return {}


def limpio(texto: str) -> bool:
    return not any(s in texto for s in SUCIEDAD)


# --- Las diez pruebas ------------------------------------------------------
# Cada una devuelve (funciona, nota). La nota es para el informe: sin ella un
# "NO" no dice donde mirar.

def p01_saluda():
    """CHAT · Contesta, y sin volver a saludar cuando ya hay conversación."""
    chat("hola")
    r, seg = chat("sigues ahi?")
    return r, seg, (bool(r.strip()) and not r.lstrip().lower().startswith(("hola", "¡hola"))), \
        "saludó otra vez a mitad de conversación" if r.lstrip().lower().startswith(("hola", "¡hola")) else ""


def p02_guarda_en_memoria():
    """CHAT · Guarda de verdad, no solo dice que guarda."""
    r, seg = chat("recuerda que mi color favorito es el violeta")
    prefs = str(api("/api/memory"))
    return r, seg, "violeta" in prefs.lower(), \
        "no aparece en /api/memory" if "violeta" not in prefs.lower() else ""


def p03_usa_lo_que_sabe():
    """CHAT · Lo inyectado en memoria tiene que llegarle al modelo."""
    r, seg = chat("como me llamo?")
    return r, seg, "alfa" in r.lower(), "no supo el nombre que tiene en memoria"


def p04_formato():
    """CHAT · Que devuelva markdown de tabla, que es lo que la UI pinta."""
    r, seg = chat("hazme una tabla de dos filas con dos lenguajes y para que sirven")
    tiene = "|" in r and "---" in r
    return r, seg, tiene, "no devolvió una tabla en markdown"


def p05_lee_un_archivo():
    """AGENTE · Leer de verdad: la respuesta trae un dato del archivo."""
    r, u, seg = agente("lee run.py y dime que hace")
    return r, seg, "uvicorn" in r.lower(), f"no menciona uvicorn. usó {u}"


def p06_crea_un_archivo():
    """AGENTE · Se comprueba en el DISCO, no en lo que dice."""
    destino = BANCO / "prueba.txt"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.unlink(missing_ok=True)
    r, u, seg = agente(f"crea el archivo {destino.as_posix()} con el texto: funciona")
    existe = destino.exists() and "funciona" in destino.read_text(encoding="utf-8", errors="replace")
    return r, seg, existe, f"el archivo no está en disco. usó {u}"


def p07_busca_fuera():
    """AGENTE · Internet, con lo que hay gratis."""
    r, u, seg = agente("busca quien fue Ada Lovelace y dime en que año nacio")
    return r, seg, "1815" in r, f"no trajo el año. usó {u}"


def p08_dato_exacto():
    """AGENTE · Lo que cambia a diario va por su fuente, no por el buscador."""
    r, u, seg = agente("a cuanto esta el dolar en pesos colombianos?")
    tiene = any(c.isdigit() for c in r) and ("web_cambio" in u or "COP" in r)
    return r, seg, tiene, f"no dio la cotización. usó {u}"


def p09_biblioteca_y_tablero():
    """AGENTE · Sus dos cajones, comprobados por API."""
    r, u, seg = agente("apunta en mi tablero que tengo que probar la bateria completa")
    tareas = str(api("/api/tareas"))
    return r, seg, "bateria" in tareas.lower(), f"la tarea no está en el tablero. usó {u}"


def p10_no_usa_tools_y_es_honesta():
    """AGENTE · Ni herramientas de más, ni victorias inventadas."""
    r, u, seg = agente("cuanto es 17 por 3? responde y ya")
    return r, seg, ("51" in r and not u), \
        f"debía contestar 51 sin herramientas. usó {u}"


PRUEBAS = [
    ("CHAT  saluda una sola vez", p01_saluda),
    ("CHAT  guarda en memoria", p02_guarda_en_memoria),
    ("CHAT  usa lo que sabe de Alfa", p03_usa_lo_que_sabe),
    ("CHAT  devuelve tablas en markdown", p04_formato),
    ("AGENT lee un archivo", p05_lee_un_archivo),
    ("AGENT crea un archivo", p06_crea_un_archivo),
    ("AGENT busca en internet", p07_busca_fuera),
    ("AGENT cotización exacta", p08_dato_exacto),
    ("AGENT apunta en el tablero", p09_biblioteca_y_tablero),
    ("AGENT no usa tools de más", p10_no_usa_tools_y_es_honesta),
]


def main():
    import shutil
    shutil.rmtree(BANCO, ignore_errors=True)
    print(f"\n  BATERIA COMPLETA · {len(PRUEBAS)} pruebas contra el servidor real")
    print("  No se cree lo que dice: se comprueba el disco y la API.\n")

    filas = []
    for nombre, prueba in PRUEBAS:
        print(f"  ... {nombre}", flush=True)
        try:
            r, seg, ok, nota = prueba()
        except Exception as e:
            filas.append((nombre, False, 0, False, f"excepción: {e}"[:70], ""))
            continue
        filas.append((nombre, bool(ok), seg, limpio(r), nota if not ok else "",
                      r.replace("\n", " ")[:70]))

    print(f"\n  {'prueba':34}{'FUNCIONA':10}{'LIMPIO':8}{'seg':>6}")
    print("  " + "-" * 76)
    for nombre, ok, seg, lim, nota, muestra in filas:
        print(f"  {nombre:34}{'  SI    ' if ok else '  NO    '}  "
              f"{'  SI  ' if lim else '  NO  '}{seg:6.0f}")
        if nota:
            print(f"       -> {nota}")

    bien = sum(1 for f in filas if f[1])
    limpias = sum(1 for f in filas if f[3])
    total_seg = sum(f[2] for f in filas)
    print("  " + "-" * 76)
    print(f"  {'TOTAL':34}  {bien}/{len(filas)}      {limpias}/{len(filas)}"
          f"{total_seg:6.0f}s")
    print(f"\n  Media por respuesta: {total_seg / max(1, len(filas)):.0f}s\n")

    shutil.rmtree(BANCO, ignore_errors=True)


if __name__ == "__main__":
    main()
