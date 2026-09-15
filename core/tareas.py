"""Tablero de tareas de Violeta — el Google Keep de Alfa.

Comparte forma con la biblioteca (cosas con etiquetas que se crean, editan,
buscan y borran) pero se diferencia en lo único que importa: aquí hay ESTADO.
Una tarea está hecha o pendiente, puede estar fijada arriba y tiene prioridad.
Una nota de biblioteca no cambia; una tarea es justo lo que cambia.

Archivo propio, como la biblioteca, y por la misma razón: memory.json se
inyecta entero en cada prompt y una lista de tareas ahí dentro se comería el
contexto. Violeta no necesita recordarlas de memoria: necesita consultarlas.
"""
from __future__ import annotations

import json
import os
import unicodedata
import uuid
from datetime import datetime
from pathlib import Path

_POR_DEFECTO = Path(__file__).parent.parent / "data" / "tareas.json"

# Los tests lo sustituyen con patch.object; el centinela distingue
# "nadie lo ha tocado" de "lo han puesto a un valor".
_CENTINELA = object()
ARCHIVO = _CENTINELA

PRIORIDADES = ("alta", "normal", "baja")
_PESO = {"alta": 0, "normal": 1, "baja": 2}

# LAS CINCO COLUMNAS DEL TABLERO.
#
# Alfa, 2026-09-07, con una captura de su Jira: «me parece importante poner el
# título de la columna BACKLOG, To Do, In Progress, In Review y Done», y
# «ponlo en español». Estas son esas cinco, con nombres que se leen en
# castellano y no traducidos a medias.
#
# Hasta hoy una tarea solo tenía `hecha`: dos estados, pendiente o hecha. Eso
# sirve para una lista de la compra y no para saber qué está a medias. `hecha`
# NO desaparece —lo leen las herramientas del agente, los filtros, la píldora
# del saludo y varias pruebas— sino que pasa a ser la sombra de `estado`: es
# verdadera cuando el estado es "hecha", y se mantienen sincronizados en un
# solo sitio (`_sincronizar`). Dos campos que dicen lo mismo y se pueden
# contradecir es exactamente el fallo que llevamos toda la semana cazando.
ESTADOS = ("pila", "por_hacer", "en_curso", "en_revision", "hecha")
ESTADOS_NOMBRE = {
    "pila": "Pila",
    "por_hacer": "Por hacer",
    "en_curso": "En curso",
    "en_revision": "En revisión",
    "hecha": "Hechas",
}
# `ESTADOS_NOMBRE` son rótulos de COLUMNA, y por eso "Hechas" va en plural: una
# columna agrupa varias. Para hablar de UNA tarea hace falta otra palabra, o
# sale «[hechas] Terminada», que no es castellano. Se separan aquí y no en el
# sitio que las usa, para que no haya dos vocabularios sueltos por el código.
#
# «pendiente» se conserva para `por_hacer` a propósito: es lo que Alfa lee
# desde siempre y lo que dicen las pruebas del agente. Lo que se arregla no es
# esa palabra, sino que `en_curso` y `en_revision` también salieran así.
ESTADO_ETIQUETA = {
    "pila": "pila",
    "por_hacer": "pendiente",
    "en_curso": "en curso",
    "en_revision": "en revisión",
    "hecha": "hecha",
}

# Dónde cae una tarea que se apunta sin decir nada. No "pila": lo que apuntas
# de pasada es algo que quieres hacer, no algo que archivas.
ESTADO_INICIAL = "por_hacer"


def _sincronizar(t: dict) -> dict:
    """Deja `estado` y `hecha` de acuerdo, y rellena lo que falte.

    Es el único sitio donde se decide cuál manda, y manda `estado` salvo que
    no exista. Así una tarea guardada antes de que existieran las columnas
    —todas las de Alfa— entra al tablero en la columna correcta sin migración
    de datos ni script que haya que acordarse de correr.
    """
    estado = t.get("estado")
    if estado not in ESTADOS:
        estado = "hecha" if t.get("hecha") else ESTADO_INICIAL
    t["estado"] = estado
    t["hecha"] = (estado == "hecha")
    if t["hecha"] and not t.get("completada"):
        t["completada"] = datetime.now().isoformat()
    if not t["hecha"]:
        t["completada"] = None
    return t


def _archivo() -> Path:
    if ARCHIVO is not _CENTINELA:
        return Path(ARCHIVO)
    base = os.environ.get("VIOLETA_DATA_DIR")
    return Path(base) / "tareas.json" if base else _POR_DEFECTO


