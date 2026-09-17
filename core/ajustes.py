# -*- coding: utf-8 -*-
"""Los ajustes del motor que el usuario puede tocar. Valores INICIALES, no límites.

Alfa, 17 de septiembre de 2026: «no quiero limitar el pensamiento y la
inteligencia del modelo, quiero que quede eso muy claro… ponemos valores
predeterminados con fines de construcción y pruebas, pero no significa que
sean valores fijos que no se puedan cambiar».

LO QUE PASÓ ANTES, Y POR QUÉ ESTE ARCHIVO EXISTE. El 16 de septiembre puse el
techo de razonamiento del chat en 500 tokens, como constante en `core/agent.py`,
para curar un cuelgue de nueve minutos. El ensayo de campo lo midió al día
siguiente: **la mediana de razonamiento era exactamente 500** —todos los turnos
tocaban el techo— y al tocarlo se le volvía a preguntar sin pensar. Alfa lo
notó antes que yo: «contesta muy básica». Un número que sólo se cambia
editando código es un límite, aunque se llame techo.

DOS PALANCAS, Y NO SON LA MISMA:

  · `presupuesto` — el `reasoning-budget` del SERVIDOR (preset de llama.cpp).
    Al agotarlo, el servidor inyecta un mensaje y cierra la etiqueta de pensar:
    el modelo **contesta con lo que ya razonó**. Es la palanca buena. Va por
    modelo, se escribe en el INI, y entra al reiniciar el motor.
  · `techo_chat` / `techo_agente` — el corte del CLIENTE: Violeta cierra el
    socket y repregunta sin pensar. Tira el razonamiento hecho. Se queda como
    red de seguridad —por si el servidor no corta, y para Ollama, que no tiene
    la bandera— pero **por encima** del presupuesto, donde no estorba.

`0` es «sin límite», en cualquiera de las tres. Es una elección legítima del
usuario y no un error: la interfaz lo explica y lo acepta.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ARCHIVO_NOMBRE = "ajustes.json"

# Sin límite, para quien corta: un techo que no se alcanza nunca.
SIN_LIMITE = 10 ** 7

_PREDETERMINADOS = {
    "presupuesto": 4096,
    "techo_chat": 6000,
    "techo_agente": 8000,
}

# Lo que la interfaz enseña al lado de cada número. Alfa: «que tenga
# instrucciones las configuraciones». Un ajuste sin explicación es un ajuste
# que nadie toca o que alguien rompe.
FICHAS = {
    "presupuesto": {
        "nombre": "Presupuesto de razonamiento (servidor)",
        "unidad": "tokens",
        "explica": (
            "Cuánto puede PENSAR el modelo antes de contestar. Al agotarlo, "
            "llama.cpp le dice que concluya y el modelo responde con lo que ya "
            "razonó: no se pierde nada. Más alto = respuestas más pensadas y más "
            "espera antes de la primera palabra (unos 25 tokens por segundo en "
            "esta máquina: 4.096 son como mucho 2,7 minutos). 0 = sin límite. "
            "Se aplica por modelo y entra al reiniciar el motor."),
        "reinicia_motor": True,
    },
    "techo_chat": {
        "nombre": "Red de seguridad del chat (cliente)",
        "unidad": "tokens",
        "explica": (
            "Si el servidor no corta —o con Ollama, que no tiene presupuesto—, "
            "Violeta corta ella misma al llegar aquí y vuelve a preguntar sin "
            "pensar. Eso TIRA el razonamiento hecho, así que conviene dejarlo "
            "por encima del presupuesto: es la última barrera, no la primera. "
            "0 = nunca corta."),
        "reinicia_motor": False,
    },
    "techo_agente": {
        "nombre": "Red de seguridad del modo agente (cliente)",
        "unidad": "tokens",
        "explica": (
            "Lo mismo que la del chat, para el modo agente. Resolver una tarea "
            "de verdad puede necesitar deliberar más, y ahí se ven pasos en el "
            "terminal en vez de una pantalla quieta: por eso es más alta. "
            "0 = nunca corta."),
        "reinicia_motor": False,
    },
}


def predeterminados() -> dict:
    return dict(_PREDETERMINADOS)


def _ruta() -> Path:
    base = os.environ.get("VIOLETA_DATA_DIR")
    raiz = Path(base) if base else Path(__file__).parent.parent / "data"
    return raiz / ARCHIVO_NOMBRE


def leer() -> dict:
    """Los ajustes en vigor. Un archivo roto o ausente da los predeterminados:
    Violeta no puede quedarse sin techos porque un JSON tenga una coma mal."""
    d = predeterminados()
    p = _ruta()
    if not p.is_file():
        return d
    try:
        guardado = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return d
    if not isinstance(guardado, dict):
        return d
    for k in d:
        v = guardado.get(k)
        if isinstance(v, int) and not isinstance(v, bool) and v >= 0:
            d[k] = v
    return d


def _valido(clave: str, valor) -> tuple[bool, str]:
    if clave not in _PREDETERMINADOS:
        return False, f"«{clave}» no es un ajuste que exista."
    if isinstance(valor, bool) or not isinstance(valor, int):
        try:
            valor = int(str(valor).strip())
        except (TypeError, ValueError):
            return False, f"«{clave}» tiene que ser un número entero de tokens (0 = sin límite)."
    if valor < 0:
        return False, f"«{clave}» no puede ser negativo. 0 es sin límite."
    return True, ""


def guardar(**cambios) -> dict:
    """Cambia los que vengan, deja los demás. Todo o nada: si uno no vale, no
    se escribe ninguno, para que el archivo nunca quede a medias."""
    if not cambios:
        return {"success": False, "error": "No hay nada que cambiar."}
    limpios = {}
    for k, v in cambios.items():
        ok, error = _valido(k, v)
        if not ok:
            return {"success": False, "error": error}
        limpios[k] = int(str(v).strip()) if not isinstance(v, int) else v

    actual = leer()
    actual.update(limpios)
    p = _ruta()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(actual, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        return {"success": False, "error": f"No pude guardar los ajustes: {e}"}

    reinicia = any(FICHAS[k].get("reinicia_motor") for k in limpios)
    return {"success": True, "ajustes": actual, "cambiados": sorted(limpios),
            "hay_que_reiniciar": reinicia}


def restablecer() -> dict:
    p = _ruta()
    try:
        if p.is_file():
            p.unlink()
    except OSError as e:
        return {"success": False, "error": f"No pude borrar {p.name}: {e}"}
    return {"success": True, "ajustes": predeterminados(), "hay_que_reiniciar": True}


def techo(clave: str) -> int:
    """El techo tal como lo consume quien corta: 0 pasa a ser «nunca»."""
    v = leer().get(clave, _PREDETERMINADOS.get(clave, 0))
    return SIN_LIMITE if v == 0 else int(v)
