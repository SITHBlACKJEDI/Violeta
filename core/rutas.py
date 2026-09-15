"""Sugerencias de rutas para el arroba `@` del terminal del agente.

POR QUÉ EXISTE — Alfa, 15 de septiembre de 2026: «el arroba para que el agente
pueda leer lo que yo le indique con el arroba». No existía en ninguna parte de
la interfaz, ni en el chat ni en el agente.

Y NO ES LO MISMO QUE ADJUNTAR, aunque se parezcan:

    adjuntar  sube el CONTENIDO del archivo dentro del mensaje
    @         señala una RUTA y deja que el agente decida qué hacer con ella

La diferencia importa de verdad. Con un adjunto, un log de 200 MB no cabe y hay
que recortarlo antes de que el modelo lo vea. Con `@`, el agente recibe la ruta
y puede leer sólo las últimas cien líneas, buscar dentro, o editarlo en su
sitio. Adjuntar es para lo que Alfa trae de fuera; `@` es para lo que ya está
en el disco y el agente puede tocar.

LAS TRES COSAS QUE HACEN QUE ESTO SEA USABLE Y NO UN BUSCADOR LENTO

1. **Nunca sale del sandbox.** Se buscan sólo las carpetas autorizadas, y cada
   resultado se comprueba otra vez antes de devolverlo. Un autocompletado que
   enseña rutas que luego el agente no puede abrir es peor que no tenerlo.

2. **Se para pronto.** `C:\\AI` tiene decenas de miles de archivos: un recorrido
   completo por cada tecla es medio segundo de espera por letra. Se recorre por
   niveles —lo de cerca primero, que es lo que Alfa quiere el 90 % de las
   veces— con tope de resultados y de nodos mirados.

3. **Se salta lo que nadie escribe a mano.** `node_modules`, `.git`,
   `__pycache__`, `.venv`: carpetas enormes donde no está lo que Alfa busca y
   que se comen el presupuesto de búsqueda antes de llegar a su código.
"""
from __future__ import annotations

import os
from pathlib import Path

from .filesystem import is_path_allowed, raices

# Lo que no se mira nunca. No es una cuestión de gusto: son las carpetas que
# multiplican por cien el coste del recorrido y donde nunca está lo que se
# busca a mano.
SALTAR = {
    "node_modules", ".git", "__pycache__", ".venv", "venv", "env",
    ".idea", ".vscode", "dist", "build", ".next", ".cache", ".mypy_cache",
    ".pytest_cache", "site-packages", ".gradle", "target", "bin", "obj",
}

# Cuántos nodos se miran como mucho antes de rendirse. Medido con la carpeta de
# Alfa: por debajo de 4.000 se queda corto en `C:/AI`, por encima de 12.000 la
# espera se nota al teclear. 8.000 es donde deja de notarse y sigue
# encontrando.
TOPE_NODOS = 8000
TOPE_HONDO = 6


def _ordenar(cands: list[dict], aguja: str) -> list[dict]:
    """Lo más parecido primero, y las carpetas antes que los archivos.

    Que empiece por lo que Alfa escribió vale más que contenerlo en medio: si
    teclea «serv», `server.py` va antes que `mi_observador.py`. Y a igualdad,
    lo corto antes que lo largo, porque lo corto suele ser lo que buscaba.
    """
    def clave(c):
        n = c["nombre"].lower()
        return (0 if n.startswith(aguja) else 1, len(n), n)
    return sorted(cands, key=clave)