def _leer() -> dict:
    """Lee el archivo y SINCRONIZA cada tarea al salir.

    La sincronización va aquí, en la puerta de entrada, y no en cada función
    que lea tareas: así una tarea guardada antes de que existieran las
    columnas —todas las de Alfa, del 31 de agosto— aparece en su columna sin
    migración de datos, sin script que haya que acordarse de correr y sin que
    ninguna de las quince funciones de abajo tenga que preguntarse si el
    campo existe.
    """
    try:
        datos = json.loads(_archivo().read_text(encoding="utf-8"))
    except Exception:
        return {"tareas": []}
    for t in datos.get("tareas", []):
        _sincronizar(t)
    return datos


def _escribir(datos: dict) -> None:
    f = _archivo()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def _plano(texto: str) -> str:
    """Minúsculas y sin acentos, para que buscar 'cafe' encuentre 'café'."""
    sin_tildes = unicodedata.normalize("NFD", str(texto or ""))
    return "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn").lower()


def _limpiar_etiquetas(etiquetas) -> list:
    vistas, salida = set(), []
    for e in etiquetas or []:
        t = str(e).strip().lower()
        if t and t not in vistas:
            vistas.add(t)
            salida.append(t)
    return salida


def crear(texto: str, etiquetas=None, prioridad: str = "normal",
          nota: str = "", estado: str = ESTADO_INICIAL) -> dict:
    texto = (texto or "").strip()
    if not texto:
        return {"success": False, "error": "La tarea necesita un texto."}

    tarea = {
        "id": uuid.uuid4().hex[:12],
        "texto": texto,
        "estado": estado if estado in ESTADOS else ESTADO_INICIAL,
        "hecha": False,
        "fijada": False,
        # Una prioridad inventada no puede costarnos la tarea.
        "prioridad": prioridad if prioridad in PRIORIDADES else "normal",
        "etiquetas": _limpiar_etiquetas(etiquetas),
        "nota": (nota or "").strip(),
        "creada": datetime.now().isoformat(),
        "completada": None,
    }
    _sincronizar(tarea)
    datos = _leer()
    datos.setdefault("tareas", []).append(tarea)
    _escribir(datos)
    return {"success": True, "tarea": tarea}


def obtener(tid: str):
    return next((t for t in _leer().get("tareas", []) if t.get("id") == tid), None)


def mover(tid: str, estado: str) -> dict:
    """Cambia una tarea de columna. Es lo que hace el arrastre del tablero."""
    if estado not in ESTADOS:
        return {"success": False,
                "error": f"Columna desconocida: '{estado}'. Hay: {', '.join(ESTADOS)}."}
    datos = _leer()
    for t in datos.get("tareas", []):
        if t.get("id") != tid:
            continue
        t["estado"] = estado
        # `completada` se recalcula aqui: mover a "hecha" pone la fecha y
        # sacarla de ahi la quita. Es lo que hace que "que hice ayer" siga
        # siendo verdad cuando una tarea vuelve atras.
        t["completada"] = None if estado != "hecha" else t.get("completada")
        _sincronizar(t)
        _escribir(datos)
        return {"success": True, "tarea": t}
    return {"success": False, "error": f"No encuentro la tarea {tid}."}


def por_columna(etiqueta: str = "") -> dict:
    """Las tareas repartidas en las cinco columnas, listas para pintar."""
    tareas = _ordenar(_leer().get("tareas", []))
    if etiqueta:
        e = etiqueta.strip().lower()
        tareas = [t for t in tareas if e in t.get("etiquetas", [])]
    columnas = {c: [] for c in ESTADOS}
    for t in tareas:
        columnas[t.get("estado", ESTADO_INICIAL)].append(t)
    return {
        "columnas": [
            {"id": c, "nombre": ESTADOS_NOMBRE[c], "tareas": columnas[c],
             "total": len(columnas[c])}
            for c in ESTADOS
        ],
        "total": len(tareas),
    }


def _ordenar(lista: list) -> list:
    """Fijadas arriba, hechas abajo, y entre pendientes manda la prioridad.

    Es el orden en que uno mira un tablero: primero lo que decidiste destacar,
    luego lo urgente, y lo terminado al final para no estorbar.
    """
    return sorted(lista, key=lambda t: (
        t.get("hecha", False),
        not t.get("fijada", False),
        _PESO.get(t.get("prioridad", "normal"), 1),
        t.get("creada", ""),
    ))


def listar(solo: str = "", etiqueta: str = "") -> dict:
    tareas = _leer().get("tareas", [])
    if solo == "pendientes":
        tareas = [t for t in tareas if not t.get("hecha")]
    elif solo == "hechas":
        tareas = [t for t in tareas if t.get("hecha")]
    if etiqueta:
        e = etiqueta.strip().lower()
        tareas = [t for t in tareas if e in t.get("etiquetas", [])]
    return {"tareas": _ordenar(tareas), "total": len(tareas)}


