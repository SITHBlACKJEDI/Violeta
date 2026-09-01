"""La biblioteca de Violeta: links, rutas, fragmentos y notas, con etiquetas.

Alfa guarda esas cosas por diez sitios distintos. La idea viene de su propia
Celestia bibliotecaria; aquí vive dentro de Violeta para que además pueda
consultarla ella misma cuando la necesite.

POR QUÉ EN SU PROPIO ARCHIVO Y NO EN memory.json
------------------------------------------------
memory.json se inyecta ENTERO en cada prompt. Doscientos recursos ahí dentro se
comerían el contexto sin dar nada a cambio: Violeta no necesita recordar de
memoria todos los links, necesita saber buscarlos.
"""
from __future__ import annotations

import json
import os
import unicodedata
import uuid
from datetime import datetime
from pathlib import Path

_POR_DEFECTO = Path(__file__).parent.parent / "data" / "biblioteca.json"

# Los tests lo sustituyen con patch.object; el centinela distingue
# "nadie lo ha tocado" de "lo han puesto a un valor".
_CENTINELA = object()
ARCHIVO = _CENTINELA

TIPOS = ("link", "nota", "codigo", "ruta", "api", "guia")


def _archivo() -> Path:
    if ARCHIVO is not _CENTINELA:
        return Path(ARCHIVO)
    base = os.environ.get("VIOLETA_DATA_DIR")
    return Path(base) / "biblioteca.json" if base else _POR_DEFECTO


def _leer() -> dict:
    try:
        return json.loads(_archivo().read_text(encoding="utf-8"))
    except Exception:
        return {"recursos": []}


def _escribir(datos: dict) -> None:
    f = _archivo()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")


def _plano(texto: str) -> str:
    """Minúsculas y sin acentos, para que buscar 'guia' encuentre 'guía'."""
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


def guardar(titulo: str, tipo: str = "nota", contenido: str = "",
            etiquetas=None, notas: str = "") -> dict:
    """Añade un recurso. Título y contenido son obligatorios: sin uno de los dos
    no es un recurso, es ruido que nadie va a encontrar después."""
    titulo = (titulo or "").strip()
    contenido = (contenido or "").strip()
    if not titulo:
        return {"success": False, "error": "Hace falta un título."}
    if not contenido:
        return {"success": False, "error": "Hace falta un contenido."}

    ahora = datetime.now().isoformat()
    recurso = {
        "id": uuid.uuid4().hex[:12],
        "titulo": titulo,
        # Un tipo inventado no puede costarnos el recurso: cae a nota.
        "tipo": tipo if tipo in TIPOS else "nota",
        "contenido": contenido,
        "etiquetas": _limpiar_etiquetas(etiquetas),
        "notas": (notas or "").strip(),
        "creado": ahora,
        "modificado": ahora,
    }
    datos = _leer()
    datos.setdefault("recursos", []).append(recurso)
    _escribir(datos)
    return {"success": True, "recurso": recurso}


def _ordenados(recursos: list) -> list:
    """Lo último tocado, primero: es lo que estás usando ahora."""
    return sorted(recursos, key=lambda r: r.get("modificado", ""), reverse=True)


def listar(etiqueta: str = "") -> dict:
    recursos = _leer().get("recursos", [])
    if etiqueta:
        e = etiqueta.strip().lower()
        recursos = [r for r in recursos if e in r.get("etiquetas", [])]
    return {"recursos": _ordenados(recursos), "total": len(recursos)}


def buscar(consulta: str = "") -> dict:
    """Busca en título, contenido, notas y etiquetas. Sin consulta, devuelve todo."""
    recursos = _leer().get("recursos", [])
    q = _plano(consulta).strip()
    if q:
        palabras = q.split()
        def encaja(r):
            heno = _plano(" ".join([
                r.get("titulo", ""), r.get("contenido", ""),
                r.get("notas", ""), " ".join(r.get("etiquetas", [])),
            ]))
            return all(p in heno for p in palabras)
        recursos = [r for r in recursos if encaja(r)]
    return {"recursos": _ordenados(recursos), "total": len(recursos),
            "consulta": consulta}


def obtener(rid: str):
    return next((r for r in _leer().get("recursos", []) if r.get("id") == rid), None)


def editar(rid: str, **cambios) -> dict:
    """Cambia solo los campos que le pasas. Sirve también para renombrar."""
    datos = _leer()
    for r in datos.get("recursos", []):
        if r.get("id") != rid:
            continue
        for campo in ("titulo", "contenido", "notas"):
            if campo in cambios and cambios[campo] is not None:
                r[campo] = str(cambios[campo]).strip()
        if cambios.get("tipo") in TIPOS:
            r["tipo"] = cambios["tipo"]
        if "etiquetas" in cambios and cambios["etiquetas"] is not None:
            r["etiquetas"] = _limpiar_etiquetas(cambios["etiquetas"])
        r["modificado"] = datetime.now().isoformat()
        _escribir(datos)
        return {"success": True, "recurso": r}
    return {"success": False, "error": f"No encuentro el recurso {rid}."}


def borrar(rid: str) -> dict:
    datos = _leer()
    antes = len(datos.get("recursos", []))
    datos["recursos"] = [r for r in datos.get("recursos", []) if r.get("id") != rid]
    if len(datos["recursos"]) == antes:
        return {"success": False, "error": f"No encuentro el recurso {rid}."}
    _escribir(datos)
    return {"success": True, "borrado": rid}


def etiquetas() -> list:
    """Etiquetas con su cuenta, de más usada a menos."""
    cuenta = {}
    for r in _leer().get("recursos", []):
        for e in r.get("etiquetas", []):
            cuenta[e] = cuenta.get(e, 0) + 1
    return sorted(cuenta.items(), key=lambda x: (-x[1], x[0]))
