"""Saca la basura de la memoria de Violeta.

Alfa lo dijo claro el 2026-09-02: "hola pluton hola mundo y todo lo que yo
haya hecho de pruebas limpialo, nada sirve, solo deja lo que tu estas
programando". Y tenia razon: la memoria estaba con 74 apuntes de Violeta
anotando su propia contabilidad, ocho "test = A Alfa le gusta Python", tres
proyectos llamados literalmente "proyecto" y "hola mundo" en la biblioteca.

Una memoria con ruido es PEOR que una memoria vacia: lo que recuerda mal se
lo cree, y lo repite. Y esto se vuelve a acumular solo, asi que va como
herramienta y no como limpieza de una vez.

    python limpiar.py            enseña lo que haria, sin tocar nada
    python limpiar.py --hazlo    lo hace, con copia de seguridad antes

Lo que se va y por que:

    memory_ops      Violeta apuntando que apunto algo. No es memoria, es log.
    pruebas         "test", "demo", "DemoMemoria", "alga_1": andamios.
    duplicados      la misma clave con el mismo valor, varias veces.
    biblioteca      "hola mundo", "Hola Pluton": experimentos de Alfa.

Lo que se queda pase lo que pase: su nombre, su hardware, su profesion, sus
preferencias reales, los proyectos con nombre de verdad y las sesiones.
"""
from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

DATOS = Path(__file__).parent / "data"

# Claves que son andamios de prueba, no memoria.
CLAVES_BASURA = {
    "test", "demo", "demo_preferencia", "alga_1", "prueba", "ejemplo",
    "DemoMemoria", "estado_operativo",
}

# Titulos que Alfa marco como experimentos suyos.
TITULOS_BASURA = {
    "hola mundo", "Hola Pluton", "Examen A", "Prueba herramientas",
    "Prueba", "Test", "prueba",
}

# Un "proyecto" llamado "proyecto" no es un proyecto: es una consulta suelta
# que se guardo donde no iba.
NOMBRES_VAGOS = {"proyecto", "project", "sin nombre", "nuevo", "test"}

# Pero mal GUARDADO no es lo mismo que basura. Entre los cuatro "proyecto"
# habia uno real: "Plan de trading scalping diario para XAU/USD, Nasdaq,
# S&P500". Eso es algo que Alfa hace, y ademas explica por que pregunto hoy
# por el oro. Lo que tiene contenido de verdad se rescata con nombre propio,
# no se tira con el resto.
RESCATAR = [
    ("trading", "trading_alfa",
     "Alfa opera scalping diario en XAU/USD, Nasdaq, S&P500 y Dow Jones."),
]


def _rescatar(lista: list, quitado: list) -> list:
    """Saca de la basura lo que tiene contenido y le pone nombre."""
    salvados = []
    for pista, nombre, texto in RESCATAR:
        for x in lista:
            if pista in _valor(x).lower() and _campos(x).lower() in NOMBRES_VAGOS:
                salvados.append({"key": nombre, "value": texto,
                                 "context": "general", "source": "rescatado"})
                quitado.append(f"RESCATADO como '{nombre}': {texto}")
                break
    return salvados


def _campos(x: dict) -> str:
    return str(x.get("key") or x.get("name") or x.get("titulo")
               or x.get("texto") or "").strip()


def _valor(x: dict) -> str:
    return str(x.get("value") or x.get("description") or x.get("contenido")
               or x.get("entry") or x.get("observation") or "").strip()


def limpiar_memoria(d: dict, quitado: list) -> dict:
    # 1. El log de la contabilidad propia. No es lo que Violeta SABE.
    antes = len(d.get("daily_log") or [])
    d["daily_log"] = [x for x in (d.get("daily_log") or [])
                      if x.get("category") != "memory_ops"]
    if antes != len(d["daily_log"]):
        quitado.append(f"daily_log: {antes - len(d['daily_log'])} apuntes de "
                       f"'memory_ops' (Violeta anotando que apunto algo)")

    # 2. Observaciones de sesiones de prueba.
    antes = len(d.get("learning") or [])
    d["learning"] = [
        x for x in (d.get("learning") or [])
        if not any(p in (str(x.get("category", "")) + _valor(x)).lower()
                   for p in ("demo", "prueba", "test", "evaluar rendimiento",
                             "evaluar velocidad"))]
    if antes != len(d["learning"]):
        quitado.append(f"learning: {antes - len(d['learning'])} observaciones "
                       f"de sesiones de prueba")

    # 3. Lo mal guardado, a facts con nombre propio, antes de barrer.
    salvados = _rescatar(d.get("projects") or [], quitado)
    if salvados:
        d["facts"] = (d.get("facts") or []) + salvados

    # 4. Claves-andamio y proyectos sin nombre.
    for seccion in ("facts", "preferences", "projects", "skills"):
        lista = d.get(seccion) or []
        antes = len(lista)
        lista = [x for x in lista
                 if _campos(x) not in CLAVES_BASURA
                 and _campos(x).lower() not in NOMBRES_VAGOS]
        # 5. Una clave, un valor. Habia `nombre_usuario = ALFA` y
        #    `nombre_usuario = Oscar` a la vez: con dos respuestas guardadas
        #    para la misma pregunta, contesta la que le toque. Se queda la
        #    ultima, que es la mas reciente.
        vistos, unicos = set(), []
        for x in reversed(lista):
            clave = _campos(x).lower()
            if clave in vistos:
                continue
            vistos.add(clave)
            unicos.append(x)
        lista = list(reversed(unicos))
        if antes != len(lista):
            quitado.append(f"{seccion}: {antes - len(lista)} entradas "
                           f"(pruebas y duplicados)")
        d[seccion] = lista
    return d


