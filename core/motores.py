"""Arranque de los motores pesados que Violeta necesita.

Ollama sobrevive porque es un proceso del sistema. llama.cpp no: muere con el
reinicio y alguien tiene que resucitarlo a mano. Eso obliga a Alfa a abrir otra
aplicación de IA para poder usar la suya, que es lo contrario de lo que quiere.

REGLA DE SEGURIDAD QUE DA FORMA A TODO ESTE MÓDULO
--------------------------------------------------
Las funciones públicas reciben una CLAVE, nunca una ruta ni unos argumentos.
La ruta y los argumentos viven en data/motores.json, en disco, bajo el control
de Alfa. Si aceptáramos una ruta por HTTP tendríamos un ejecutor de procesos
arbitrarios escuchando en localhost, y el sandbox de filesystem.py dejaría de
significar nada: cualquiera podría lanzar cmd.exe y saltárselo entero.

Por eso `listar()` tampoco devuelve el ejecutable. La UI necesita saber qué
motores hay y cómo se llaman, no dónde vive el binario.
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import requests

ARCHIVO_MOTORES = Path(__file__).parent.parent / "data" / "motores.json"

# Lo que la UI puede ver de un motor. El ejecutable y los args NO están aquí.
CAMPOS_PUBLICOS = ("nombre", "puerto", "aviso", "salud")


def _config() -> dict:
    try:
        return json.loads(Path(ARCHIVO_MOTORES).read_text(encoding="utf-8"))
    except Exception:
        return {}


def listar() -> dict:
    """Motores declarados, sin exponer rutas."""
    return {
        clave: {k: v for k, v in datos.items() if k in CAMPOS_PUBLICOS}
        for clave, datos in _config().items()
    }


def _responde(url: str, timeout: float = 2.5) -> bool:
    try:
        return requests.get(url, timeout=timeout).status_code < 500
    except Exception:
        return False


def estado(clave: str) -> dict:
    motor = _config().get(clave)
    if not motor:
        return {"clave": clave, "vivo": False, "error": f"Motor desconocido: {clave}"}
    return {
        "clave": clave,
        "nombre": motor.get("nombre", clave),
        "vivo": _responde(motor.get("salud", "")),
        "puerto": motor.get("puerto"),
        "aviso": motor.get("aviso", ""),
    }


def _lanzar(ejecutable: str, args: list) -> None:
    """Lanza el proceso desligado, para que sobreviva al reinicio del servidor."""
    banderas = 0
    if os.name == "nt":
        # Sin ventana, y en su propio grupo: si Violeta se reinicia, el modelo
        # de 20 GB no se cae con ella.
        banderas = subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS
    subprocess.Popen(
        [ejecutable, *args],
        cwd=str(Path(ejecutable).parent),
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=banderas,
    )


def arrancar(clave: str) -> dict:
    """Levanta un motor declarado, si no está ya vivo.

    `clave` es siempre una clave del config. Jamás una ruta: ver la cabecera.
    """
    motor = _config().get(clave)
    if not motor:
        return {"success": False, "error": f"Motor desconocido: {clave}"}

    if _responde(motor.get("salud", "")):
        return {"success": True, "ya_estaba": True, "clave": clave,
                "mensaje": f"{motor.get('nombre', clave)} ya estaba en marcha."}

    ejecutable = motor.get("ejecutable", "")
    if not Path(ejecutable).is_file():
        return {"success": False,
                "error": f"No encuentro el ejecutable de {motor.get('nombre', clave)}. "
                         f"Revisa data/motores.json."}

    try:
        _lanzar(ejecutable, list(motor.get("args", [])))
    except Exception as e:
        return {"success": False, "error": f"No pude lanzarlo: {e}"}

    return {
        "success": True, "ya_estaba": False, "clave": clave,
        "mensaje": f"Arrancando {motor.get('nombre', clave)}…",
        "aviso": motor.get("aviso", ""),
        "salud": motor.get("salud", ""),
    }
