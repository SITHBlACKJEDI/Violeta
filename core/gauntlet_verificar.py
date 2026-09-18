# -*- coding: utf-8 -*-
"""Verificar con evidencia, y guardar con git. Spec §5 (Evidencia), §6, §7.4.

PASS SÓLO CON EVIDENCIA. Es la regla de Korian para el crítico, puesta donde
no se puede saltar: `verificada` la pone esta función leyendo el código de
salida y los conteos de la suite, no el modelo diciendo que funciona.

pytest si está, unittest si no: el workspace es un proyecto ajeno y no le
imponemos herramientas; Violeta sólo tiene seis dependencias y pytest no es
una de ellas. Se detecta con `python -m pytest --version`.

El checkpoint es un commit en el git DEL WORKSPACE (nunca en el de Violeta).
Un Gauntlet que no tenía git lo gana al empezar: sin él no hay a dónde volver.
"""
from __future__ import annotations

import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from .gauntlet_fronteras import tests_tocados, toca_constitucion

_PYTEST_PASADOS = re.compile(r"(\d+) passed")
_PYTEST_FALLADOS = re.compile(r"(\d+) failed")
_PYTEST_ERRORES = re.compile(r"(\d+) error")
_UNIT_RAN = re.compile(r"Ran (\d+) tests?")
_UNIT_FALL = re.compile(r"failures=(\d+)")
_UNIT_ERR = re.compile(r"errors=(\d+)")

_HAY_PYTEST: bool | None = None


def _n(rx, texto):
    m = rx.search(texto or "")
    return int(m.group(1)) if m else 0


def parsear_pytest(texto: str) -> dict:
    return {"pasados": _n(_PYTEST_PASADOS, texto), "fallados": _n(_PYTEST_FALLADOS, texto),
            "errores": _n(_PYTEST_ERRORES, texto)}


def parsear_unittest(texto: str) -> dict:
    total = _n(_UNIT_RAN, texto)
    fall, err = _n(_UNIT_FALL, texto), _n(_UNIT_ERR, texto)
    return {"pasados": max(0, total - fall - err), "fallados": fall, "errores": err}


def _hay_pytest() -> bool:
    """Una vez por proceso: preguntar a Python si tiene pytest cuesta medio segundo."""
    global _HAY_PYTEST
    if _HAY_PYTEST is None:
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", "--version"],
                               capture_output=True, timeout=30)
            _HAY_PYTEST = r.returncode == 0
        except Exception:
            _HAY_PYTEST = False
    return _HAY_PYTEST


def _hay_tests(workspace: str) -> bool:
    base = Path(workspace)
    return any(base.rglob("test_*.py")) or any(base.rglob("*_test.py"))


def correr_suite(workspace: str, timeout: int = 300) -> dict:
    if not _hay_tests(workspace):
        return {"comando": "", "codigo_salida": 0, "pasados": 0, "fallados": 0,
                "errores": 0, "salida": "", "sin_tests": True}
    if _hay_pytest():
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
        parsear = parsear_pytest
    else:
        cmd = [sys.executable, "-m", "unittest", "discover", "-s", ".", "-p", "test*.py"]
        parsear = parsear_unittest
    try:
        r = subprocess.run(cmd, cwd=workspace, capture_output=True, timeout=timeout)
        salida = (r.stdout + r.stderr).decode("utf-8", "replace")
        codigo = r.returncode
    except subprocess.TimeoutExpired:
        salida, codigo = f"La suite no terminó en {timeout} s.", 124
    except Exception as e:
        salida, codigo = f"No pude correr la suite: {e}", 1
    return {"comando": " ".join(cmd), "codigo_salida": codigo, **parsear(salida),
            "salida": salida[-4000:]}


def humo(url: str, timeout: float = 5.0) -> dict:
    import requests
    try:
        return {"comando": f"GET {url}", "estado": requests.get(url, timeout=timeout).status_code}
    except Exception:
        return {"comando": f"GET {url}", "estado": 0}


def git(workspace: str, *args, timeout: int = 60) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=workspace, capture_output=True, timeout=timeout)


