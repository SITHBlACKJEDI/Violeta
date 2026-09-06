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


def _alias(datos: dict) -> str:
    """El nombre con el que ese motor publica su modelo (`--alias`).

    Es una ETIQUETA, no una ruta: se puede enseñar. Hace falta porque un motor
    apagado no puede decir que modelo sirve, y sin este nombre el modelo de
    llama.cpp desaparecia del selector cada vez que el servidor no estaba
    levantado. Alfa elegia Qwen3.6-35B-A3B, se apagaba llama-server, y la
    aplicacion se pasaba sola a otro modelo sin decirselo.
    """
    args = list(datos.get("args") or [])
    if "--alias" in args:
        i = args.index("--alias")
        if i + 1 < len(args):
            return str(args[i + 1])
    return ""


def listar() -> dict:
    """Motores declarados, sin exponer rutas."""
    return {
        clave: {**{k: v for k, v in datos.items() if k in CAMPOS_PUBLICOS},
                "alias": _alias(datos)}
        for clave, datos in _config().items()
    }


def contexto_declarado(alias: str) -> int:
    """La ventana con la que se va a arrancar ese motor (`-c`).

    En llama.cpp el contexto NO se pide por peticion como en Ollama: se fija
    al lanzar el servidor. O sea que aqui no hay nada que medir ni negociar,
    solo que leer — y leerlo es la unica forma de que el contador de Violeta
    diga la verdad mientras el motor esta apagado.
    """
    for datos in _config().values():
        if _alias(datos) != alias:
            continue
        args = list(datos.get("args") or [])
        for bandera in ("-c", "--ctx-size"):
            if bandera in args:
                i = args.index(bandera)
                if i + 1 < len(args):
                    try:
                        return int(args[i + 1])
                    except ValueError:
                        return 0
    return 0


def modelos_declarados() -> dict:
    """{alias del modelo: clave del motor} de todo lo declarado.

    Lo que se puede ELEGIR aunque ahora mismo no este encendido. Elegirlo y
    arrancarlo son dos cosas distintas: la primera es del usuario, la segunda
    la hace `arrancar(clave)`.
    """
    return {a: clave for clave, datos in _config().items()
            if (a := _alias(datos))}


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


def _pid_en_puerto(puerto: int) -> int | None:
    """Quién escucha en ese puerto. `netstat` está en todo Windows; psutil no."""
    try:
        salida = subprocess.run(
            ["netstat", "-ano", "-p", "TCP"], capture_output=True, text=True,
            timeout=10, creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0),
        ).stdout
    except Exception:
        return None
    for linea in salida.splitlines():
        partes = linea.split()
        if len(partes) >= 5 and partes[3].upper() == "LISTENING":
            direccion = partes[1]
            if direccion.rsplit(":", 1)[-1] == str(puerto):
                try:
                    return int(partes[4])
                except ValueError:
                    return None
    return None


def _pid_por_imagen(imagen: str) -> int | None:
    """Un proceso suyo que ya no escucha en ningun puerto: el zombi."""
    if not imagen:
        return None
    try:
        salida = subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {imagen}", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=10,
            creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0),
        ).stdout.strip()
    except Exception:
        return None
    for linea in salida.splitlines():
        partes = [p.strip('"') for p in linea.split('","')]
        if len(partes) >= 2 and partes[0].lower() == imagen.lower():
            try:
                return int(partes[1])
            except ValueError:
                continue
    return None


def _matar(pid: int, nombre: str, clave: str, motor: dict,
           zombi: bool = False) -> dict:
    """Mata el proceso y COMPRUEBA que se ha muerto."""
    esperado = Path(motor.get("ejecutable", "")).name.lower()
    imagen = _imagen_de(pid).lower()
    if esperado and imagen and imagen != esperado:
        return {"success": False,
                "error": f"El PID {pid} es '{imagen}', no '{esperado}'. No lo toco."}
    try:
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/F", "/T"] if os.name == "nt"
            else ["kill", "-9", str(pid)],
            capture_output=True, timeout=15,
            creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0),
        )
    except Exception as e:
        return {"success": False, "error": f"No pude pararlo: {e}"}

    # Su puerto acaba de cerrarse: lo que la sonda recuerde ya no vale.
    from core.red import olvidar
    olvidar()

    # Soltar 16 GB no es instantáneo. Se comprueba, no se supone.
    import time
    for _ in range(10):
        time.sleep(0.4)
        if _imagen_de(pid) == "":
            return {"success": True, "ya_estaba": False, "clave": clave,
                    "pid": pid, "zombi": zombi,
                    "mensaje": f"{nombre} parado{' (estaba colgado)' if zombi else ''}."}
    return {"success": False,
            "error": f"Mandé parar {nombre} (PID {pid}) y sigue vivo."}


