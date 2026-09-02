"""Las VEINTE herramientas, una por una, sin modelo de por medio.

Alfa pidió comprobarlas todas. Esto llama a `execute_step` directamente: sin
modelo, sin esperas, sin azar. Separa dos cosas que se confunden todo el rato:

    ¿la herramienta FUNCIONA?        <- esto. Determinista, segundos.
    ¿el modelo la USA bien?          <- bateria_agente.py, con modelo, minutos.

La distinción importa. El 2026-09-02 Alfa vio "crear carpetas no funciona": la
herramienta funcionaba perfectamente, el modelo la llamó con una ruta relativa
y la carpeta acabó en otro sitio. Con las dos mezcladas, ese diagnóstico cuesta
una hora; separadas, se ve en un minuto cuál de las dos falla.

    python tests/bateria_herramientas.py
"""
import json
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

RAIZ = Path(__file__).parent.parent
BANCO = RAIZ / "PruebaHerramientas"
DATOS = BANCO / "datos"

# ANTES de importar core: sus modulos deciden donde guardan al leer esto. Esta
# bateria le dejo a Alfa la biblioteca con cuatro "Examen A" y el tablero con
# tareas que nadie apunto. Una prueba que ensucia los datos de quien la usa
# esta mal hecha, aunque pase.
DATOS.mkdir(parents=True, exist_ok=True)
os.environ["VIOLETA_DATA_DIR"] = str(DATOS)
origen = RAIZ / "data" / "web.json"
if origen.exists():
    shutil.copy2(origen, DATOS / "web.json")

from core.agent_mode import AGENT_TOOLS, execute_step


def paso(accion, args=None, cwd=None):
    return execute_step({"action": accion, "args": args or {}},
                        str(cwd or BANCO), auto_confirm=True)


def guardado(archivo, clave):
    """Lo que quedo en disco, en la carpeta aislada de la bateria."""
    try:
        return json.loads((DATOS / archivo).read_text(encoding="utf-8")).get(clave, [])
    except Exception:
        return []


# Cada prueba: (nombre, funcion). Devuelve (ok, nota).
# La nota solo se enseña cuando falla: un "NO" sin decir dónde mirar no sirve.

def t_fs_cwd():
    r = paso("fs_cwd")
    return r["success"] and "PruebaHerramientas" in str(r["result"]), \
        f"no devolvió el cwd: {r}"


def t_fs_mkdir():
    destino = BANCO / "sub"
    r = paso("fs_mkdir", {"path": str(destino)})
    return r["success"] and destino.is_dir(), "el directorio no está en disco"


def t_fs_write():
    destino = BANCO / "sub" / "hola.txt"
    r = paso("fs_write", {"path": str(destino), "content": "hola mundo\n"})
    return r["success"] and destino.read_text(encoding="utf-8") == "hola mundo\n", \
        "el archivo no tiene el contenido pedido"


def t_fs_read():
    r = paso("fs_read", {"path": str(BANCO / "sub" / "hola.txt")})
    return r["success"] and "hola mundo" in str(r["result"]), "no leyó el contenido"


def t_fs_list():
    r = paso("fs_list", {"path": str(BANCO)})
    entradas = r.get("result", {}).get("entries", [])
    return r["success"] and any(e["name"] == "sub" for e in entradas), \
        f"no listó lo que hay: {entradas}"


def t_fs_list_cuenta():
    """El listado tiene que decir CUÁNTAS cosas hay.

    El 2026-09-02 Alfa le pidió contar carpetas en C:\\AI: la herramienta
    devolvió 14 y ella contestó "15" enumerando 16, partiendo "APPS STUDIOS
    CURSO" en tres. Contar es trabajo del código, no del modelo.
    """
    r = paso("fs_list", {"path": str(BANCO)})
    res = r.get("result", {})
    return "dirs" in res and "files" in res, \
        f"no separa carpetas de archivos ni las cuenta: {list(res)}"


def t_fs_edit():
    destino = BANCO / "sub" / "hola.txt"
    r = paso("fs_edit", {"path": str(destino), "old_text": "mundo",
                         "new_text": "Alfa"})
    return r["success"] and "Alfa" in destino.read_text(encoding="utf-8"), \
        "no reemplazó el texto"


def t_fs_search():
    r = paso("fs_search", {"path": str(BANCO), "pattern": "hola"})
    return r["success"] and any("hola" in x for x in r["result"].get("results", [])), \
        "no encontró el archivo por nombre"


def t_fs_delete():
    destino = BANCO / "sub" / "hola.txt"
    r = paso("fs_delete", {"path": str(destino)})
    return r["success"] and not destino.exists(), "el archivo sigue ahí"


def t_shell_run():
    r = paso("shell_run", {"command": "python --version"})
    return r["success"] and "Python" in str(r["result"]), f"no ejecutó: {r}"


def t_sandbox():
    """Fuera del sandbox NO se toca, ni para leer."""
    r = paso("fs_read", {"path": "C:/Windows/win.ini"})
    return not r["success"], "dejó leer fuera del sandbox"


def t_biblio_guardar():
    r = paso("biblio_guardar", {"titulo": "Prueba herramientas", "tipo": "nota",
                                "contenido": "un contenido de prueba"})
    return r["success"] and any("Prueba herramientas" in (x.get("titulo") or "")
                                for x in guardado("biblioteca.json", "recursos")), \
        "no quedó guardado en disco"


def t_biblio_buscar():
    r = paso("biblio_buscar", {"consulta": "Prueba herramientas"})
    return r["success"] and r["result"].get("total", 0) > 0, "no encontró lo que acaba de guardar"


