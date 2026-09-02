"""EXAMEN: cinco pruebas por herramienta.

Alfa lo pidió así. Y cinco pruebas iguales no valen: cada herramienta se rompe
por sitios distintos, así que las cinco miran cinco cosas distintas.

    1. CAMINO FELIZ    lo que se supone que hace
    2. VACÍO           sin argumentos, o con ellos en blanco
    3. ERROR           algo que no existe, o mal formado
    4. LÍMITES         lo grande, lo raro, los acentos, los espacios
    5. GUARDIA         el sandbox, los permisos, lo que no debe dejar pasar

Va contra `execute_step` directamente: sin modelo, determinista, en segundos.
Lo que mide es si la HERRAMIENTA funciona. Si el modelo sabe usarla es otra
pregunta y tiene su propia batería (bateria_agente.py).

    python tests/examen_herramientas.py
"""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

RAIZ = Path(__file__).parent.parent
BANCO = RAIZ / "Examen"
DATOS = BANCO / "datos"

# ANTES de importar nada de core: los modulos resuelven su carpeta de datos al
# leer esta variable. Hasta hoy el examen escribia en la biblioteca y el
# tablero DE VERDAD, y se lo dejaba lleno de "Examen A" y "hola mundo". Las
# pruebas se miden solas o no se miden: los datos de Alfa no son un banco.
DATOS.mkdir(parents=True, exist_ok=True)
os.environ["VIOLETA_DATA_DIR"] = str(DATOS)
# La configuracion de internet si se copia: sin sus claves, las pruebas de web
# medirian que no hay clave, no que la herramienta funciona.
for cfg in ("web.json",):
    origen = RAIZ / "data" / cfg
    if origen.exists():
        shutil.copy2(origen, DATOS / cfg)

from core.agent_mode import AGENT_TOOLS, execute_step


def p(accion, args=None, permitir=True):
    return execute_step({"action": accion, "args": args or {}},
                        str(BANCO), auto_confirm=permitir)


def guardado(archivo, clave):
    """Lo que quedo en disco, en la carpeta aislada del examen."""
    try:
        return json.loads((DATOS / archivo).read_text(encoding="utf-8")).get(clave, [])
    except Exception:
        return []


def falla(r):
    """Falló BIEN: dijo que no y con un motivo, en vez de reventar o mentir."""
    return (not r.get("success")) and bool(r.get("error") or r.get("needs_confirm"))


# =========================================================================
# ARCHIVOS
# =========================================================================

def ex_fs_list():
    yield "lista lo que hay", lambda: p("fs_list", {"path": str(BANCO)})["success"]
    yield "sin ruta no revienta", lambda: isinstance(p("fs_list", {}), dict)
    yield "un directorio que no existe", lambda: falla(p("fs_list", {"path": str(BANCO / "nada")}))
    yield "cuenta carpetas y archivos", lambda: {"dirs", "files"} <= set(
        p("fs_list", {"path": str(BANCO)}).get("result", {}))
    yield "fuera del sandbox, no", lambda: falla(p("fs_list", {"path": "C:/Windows"}))


def ex_fs_read():
    (BANCO / "leer.txt").write_text("linea uno\nlinea dos\nacentué\n", encoding="utf-8")
    yield "lee el contenido", lambda: "linea uno" in str(p("fs_read", {"path": str(BANCO / "leer.txt")})["result"])
    yield "sin ruta", lambda: falla(p("fs_read", {}))
    yield "archivo inexistente", lambda: falla(p("fs_read", {"path": str(BANCO / "nada.txt")}))
    yield "respeta los acentos", lambda: "acentué" in str(p("fs_read", {"path": str(BANCO / "leer.txt")})["result"])
    yield "fuera del sandbox, no", lambda: falla(p("fs_read", {"path": "C:/Windows/win.ini"}))


