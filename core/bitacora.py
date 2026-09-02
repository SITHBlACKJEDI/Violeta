"""Bitácora de fallos — lo que sale mal, aunque nadie lo pida.

Es lo contrario de la memoria. La memoria guarda lo que Alfa quiere recordar;
esto guarda lo que se rompió, con su causa y su fecha, sin que haya que pedirlo.

El 2026-09-01 todos los fallos del día se descubrieron porque Alfa los vio y
los contó: la respuesta cortada a media palabra, el archivo que nunca se
escribió, el chat hablando en secreto con el modelo del agente. Ninguno dejó
rastro. Sin rastro, el único detector de fallos que tiene Violeta es él.

Y es la base de la Fase 7 del ROADMAP: para arreglarse sola, primero tiene que
saber qué se le rompe.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

_POR_DEFECTO = Path(__file__).parent.parent / "data" / "bitacora.json"

# Los tests lo sustituyen con patch.object; el centinela distingue
# "nadie lo ha tocado" de "lo han puesto a un valor".
_CENTINELA = object()
ARCHIVO = _CENTINELA

# Cuántos fallos distintos se guardan. Un fallo en bucle podría escribir miles
# de líneas y llenarle el disco a Alfa.
TOPE = 200


def _archivo() -> Path:
    if ARCHIVO is not _CENTINELA:
        return Path(ARCHIVO)
    base = os.environ.get("VIOLETA_DATA_DIR")
    return Path(base) / "bitacora.json" if base else _POR_DEFECTO


def _leer_todo() -> list:
    try:
        return json.loads(_archivo().read_text(encoding="utf-8")).get("fallos", [])
    except Exception:
        return []


def _escribir(fallos: list) -> None:
    f = _archivo()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"fallos": fallos[-TOPE:]}, ensure_ascii=False, indent=2),
                 encoding="utf-8")


def anotar(que: str, causa: str = "", donde: str = "") -> dict:
    """Deja constancia de un fallo. Nunca lanza: una bitacora rota no puede
    tumbar aquello que estaba intentando registrar."""
    que = (que or "").strip()
    if not que:
        return {"success": False}
    try:
        fallos = _leer_todo()
        causa = (causa or "").strip()
        # Si es el mismo fallo que el anterior, se cuenta en vez de repetirse.
        # Un bucle interesa saberlo, no leerlo cien veces.
        if fallos and fallos[-1].get("que") == que and fallos[-1].get("causa") == causa:
            fallos[-1]["veces"] = fallos[-1].get("veces", 1) + 1
            fallos[-1]["cuando"] = datetime.now().isoformat()
        else:
            fallos.append({
                "que": que,
                "causa": causa,
                "donde": (donde or "").strip(),
                "cuando": datetime.now().isoformat(),
                "veces": 1,
            })
        _escribir(fallos)
        return {"success": True}
    except Exception:
        return {"success": False}


def leer(limite: int = 20, donde: str = "") -> list:
    """Lo más reciente primero, que es como se mira una bitácora."""
    fallos = _leer_todo()
    if donde:
        fallos = [f for f in fallos if f.get("donde") == donde]
    return list(reversed(fallos))[:limite]


def resumen() -> dict:
    fallos = _leer_todo()
    ultimo = fallos[-1] if fallos else None
    sitios = {}
    for f in fallos:
        sitio = f.get("donde") or "sin sitio"
        sitios[sitio] = sitios.get(sitio, 0) + f.get("veces", 1)
    return {
        "total": len(fallos),
        "ultimo": ultimo,
        "por_sitio": sorted(sitios.items(), key=lambda x: -x[1]),
    }


def limpiar() -> dict:
    cuantos = len(_leer_todo())
    _escribir([])
    return {"success": True, "borrados": cuantos}