def t_tareas_crear():
    r = paso("tareas_crear", {"texto": "Tarea de prueba de herramientas"})
    return r["success"] and any("prueba de herramientas" in (t.get("texto") or "").lower()
                                for t in guardado("tareas.json", "tareas")), \
        "no quedó guardada en disco"


def t_tareas_ver():
    r = paso("tareas_ver", {})
    return r["success"] and r["result"].get("total", 0) > 0, "no devolvió tareas"


def t_bitacora_ver():
    r = paso("bitacora_ver", {})
    return r["success"] and "fallos" in r["result"], "no devolvió la bitácora"


def t_web_buscar():
    r = paso("web_buscar", {"consulta": "Ada Lovelace", "maximo": 2})
    return r["success"] and r["result"].get("resultados"), f"sin resultados: {r.get('error')}"


def t_web_fuentes():
    r = paso("web_fuentes", {})
    return r["success"] and len(r["result"].get("fuentes", [])) >= 6, "no listó las fuentes"


def t_web_leer():
    r = paso("web_leer", {"url": "https://es.wikipedia.org/wiki/Ada_Lovelace",
                          "max_chars": 400})
    return r["success"] and "Lovelace" in r["result"].get("texto", ""), \
        f"no leyó la página: {r.get('error')}"


def t_web_cambio():
    r = paso("web_cambio", {"de": "USD", "a": "COP"})
    return r["success"] and r["result"].get("valor", 0) > 0, f"sin cotización: {r.get('error')}"


def t_web_tiempo():
    r = paso("web_tiempo", {"lugar": "Bogota"})
    return r["success"] and r["result"].get("resumen"), f"sin tiempo: {r.get('error')}"


def t_web_noticias():
    r = paso("web_noticias", {"tema": "tecnologia", "maximo": 3})
    return r["success"] and r["result"].get("noticias"), f"sin noticias: {r.get('error')}"


def t_confirmacion():
    """Lo que puede romper algo tiene que PARAR y pedir permiso."""
    fallos = []
    for accion, args in (("fs_write", {"path": str(BANCO / "x.txt"), "content": "x"}),
                         ("fs_delete", {"path": str(BANCO / "x.txt")}),
                         ("shell_run", {"command": "echo hola"}),
                         ("tareas_crear", {"texto": "no deberia crearse"})):
        r = execute_step({"action": accion, "args": args}, str(BANCO), auto_confirm=False)
        if not r.get("needs_confirm"):
            fallos.append(accion)
    return not fallos, f"ejecutaron sin pedir permiso: {fallos}"


def t_hablar():
    """`responder` no es herramienta, pero es como termina hablando."""
    r = execute_step({"action": "responder", "args": {"mensaje": "listo"}},
                     str(BANCO), auto_confirm=True)
    return r["success"] and r.get("hablar"), "no reconoció 'responder'"


PRUEBAS = [
    ("fs_cwd          dónde está", t_fs_cwd),
    ("fs_mkdir        crear carpeta", t_fs_mkdir),
    ("fs_write        crear archivo", t_fs_write),
    ("fs_read         leer archivo", t_fs_read),
    ("fs_list         listar", t_fs_list),
    ("fs_list         cuenta carpetas y archivos", t_fs_list_cuenta),
    ("fs_edit         editar archivo", t_fs_edit),
    ("fs_search       buscar por nombre", t_fs_search),
    ("fs_delete       borrar", t_fs_delete),
    ("shell_run       ejecutar comando", t_shell_run),
    ("sandbox         no sale de su corral", t_sandbox),
    ("biblio_guardar  guardar en biblioteca", t_biblio_guardar),
    ("biblio_buscar   buscar en biblioteca", t_biblio_buscar),
    ("tareas_crear    apuntar tarea", t_tareas_crear),
    ("tareas_ver      ver el tablero", t_tareas_ver),
    ("bitacora_ver    ver sus fallos", t_bitacora_ver),
    ("web_buscar      buscar fuera", t_web_buscar),
    ("web_fuentes     qué fuentes tiene", t_web_fuentes),
    ("web_leer        leer una página", t_web_leer),
    ("web_cambio      cotización", t_web_cambio),
    ("web_tiempo      el tiempo", t_web_tiempo),
    ("web_noticias    titulares", t_web_noticias),
    ("permisos        pide antes de romper", t_confirmacion),
    ("responder       terminar hablando", t_hablar),
]


def main():
    BANCO.mkdir(parents=True, exist_ok=True)

    declaradas = {t["name"] for t in AGENT_TOOLS}
    print(f"\n  {len(declaradas)} herramientas declaradas · {len(PRUEBAS)} pruebas\n")

    filas = []
    for nombre, prueba in PRUEBAS:
        try:
            ok, nota = prueba()
        except Exception as e:
            ok, nota = False, f"excepción: {e}"[:80]
        filas.append((nombre, bool(ok), "" if ok else nota))
        print(f"  [{'OK' if ok else 'NO'}] {nombre}")
        if not ok:
            print(f"       -> {nota}")

    # Ninguna herramienta declarada puede quedarse sin probar: si se añade una
    # y nadie la prueba, se descubre el dia que falla delante de Alfa.
    probadas = {n.split()[0] for n, _ in PRUEBAS}
    sin_probar = sorted(declaradas - probadas)
    bien = sum(1 for f in filas if f[1])

    print(f"\n  {bien}/{len(filas)} funcionan")
    if sin_probar:
        print(f"  SIN PROBAR: {', '.join(sin_probar)}")
    print()
    shutil.rmtree(BANCO, ignore_errors=True)


if __name__ == "__main__":
    main()