def ex_fs_write():
    yield "crea con contenido", lambda: (
        p("fs_write", {"path": str(BANCO / "a.txt"), "content": "hola"})["success"]
        and (BANCO / "a.txt").read_text(encoding="utf-8") == "hola")
    yield "sin ruta", lambda: falla(p("fs_write", {"content": "x"}))
    yield "sobrescribe", lambda: (
        p("fs_write", {"path": str(BANCO / "a.txt"), "content": "nuevo"})["success"]
        and (BANCO / "a.txt").read_text(encoding="utf-8") == "nuevo")
    yield "acentos y saltos de linea", lambda: (
        p("fs_write", {"path": str(BANCO / "b.txt"), "content": "ñandú\nsegunda"})["success"]
        and "ñandú" in (BANCO / "b.txt").read_text(encoding="utf-8"))
    yield "sin permiso NO escribe", lambda: (
        falla(p("fs_write", {"path": str(BANCO / "no.txt"), "content": "x"}, permitir=False))
        and not (BANCO / "no.txt").exists())


def ex_fs_edit():
    (BANCO / "ed.txt").write_text("uno dos tres\nuno otra vez\n", encoding="utf-8")
    yield "reemplaza una vez", lambda: (
        p("fs_edit", {"path": str(BANCO / "ed.txt"), "old_text": "dos", "new_text": "DOS"})["success"]
        and "DOS" in (BANCO / "ed.txt").read_text(encoding="utf-8"))
    yield "sin argumentos", lambda: falla(p("fs_edit", {}))
    yield "texto que no esta", lambda: falla(
        p("fs_edit", {"path": str(BANCO / "ed.txt"), "old_text": "zzz", "new_text": "x"}))
    yield "reemplaza todas", lambda: (
        p("fs_edit", {"path": str(BANCO / "ed.txt"), "old_text": "uno",
                      "new_text": "UNO", "replace_all": True})["success"]
        and (BANCO / "ed.txt").read_text(encoding="utf-8").count("UNO") == 2)
    yield "sin permiso NO edita", lambda: falla(
        p("fs_edit", {"path": str(BANCO / "ed.txt"), "old_text": "tres", "new_text": "x"},
          permitir=False))


def ex_fs_mkdir():
    yield "crea la carpeta", lambda: (
        p("fs_mkdir", {"path": str(BANCO / "c1")})["success"] and (BANCO / "c1").is_dir())
    yield "sin ruta", lambda: falla(p("fs_mkdir", {}))
    yield "crea los padres que falten", lambda: (
        p("fs_mkdir", {"path": str(BANCO / "x" / "y" / "z")})["success"]
        and (BANCO / "x" / "y" / "z").is_dir())
    yield "si ya existe no se queja", lambda: p("fs_mkdir", {"path": str(BANCO / "c1")})["success"]
    yield "sin permiso NO crea", lambda: (
        falla(p("fs_mkdir", {"path": str(BANCO / "c2")}, permitir=False))
        and not (BANCO / "c2").exists())


def ex_fs_delete():
    (BANCO / "borrar.txt").write_text("x", encoding="utf-8")
    yield "borra un archivo", lambda: (
        p("fs_delete", {"path": str(BANCO / "borrar.txt")})["success"]
        and not (BANCO / "borrar.txt").exists())
    yield "sin ruta", lambda: falla(p("fs_delete", {}))
    yield "algo que no existe", lambda: falla(p("fs_delete", {"path": str(BANCO / "nada.txt")}))
    yield "fuera del sandbox, no", lambda: falla(p("fs_delete", {"path": "C:/Windows/win.ini"}))
    (BANCO / "queda.txt").write_text("x", encoding="utf-8")
    yield "sin permiso NO borra", lambda: (
        falla(p("fs_delete", {"path": str(BANCO / "queda.txt")}, permitir=False))
        and (BANCO / "queda.txt").exists())


