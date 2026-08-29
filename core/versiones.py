"""Historial de versiones para poder deshacer.

Antes de que Violeta pise un archivo, guardamos cómo estaba. Sin esto, un solo
error malo cuesta el proyecto — y es el prerequisito real de la
autoprogramación: no la posponemos por falta de tests, la posponemos por falta
de rollback.

Se engancha en core/filesystem.py, que es el único sitio por donde pasan todas
las escrituras. Así también protege lo que se escribe desde la API o desde el
panel, no solo lo que hace el modelo.

Cada versión es un JSON en data/code_versions/, nombrado por instante, de modo
que ordenar por nombre es ordenar por tiempo. Deshacer consume la última.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

_DIR_POR_DEFECTO = Path(__file__).parent.parent / "data" / "code_versions"


def _dir_versiones() -> Path:
    """Respeta VIOLETA_DATA_DIR para que los tests no toquen datos reales."""
    if DIR_VERSIONES is not _CENTINELA:
        return Path(DIR_VERSIONES)
    base = os.environ.get("VIOLETA_DATA_DIR")
    return Path(base) / "code_versions" if base else _DIR_POR_DEFECTO


# Los tests lo sustituyen con patch.object. El centinela distingue
# "nadie lo ha tocado" de "lo han puesto a un valor".
_CENTINELA = object()
DIR_VERSIONES = _CENTINELA

# Un archivo enorme no merece guardarse entero en cada escritura.
MAX_BYTES = 2_000_000


def guardar_version(path_str: str, accion: str) -> None:
    """Guarda cómo está el archivo AHORA, antes de que alguien lo pise.

    Nunca lanza: si el historial falla, la escritura debe seguir adelante.
    Perder el undo es malo; perder el trabajo del usuario es peor.
    """
    try:
        destino = _dir_versiones()
        destino.mkdir(parents=True, exist_ok=True)
        p = Path(path_str)

        existia = p.is_file()
        contenido = None
        if existia:
            if p.stat().st_size > MAX_BYTES:
                return  # demasiado grande: mejor no guardar que llenar el disco
            try:
                contenido = p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                return  # binario o ilegible: no sabemos restaurarlo bien

        marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        (destino / f"{marca}.json").write_text(json.dumps({
            "path": str(p),
            "accion": accion,                 # escribir | editar | borrar
            "existia": existia,
            "contenido_anterior": contenido,
            "timestamp": datetime.now().isoformat(),
            "humano": _describir(p.name, accion, existia),
        }, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception:
        pass


def _describir(nombre: str, accion: str, existia: bool) -> str:
    if accion == "borrar":
        return f"borró {nombre}"
    if accion == "editar":
        return f"editó {nombre}"
    return f"{'sobrescribió' if existia else 'creó'} {nombre}"


def listar_versiones(limite: int = 20) -> list:
    """Historial, lo más reciente primero."""
    destino = _dir_versiones()
    if not destino.exists():
        return []
    salida = []
    for f in sorted(destino.glob("*.json"), reverse=True)[:limite]:
        try:
            v = json.loads(f.read_text(encoding="utf-8"))
            v["_archivo"] = f.name
            salida.append(v)
        except Exception:
            continue
    return salida


def deshacer_ultimo() -> dict:
    """Devuelve el último archivo tocado a como estaba, y consume esa versión."""
    versiones = listar_versiones(limite=1)
    if not versiones:
        return {"success": False, "error": "No hay nada que deshacer."}

    v = versiones[0]
    p = Path(v["path"])
    try:
        if v["existia"]:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(v["contenido_anterior"] or "", encoding="utf-8")
            hecho = f"Restaurado {p.name} a como estaba antes."
        else:
            # No existía: deshacer su creación es borrarlo.
            if p.is_file():
                p.unlink()
            hecho = f"Borrado {p.name}, que no existía antes."

        (_dir_versiones() / v["_archivo"]).unlink(missing_ok=True)
        return {"success": True, "mensaje": hecho, "path": str(p),
                "accion_deshecha": v["accion"]}
    except Exception as e:
        return {"success": False, "error": f"No se pudo deshacer: {e}"}