# Lo que el propio Gauntlet escribe mientras corre no entra en los checkpoints:
# registro.md cambia en cada anotación, evidencia/ en cada intento,
# agent_state.json en cada paso. Si git los viera, cada checkpoint arrastraría
# ruido y «cambios pendientes» no estaría vacío nunca. El manifiesto sí se
# versiona: es el contrato de la corrida y no cambia.
GITIGNORE = ("# escrito por Violeta: los metadatos del Gauntlet no son el trabajo\n"
             "registro.md\ninforme.md\ntareas.json\nagent_state.json\n"
             "evidencia/\ncheckpoints/\n__pycache__/\n*.pyc\n")


def asegurar_git(workspace: str) -> None:
    ws = Path(workspace)
    if not (ws / ".git").is_dir():
        git(workspace, "init", "-q")
        git(workspace, "config", "user.email", "violeta@local")
        git(workspace, "config", "user.name", "Violeta Gauntlet")
    ign = ws / ".gitignore"
    if not ign.is_file():
        ign.write_text(GITIGNORE, encoding="utf-8")
    if cambios_pendientes(workspace):
        git(workspace, "add", "-A")
        git(workspace, "commit", "-q", "-m", "Punto de partida del Gauntlet")


def archivos_versionados(workspace: str) -> set:
    r = git(workspace, "ls-files")
    return {l.strip().replace("\\", "/")
            for l in r.stdout.decode("utf-8", "replace").splitlines() if l.strip()}


def cambios_pendientes(workspace: str) -> list:
    """[(estado, ruta)] de `git status --porcelain`. `?` es un archivo nuevo sin versionar."""
    r = git(workspace, "status", "--porcelain", "--untracked-files=all")
    fuera = []
    for linea in r.stdout.decode("utf-8", "replace").splitlines():
        if len(linea) < 4:
            continue
        estado = linea[0] if linea[0] != " " else linea[1]
        ruta = linea[3:].strip().split(" -> ")[-1].strip('"').replace("\\", "/")
        fuera.append((estado, ruta))
    return fuera


def checkpoint(workspace: str, mensaje: str) -> str:
    if not cambios_pendientes(workspace):
        return ""
    git(workspace, "add", "-A")
    r = git(workspace, "commit", "-q", "-m", mensaje)
    if r.returncode != 0:
        return ""
    return git(workspace, "rev-parse", "--short", "HEAD").stdout.decode().strip()


def descartar_cambios(workspace: str) -> None:
    git(workspace, "checkout", "--", ".")
    git(workspace, "clean", "-fdq")


def evidencia(workspace: str, tarea_id: str, intento: int, humo_url: str = "",
              existentes_antes: set = None) -> dict:
    suite = correr_suite(workspace)
    cambios = cambios_pendientes(workspace)
    antes = set(existentes_antes) if existentes_antes is not None else archivos_versionados(workspace)
    tocados = tests_tocados(cambios, antes)
    constitucion = toca_constitucion(cambios)
    h = humo(humo_url) if humo_url else None
    diff_num = git(workspace, "diff", "--numstat").stdout.decode("utf-8", "replace")
    mas = menos = 0
    for l in diff_num.splitlines():
        partes = l.split("\t")
        if len(partes) >= 2 and partes[0].isdigit() and partes[1].isdigit():
            mas += int(partes[0])
            menos += int(partes[1])
    ok = (suite["codigo_salida"] == 0 and suite["fallados"] == 0 and suite["errores"] == 0
          and not tocados and not constitucion and (h is None or h["estado"] == 200))
    return {
        "tarea": tarea_id, "intento": intento,
        "comando": suite["comando"], "codigo_salida": suite["codigo_salida"],
        "pasados": suite["pasados"], "fallados": suite["fallados"], "errores": suite["errores"],
        "sin_tests": bool(suite.get("sin_tests")),
        "humo": h,
        "diff": {"archivos": len(cambios), "lineas_mas": mas, "lineas_menos": menos,
                 "toca_tests_existentes": tocados, "toca_constitucion": constitucion},
        "salida": suite["salida"],
        "pass_": ok,
        "cuando": datetime.now().isoformat(timespec="seconds"),
    }