def sugerir(consulta: str = "", tope: int = 20) -> dict:
    """Rutas que encajan con lo que Alfa lleva escrito tras el `@`.

    Dos modos, y se elige solo:

      · Si lo escrito es una ruta —lleva `/` o `\\` y su carpeta existe—, se
        lista ESA carpeta. Es lo que hace falta para bajar paso a paso.
      · Si es un nombre suelto, se busca por nombre en las carpetas
        autorizadas. Es lo que hace falta el 90 % de las veces: Alfa sabe cómo
        se llama el archivo y no dónde está.
    """
    consulta = (consulta or "").strip().strip('"')
    salida: list[dict] = []

    # ── Modo ruta: bajar por una carpeta concreta ─────────────────────────
    if "/" in consulta or "\\" in consulta:
        crudo = consulta.replace("\\", "/")
        if crudo.endswith("/"):
            carpeta, aguja = crudo, ""
        else:
            carpeta, _, aguja = crudo.rpartition("/")
        try:
            p = Path(carpeta or "/").expanduser()
            if p.is_dir() and is_path_allowed(str(p)):
                for hijo in sorted(p.iterdir(), key=lambda x: x.name.lower()):
                    if hijo.name.startswith(".") and not aguja.startswith("."):
                        continue
                    if aguja and not hijo.name.lower().startswith(aguja.lower()):
                        continue
                    salida.append({"ruta": str(hijo), "nombre": hijo.name,
                                   "dir": hijo.is_dir()})
                    if len(salida) >= tope * 2:
                        break
                return {"success": True, "modo": "carpeta",
                        "sugerencias": _limpiar(salida, aguja.lower(), tope)}
        except OSError:
            pass

    # ── Modo nombre: buscar en lo autorizado, por niveles ─────────────────
    aguja = consulta.lower()
    vistos = 0
    # Por niveles y no en profundidad: lo que está cerca de la raíz es lo que
    # Alfa quiere casi siempre, y con `os.walk` normal un `node_modules` a
    # tres niveles se lleva el presupuesto entero antes de llegar a `core/`.
    cola: list[Path] = [Path(r) for r in raices()]
    cands: list[dict] = []
    hondo = 0
    while cola and vistos < TOPE_NODOS and hondo < TOPE_HONDO:
        siguiente: list[Path] = []
        for carpeta in cola:
            if vistos >= TOPE_NODOS:
                break
            try:
                with os.scandir(carpeta) as it:
                    for e in it:
                        vistos += 1
                        if vistos >= TOPE_NODOS:
                            break
                        nombre = e.name
                        if nombre.startswith(".") or nombre in SALTAR:
                            continue
                        try:
                            es_dir = e.is_dir()
                        except OSError:
                            continue
                        if es_dir:
                            siguiente.append(Path(e.path))
                        if aguja and aguja not in nombre.lower():
                            continue
                        cands.append({"ruta": e.path, "nombre": nombre,
                                      "dir": es_dir})
                        # Se corta DENTRO del nivel y no solo al acabarlo: con
                        # «server» se recorrian 8.000 nodos y 480 ms para
                        # devolver veinte, porque terminaba el nivel entero
                        # antes de mirar si ya sobraba.
                        if len(cands) >= tope * 4:
                            break
                    if len(cands) >= tope * 4:
                        break
            except OSError:
                continue
        cola = siguiente
        hondo += 1
        # Con bastantes candidatos ya no se baja más: seguir sólo añade cosas
        # peores y cuesta tiempo por cada tecla.
        if len(cands) >= tope * 4:
            break

    return {"success": True, "modo": "nombre",
            "sugerencias": _limpiar(cands, aguja, tope), "mirados": vistos}


def _limpiar(cands: list[dict], aguja: str, tope: int) -> list[dict]:
    """Ordena, quita repetidos y deja las rutas absolutas.

    LOS REPETIDOS NO SON UN DETALLE. `raices()` devuelve `C:\\AI\\ESCARLATIA` y
    `C:\\AI`, que se contienen: el mismo `CHECKLIST.md` aparecía dos veces, una
    por cada camino. Una lista de veinte con la mitad repetida es una lista de
    diez que además parece rota.

    Y las rutas se resuelven a absolutas porque el prompt del agente le pide
    «rutas ABSOLUTAS» y con razón: una relativa se interpreta contra el
    directorio de trabajo, que casi nunca es donde Alfa estaba mirando.
    """
    fuera, vistas = [], set()
    for c in _ordenar(cands, aguja):
        try:
            absoluta = str(Path(c["ruta"]).resolve())
        except OSError:
            continue
        clave = os.path.normcase(absoluta)
        if clave in vistas:
            continue
        if not is_path_allowed(absoluta):
            continue
        vistas.add(clave)
        fuera.append({**c, "ruta": absoluta})
        if len(fuera) >= tope:
            break
    return fuera
