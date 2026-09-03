"""Los avisos que Violeta le pone a Alfa.

La franja de encima del promptiador es el sitio más visible de la aplicación.
Empezó con un solo aviso —el de la memoria— cableado a mano, y Alfa lo dijo
claro: ahí van a hacer falta muchos, de la aplicación y **de la propia
Violeta**, y todos se tienen que poder cerrar.

Así que no es un letrero: es un buzón.

    de la aplicación   "los dos modelos no caben en la RAM"
    de Violeta         "he terminado lo que me pediste hace veinte minutos"
    de trading         "el XAU/USD tocó tu nivel" (lo que quiere Alfa después)

CADA AVISO TIENE SU IDENTIDAD. Cerrar uno lo calla a él y solo a él. La
primera versión guardaba el texto exacto para saber cuál estaba callado, y
como el texto llevaba dentro los GB libres —que cambian cada poco— el aviso
reaparecía con otro número a los veinte segundos. Alfa daba a la X, se iba, y
volvía: parecía que el botón no servía.

LOS QUE CADUCAN SE VAN SOLOS. Un aviso de "no caben los modelos" deja de ser
verdad cuando caben, y un letrero que no se entera de que el problema se acabó
es peor que no ponerlo.
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

_POR_DEFECTO = Path(__file__).parent.parent / "data" / "avisos.json"

TIPOS = ("info", "aviso", "alerta", "violeta")
TOPE = 12          # más de una docena en pantalla no se lee: se ignora
TOPE_TEXTO = 400


def _ruta() -> Path:
    base = os.environ.get("VIOLETA_DATA_DIR")
    return Path(base) / "avisos.json" if base else _POR_DEFECTO


def _leer() -> dict:
    try:
        return json.loads(_ruta().read_text(encoding="utf-8"))
    except Exception:
        return {"avisos": [], "callados": []}


def _guardar(d: dict) -> None:
    ruta = _ruta()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def poner(texto: str, tipo: str = "violeta", ident: str = "",
          titulo: str = "", origen: str = "Violeta") -> dict:
    """Cuelga un aviso. Si el `ident` ya existe, lo actualiza en su sitio.

    El `ident` importa: es lo que permite que un aviso que se repite —"no
    caben los modelos"— no se apile doce veces, y que cerrarlo lo calle a él.
    """
    texto = (texto or "").strip()
    if not texto:
        return {"success": False, "error": "Un aviso sin texto no avisa de nada."}
    if len(texto) > TOPE_TEXTO:
        return {"success": False,
                "error": (f"Son {len(texto)} caracteres y el tope son {TOPE_TEXTO}: "
                          f"un aviso se lee de un vistazo. Si es largo, dilo en "
                          f"el chat.")}
    if tipo not in TIPOS:
        tipo = "violeta"

    d = _leer()
    ident = ident or f"{tipo}-{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
    aviso = {"id": ident, "tipo": tipo, "texto": texto, "titulo": titulo.strip(),
             "origen": origen, "cuando": datetime.now().isoformat(timespec="seconds")}

    otros = [a for a in d.get("avisos", []) if a.get("id") != ident]
    d["avisos"] = (otros + [aviso])[-TOPE:]
    # Volver a ponerlo lo desacalla: si Violeta lo repite es que sigue
    # importando, o que la situación cambió.
    d["callados"] = [c for c in d.get("callados", []) if c != ident]
    _guardar(d)
    return {"success": True, "aviso": aviso}


def callar(ident: str) -> dict:
    """La X. Calla ESE aviso, por su identidad, no por lo que dice."""
    d = _leer()
    d["avisos"] = [a for a in d.get("avisos", []) if a.get("id") != ident]
    if ident not in d.get("callados", []):
        d.setdefault("callados", []).append(ident)
    d["callados"] = d["callados"][-60:]
    _guardar(d)
    return {"success": True, "id": ident}


def quitar_todos() -> dict:
    _guardar({"avisos": [], "callados": _leer().get("callados", [])})
    return {"success": True}


def listar() -> list[dict]:
    """Lo que hay colgado ahora, sin lo callado, más lo que la app calcula.

    Los de la aplicación no se guardan en disco: se calculan cada vez, porque
    dependen de cómo esté la máquina AHORA. Un aviso de memoria guardado sería
    un aviso caducado esperando a mentir.
    """
    d = _leer()
    callados = set(d.get("callados", []))
    avisos = [a for a in d.get("avisos", []) if a.get("id") not in callados]

    # El de los dos modelos que no caben. Se recalcula, y desaparece solo
    # cuando deja de aplicar.
    try:
        from .cerebro import diagnostico
        mem = diagnostico()
        if not mem.get("caben") and "memoria-modelos" not in callados:
            avisos.append({
                "id": "memoria-modelos", "tipo": "aviso", "origen": "Violeta",
                "titulo": "Los dos modelos no caben",
                "texto": (mem.get("motivo", "") + " " + mem.get("consejo", "")).strip(),
                "cuando": datetime.now().isoformat(timespec="seconds"),
            })
    except Exception:
        pass
    return avisos


def resumen() -> dict:
    a = listar()
    return {"avisos": a, "total": len(a),
            "por_tipo": {t: sum(1 for x in a if x["tipo"] == t) for t in TIPOS}}