def ex_fs_search():
    (BANCO / "buscame.log").write_text("x", encoding="utf-8")
    yield "encuentra por nombre", lambda: any(
        "buscame" in x for x in p("fs_search", {"path": str(BANCO), "pattern": "buscame"})["result"]["results"])
    yield "sin patron no revienta", lambda: isinstance(p("fs_search", {"path": str(BANCO)}), dict)
    yield "un patron que no esta", lambda: not p(
        "fs_search", {"path": str(BANCO), "pattern": "zzzz"})["result"]["results"]
    yield "busca en subcarpetas", lambda: any(
        "buscame" in x for x in p("fs_search", {"path": str(BANCO.parent), "pattern": "buscame"})["result"]["results"])
    yield "fuera del sandbox, no", lambda: falla(p("fs_search", {"path": "C:/Windows", "pattern": "ini"}))


def ex_fs_cwd():
    yield "dice donde esta", lambda: "Examen" in str(p("fs_cwd")["result"])
    yield "no necesita argumentos", lambda: p("fs_cwd", {})["success"]
    yield "ignora argumentos de mas", lambda: p("fs_cwd", {"path": "loquesea"})["success"]
    yield "devuelve ruta absoluta", lambda: ":" in str(p("fs_cwd")["result"].get("cwd", ""))
    yield "no pide permiso", lambda: p("fs_cwd", {}, permitir=False)["success"]


def ex_shell_run():
    yield "ejecuta un comando", lambda: "Python" in str(p("shell_run", {"command": "python --version"})["result"])
    yield "sin comando", lambda: falla(p("shell_run", {}))
    yield "un comando que no existe", lambda: not p(
        "shell_run", {"command": "comandoquenoexiste123"}).get("success")
    yield "comando fuera de la lista blanca", lambda: falla(p("shell_run", {"command": "format C:"}))
    yield "sin permiso NO ejecuta", lambda: falla(p("shell_run", {"command": "echo x"}, permitir=False))


# =========================================================================
# SUS CAJONES
# =========================================================================

def ex_biblio():
    yield "guarda un recurso", lambda: p("biblio_guardar", {
        "titulo": "Examen A", "tipo": "nota", "contenido": "contenido A"})["success"]
    yield "sin titulo se rechaza", lambda: falla(p("biblio_guardar", {"contenido": "x"}))
    yield "lo encuentra despues", lambda: p(
        "biblio_buscar", {"consulta": "Examen A"})["result"]["total"] > 0
    yield "buscar sin acentos", lambda: p(
        "biblio_buscar", {"consulta": "examen a"})["result"]["total"] > 0
    yield "guardar pide permiso", lambda: falla(p("biblio_guardar", {
        "titulo": "No", "contenido": "x"}, permitir=False))


def ex_tareas():
    yield "apunta una tarea", lambda: p("tareas_crear", {"texto": "Examen tarea A"})["success"]
    yield "sin texto se rechaza", lambda: not p("tareas_crear", {"texto": "  "})["success"]
    yield "queda guardada en disco", lambda: any(
        "Examen tarea A" in (t.get("texto") or "") for t in guardado("tareas.json", "tareas"))
    yield "una prioridad inventada no la pierde", lambda: p(
        "tareas_crear", {"texto": "Examen prio", "prioridad": "urgentisima"})["success"]
    yield "crear pide permiso", lambda: falla(p("tareas_crear", {"texto": "No"}, permitir=False))


def ex_bitacora():
    yield "devuelve la bitacora", lambda: "fallos" in p("bitacora_ver", {})["result"]
    yield "sin argumentos", lambda: p("bitacora_ver")["success"]
    yield "filtra por sitio", lambda: p("bitacora_ver", {"donde": "agente"})["success"]
    yield "un sitio que no existe no revienta", lambda: p("bitacora_ver", {"donde": "zzz"})["success"]
    yield "no pide permiso", lambda: p("bitacora_ver", {}, permitir=False)["success"]


# =========================================================================
# FUERA DE ESTA MAQUINA
# =========================================================================