def _imagen_de(pid: int) -> str:
    """El nombre del ejecutable de un PID, para no matar a quien no es."""
    try:
        salida = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            capture_output=True, text=True, timeout=10,
            creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0),
        ).stdout.strip()
    except Exception:
        return ""
    return salida.split(",")[0].strip('"') if "," in salida else ""


def parar(clave: str) -> dict:
    """Para un motor declarado y libera su memoria.

    Alfa pulsó "Liberar RAM" el 2026-09-02 y el modelo seguía ocupando 16,6 GB:
    `reposo` descargaba los modelos de Ollama pero llama-server es un PROCESO
    APARTE que nadie tocaba. Violeta hasta informaba de que quedaban 3,8 GB
    libres — detectaba el problema y no actuaba sobre él.

    Este build de llama.cpp no tiene endpoint para dormirse (`/sleep` da 404,
    la acción de slots da 501), así que la única forma de devolver la memoria
    es parar el proceso. Se vuelve a levantar con `arrancar(clave)`.

    SE IDENTIFICA POR PUERTO, NO POR NOMBRE. Matar todo lo que se llame
    `llama-server.exe` mataría también el que Alfa tenga abierto para otra
    cosa. El puerto lo declara el config, es de este motor, y además se
    comprueba que el ejecutable del PID sea el declarado antes de tocarlo.
    """
    motor = _config().get(clave)
    if not motor:
        return {"success": False, "error": f"Motor desconocido: {clave}"}

    nombre = motor.get("nombre", clave)
    puerto = motor.get("puerto")
    pid = _pid_en_puerto(puerto) if puerto else None

    # NO se pregunta "¿responde?" para decidir si hay que pararlo. Se pregunta
    # si hay un PROCESO. El 2026-09-03 habia un llama-server zombi: colgado,
    # sin contestar a /v1/models, y ocupando 7.430 de los 8.188 MiB de la GPU.
    # `parar()` miraba solo si respondia, decia "no estaba en marcha" y lo
    # dejaba ahi comiendose la tarjeta mientras Ollama peleaba por lo que
    # quedaba. Un proceso colgado es justo el que MAS hay que matar.
    if not pid:
        if _responde(motor.get("salud", "")):
            return {"success": False,
                    "error": f"{nombre} responde pero no encuentro quién escucha "
                             f"en el puerto {puerto}. No paro nada a ciegas."}
        # Ni proceso en el puerto ni respuesta: puede seguir habiendo un
        # proceso suyo sin puerto (murio a medias). Se busca por ejecutable.
        pid = _pid_por_imagen(Path(motor.get("ejecutable", "")).name)
        if not pid:
            return {"success": True, "ya_estaba": True, "clave": clave,
                    "mensaje": f"{nombre} no estaba en marcha."}
        return _matar(pid, nombre, clave, motor, zombi=True)

    # Doble comprobación: el puerto dice quién es, el ejecutable lo confirma.
    esperado = Path(motor.get("ejecutable", "")).name.lower()
    imagen = _imagen_de(pid).lower()
    if esperado and imagen and imagen != esperado:
        return {"success": False,
                "error": f"En el puerto {puerto} hay '{imagen}', no "
                         f"'{esperado}'. No lo toco."}

    return _matar(pid, nombre, clave, motor)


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

    from core.red import olvidar
    olvidar()

    return {
        "success": True, "ya_estaba": False, "clave": clave,
        "mensaje": f"Arrancando {motor.get('nombre', clave)}…",
        "aviso": motor.get("aviso", ""),
        "salud": motor.get("salud", ""),
    }