def buscar(consulta: str = "") -> dict:
    tareas = _leer().get("tareas", [])
    q = _plano(consulta).strip()
    if q:
        palabras = q.split()

        def encaja(t):
            heno = _plano(f"{t.get('texto','')} {t.get('nota','')} "
                          f"{' '.join(t.get('etiquetas', []))}")
            return all(p in heno for p in palabras)

        tareas = [t for t in tareas if encaja(t)]
    return {"tareas": _ordenar(tareas), "total": len(tareas), "consulta": consulta}


def marcar(tid: str, hecha: bool = True) -> dict:
    datos = _leer()
    for t in datos.get("tareas", []):
        if t.get("id") != tid:
            continue
        # Marcar es mover a la ultima columna o sacarla de ella. Un booleano
        # suelto y una columna que se pueden contradecir es el fallo que
        # `_sincronizar` existe para impedir.
        t["estado"] = "hecha" if hecha else (
            t.get("estado") if t.get("estado") not in (None, "hecha") else ESTADO_INICIAL)
        # La fecha sirve para "¿qué hice ayer?", que es media gracia del tablero.
        t["completada"] = datetime.now().isoformat() if hecha else None
        _sincronizar(t)
        _escribir(datos)
        return {"success": True, "tarea": t}
    return {"success": False, "error": f"No encuentro la tarea {tid}."}


def editar(tid: str, **cambios) -> dict:
    datos = _leer()
    for t in datos.get("tareas", []):
        if t.get("id") != tid:
            continue
        for campo in ("texto", "nota"):
            if cambios.get(campo) is not None:
                t[campo] = str(cambios[campo]).strip()
        if cambios.get("prioridad") in PRIORIDADES:
            t["prioridad"] = cambios["prioridad"]
        if cambios.get("etiquetas") is not None:
            t["etiquetas"] = _limpiar_etiquetas(cambios["etiquetas"])
        if cambios.get("fijada") is not None:
            t["fijada"] = bool(cambios["fijada"])
        if cambios.get("estado") in ESTADOS:
            t["estado"] = cambios["estado"]
        _sincronizar(t)
        _escribir(datos)
        return {"success": True, "tarea": t}
    return {"success": False, "error": f"No encuentro la tarea {tid}."}


def borrar(tid: str) -> dict:
    datos = _leer()
    antes = len(datos.get("tareas", []))
    datos["tareas"] = [t for t in datos.get("tareas", []) if t.get("id") != tid]
    if len(datos["tareas"]) == antes:
        return {"success": False, "error": f"No encuentro la tarea {tid}."}
    _escribir(datos)
    return {"success": True, "borrada": tid}


def limpiar_hechas() -> dict:
    """Vacía lo terminado de una vez, que es como se usa un tablero de verdad."""
    datos = _leer()
    antes = len(datos.get("tareas", []))
    datos["tareas"] = [t for t in datos.get("tareas", []) if not t.get("hecha")]
    borradas = antes - len(datos["tareas"])
    _escribir(datos)
    return {"success": True, "borradas": borradas}


def etiquetas() -> list:
    cuenta = {}
    for t in _leer().get("tareas", []):
        for e in t.get("etiquetas", []):
            cuenta[e] = cuenta.get(e, 0) + 1
    return sorted(cuenta.items(), key=lambda x: (-x[1], x[0]))


def resumen() -> dict:
    """Lo que Violeta necesita para saludar con lo pendiente."""
    tareas = _leer().get("tareas", [])
    pendientes = [t for t in tareas if not t.get("hecha")]
    return {
        "pendientes": len(pendientes),
        "hechas": len(tareas) - len(pendientes),
        "urgentes": [t["texto"] for t in pendientes if t.get("prioridad") == "alta"][:5],
        "proximas": [t["texto"] for t in _ordenar(pendientes)][:5],
    }

def linea_pendientes() -> str:
    """Una linea para el saludo. Vacia si no hay nada pendiente.

    Si no hay nada, no se dice nada: un saludo que anuncia "no tienes tareas"
    todos los dias es ruido. Y manda lo urgente, porque de eso va tener
    prioridades.
    """
    try:
        r = resumen()
    except Exception:
        return ""
    n = r.get("pendientes", 0)
    if not n:
        return ""
    cabeza = (r.get("urgentes") or r.get("proximas") or [""])[0]
    if n == 1:
        return f"Tienes una tarea pendiente: {cabeza}."
    return f"Tienes {n} tareas pendientes; la primera es {cabeza}."