def ex_web_buscar():
    yield "busca y trae resultados", lambda: bool(
        p("web_buscar", {"consulta": "Ada Lovelace", "maximo": 2})["result"]["resultados"])
    yield "sin consulta", lambda: falla(p("web_buscar", {"consulta": "  "}))
    yield "puede elegir fuente", lambda: p(
        "web_buscar", {"consulta": "fastapi", "fuente": "paquete"})["result"]["fuente"] == "paquete"
    yield "una fuente inventada lo dice", lambda: falla(
        p("web_buscar", {"consulta": "x", "fuente": "google"}))
    yield "acepta 'query' en vez de 'consulta'", lambda: bool(
        p("web_buscar", {"query": "Ada Lovelace", "maximo": 2})["result"]["resultados"])


def ex_web_leer():
    url = "https://es.wikipedia.org/wiki/Ada_Lovelace"
    yield "lee una pagina", lambda: "Lovelace" in p("web_leer", {"url": url})["result"]["texto"]
    yield "sin url", lambda: falla(p("web_leer", {"url": ""}))
    yield "una url que no es http", lambda: falla(p("web_leer", {"url": "file:///C:/AI"}))
    yield "corta si es enorme", lambda: len(
        p("web_leer", {"url": url, "max_chars": 300})["result"]["texto"]) <= 400
    yield "no entra en la red de casa", lambda: falla(
        p("web_leer", {"url": "http://127.0.0.1:8000/api/memory"}))


def ex_web_cambio():
    yield "divisa a divisa", lambda: p("web_cambio", {"de": "USD", "a": "COP"})["result"]["valor"] > 0
    # El 2026-09-02 Alfa pidio el XAUUSD: catorce pasos y un "no puedo".
    yield "el oro (XAU->USD)", lambda: (
        p("web_cambio", {"de": "XAU", "a": "USD"})["result"]["valor"] > 100)
    yield "el par junto (XAUUSD)", lambda: (
        p("web_cambio", {"de": "XAUUSD"})["result"]["valor"] > 100)
    yield "cripto (BTC->USD)", lambda: p("web_cambio", {"de": "BTC", "a": "USD"})["result"]["valor"] > 0
    # Antes devolvia "1 USD = 3212 COP" con un tick verde: una respuesta
    # segura a una pregunta que nadie hizo. Eso no puede volver a pasar.
    yield "sin argumentos NO se inventa nada", lambda: falla(p("web_cambio", {}))


def ex_web_datos():
    yield "el tiempo de un sitio", lambda: bool(
        p("web_tiempo", {"lugar": "Bogota"})["result"]["resumen"])
    yield "sin sitio", lambda: falla(p("web_tiempo", {"lugar": ""}))
    yield "un sitio que no existe", lambda: falla(p("web_tiempo", {"lugar": "Zzzqqxx"}))
    yield "titulares de hoy", lambda: bool(
        p("web_noticias", {"tema": "tecnologia", "maximo": 3})["result"]["noticias"])
    yield "titulares sin tema", lambda: bool(p("web_noticias", {})["result"]["noticias"])


def ex_web_fuentes():
    yield "lista las fuentes", lambda: len(p("web_fuentes", {})["result"]["fuentes"]) >= 6
    yield "cada una dice para que sirve", lambda: all(
        f["para"] for f in p("web_fuentes", {})["result"]["fuentes"])
    yield "dice cual esta disponible", lambda: any(
        f["disponible"] for f in p("web_fuentes", {})["result"]["fuentes"])
    yield "las que faltan dicen como activarlas", lambda: all(
        f["como"] for f in p("web_fuentes", {})["result"]["fuentes"] if not f["disponible"])
    yield "no pide permiso", lambda: p("web_fuentes", {}, permitir=False)["success"]