def limpiar_lista(ruta: Path, clave: str, campo: str, quitado: list) -> None:
    """Biblioteca y tablero: fuera los experimentos y los duplicados."""
    if not ruta.exists():
        return
    d = json.loads(ruta.read_text(encoding="utf-8"))
    lista = d.get(clave) or []
    antes = len(lista)
    lista = [x for x in lista
             if str(x.get(campo) or "").strip() not in TITULOS_BASURA]
    vistos, unicos = set(), []
    for x in lista:
        huella = str(x.get(campo) or "").strip().lower()
        if huella in vistos:
            continue
        vistos.add(huella)
        unicos.append(x)
    d[clave] = unicos
    if antes != len(unicos):
        quitado.append(f"{ruta.name}: {antes - len(unicos)} entradas "
                       f"(experimentos y duplicados)")
    ruta.write_text(json.dumps(d, ensure_ascii=False, indent=2),
                    encoding="utf-8")


def contar(ruta: Path) -> dict:
    try:
        d = json.loads(ruta.read_text(encoding="utf-8"))
    except Exception:
        return {}
    return {k: len(v) for k, v in d.items() if isinstance(v, list)}


def main() -> int:
    hazlo = "--hazlo" in sys.argv
    mem = DATOS / "memory.json"
    if not mem.exists():
        print("No hay data/memory.json")
        return 1

    print(f"\n  {'LIMPIANDO' if hazlo else 'ENSAYO — no toco nada'}\n")
    antes = {"memory.json": contar(mem),
             "biblioteca.json": contar(DATOS / "biblioteca.json"),
             "tareas.json": contar(DATOS / "tareas.json")}

    if hazlo:
        # Copia primero. Borrar memoria sin vuelta atras no se hace.
        sello = datetime.now().strftime("%Y%m%d_%H%M%S")
        respaldo = DATOS / f"respaldo_{sello}"
        respaldo.mkdir(exist_ok=True)
        for f in ("memory.json", "biblioteca.json", "tareas.json"):
            if (DATOS / f).exists():
                shutil.copy2(DATOS / f, respaldo / f)
        print(f"  Copia de seguridad en data/{respaldo.name}/\n")

    quitado: list[str] = []
    d = json.loads(mem.read_text(encoding="utf-8"))
    d = limpiar_memoria(d, quitado)
    if hazlo:
        mem.write_text(json.dumps(d, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        limpiar_lista(DATOS / "biblioteca.json", "recursos", "titulo", quitado)
        limpiar_lista(DATOS / "tareas.json", "tareas", "texto", quitado)
    else:
        # En ensayo se calcula igual, pero sobre una copia en memoria.
        for ruta, clave, campo in ((DATOS / "biblioteca.json", "recursos", "titulo"),
                                   (DATOS / "tareas.json", "tareas", "texto")):
            if not ruta.exists():
                continue
            lista = json.loads(ruta.read_text(encoding="utf-8")).get(clave) or []
            vistos, quedan = set(), 0
            for x in lista:
                t = str(x.get(campo) or "").strip()
                if t in TITULOS_BASURA or t.lower() in vistos:
                    continue
                vistos.add(t.lower())
                quedan += 1
            if quedan != len(lista):
                quitado.append(f"{ruta.name}: {len(lista) - quedan} entradas "
                               f"(experimentos y duplicados)")

    for linea in quitado:
        print(f"    - {linea}")
    if not quitado:
        print("    Nada que limpiar.")

    print("\n  Queda en memoria:")
    for seccion in ("facts", "preferences", "projects", "skills",
                    "learning", "episodes", "daily_log"):
        v = d.get(seccion) or []
        print(f"    {seccion:12} {antes['memory.json'].get(seccion, 0):3} -> {len(v):3}")
        for x in v[:8]:
            etiqueta, valor = _campos(x), _valor(x)
            if etiqueta or valor:
                print(f"                 · {etiqueta[:28]:30} {valor[:50]}")

    if not hazlo:
        print("\n  Esto era un ensayo. Para hacerlo: python limpiar.py --hazlo\n")
    else:
        print("\n  Hecho.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