def ex_python_run():
    yield "calcula", lambda: p("python_run", {"codigo": "sum([1,2,3])"})["result"]["valor"] == "6"
    yield "sin codigo", lambda: falla(p("python_run", {"codigo": "  "}))
    yield "un error devuelve la traza util", lambda: (
        "ZeroDivisionError" in p("python_run", {"codigo": "1/0"})["error"]
        and "_run.py" not in p("python_run", {"codigo": "1/0"})["error"])
    yield "un bucle infinito muere", lambda: falla(
        p("python_run", {"codigo": "while True: pass", "limite": 3}))
    yield "sin permiso NO ejecuta", lambda: falla(
        p("python_run", {"codigo": "1"}, permitir=False))


def ex_mcp():
    yield "dice que tiene enchufado", lambda: "servidores" in p("mcp_servidores", {})["result"]
    yield "cuenta los activos", lambda: isinstance(
        p("mcp_servidores", {})["result"]["activos"], int)
    yield "no pide permiso para mirar", lambda: p("mcp_servidores", {}, permitir=False)["success"]
    yield "una herramienta MCP que no existe", lambda: falla(
        p("mcp_nada_de_nada", {}))
    yield "el error nombra las que si hay", lambda: "python_run" in p(
        "mcp_nada_de_nada", {}).get("error", "")


def ex_hablar():
    def dice(accion, args):
        r = execute_step({"action": accion, "args": args}, str(BANCO), auto_confirm=True)
        return r.get("hablar") and args.get("mensaje", "") in str(r["result"])
    yield "responder", lambda: dice("responder", {"mensaje": "listo"})
    yield "informar (se lo invento el modelo)", lambda: dice("informar", {"mensaje": "listo"})
    yield "respond (en ingles)", lambda: dice("respond", {"mensaje": "listo"})
    yield "una herramienta inventada dice cuales hay", lambda: "web_buscar" in p(
        "inventadisima", {}).get("error", "")
    yield "hablar no pide permiso", lambda: execute_step(
        {"action": "responder", "args": {"mensaje": "x"}}, str(BANCO),
        auto_confirm=False)["success"]


EXAMENES = [
    ("fs_list", ex_fs_list), ("fs_read", ex_fs_read), ("fs_write", ex_fs_write),
    ("fs_edit", ex_fs_edit), ("fs_mkdir", ex_fs_mkdir), ("fs_delete", ex_fs_delete),
    ("fs_search", ex_fs_search), ("fs_cwd", ex_fs_cwd), ("shell_run", ex_shell_run),
    ("biblioteca", ex_biblio), ("tareas", ex_tareas), ("bitacora", ex_bitacora),
    ("web_buscar", ex_web_buscar), ("web_leer", ex_web_leer),
    ("web_cambio", ex_web_cambio), ("web tiempo/not.", ex_web_datos),
    ("web_fuentes", ex_web_fuentes),
    ("python_run", ex_python_run), ("mcp", ex_mcp),
    ("hablar", ex_hablar),
]


def main():
    BANCO.mkdir(parents=True, exist_ok=True)

    total = fallos = 0
    print(f"\n  EXAMEN · 5 pruebas por herramienta · {len(EXAMENES)} grupos\n")
    for grupo, generador in EXAMENES:
        resultados = []
        for nombre, prueba in generador():
            total += 1
            try:
                ok = bool(prueba())
            except Exception as e:
                ok = False
                nombre = f"{nombre} — excepción: {e}"[:70]
            if not ok:
                fallos += 1
            resultados.append((ok, nombre))
        bien = sum(1 for ok, _ in resultados if ok)
        print(f"  {grupo:14} {bien}/5  " + "".join("O" if ok else "X" for ok, _ in resultados))
        for ok, nombre in resultados:
            if not ok:
                print(f"                  X {nombre}")

    print(f"\n  {total - fallos}/{total} pruebas pasan\n")
    shutil.rmtree(BANCO, ignore_errors=True)


if __name__ == "__main__":
    main()
