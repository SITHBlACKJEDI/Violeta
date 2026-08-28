"""Aislamiento GLOBAL de la suite de tests.

Este archivo se ejecuta ANTES que cualquier módulo de test, porque unittest
importa el paquete `tests` antes de descubrir nada dentro. Aprovechamos eso
para redirigir TODO el almacenamiento de Violeta a un directorio temporal.

Por qué aquí y no en cada test:
  server.py crea `agent = VioletaAgent()` al importarse, así que cualquier test
  que importe server congela la ruta de datos que estuviera activa en ese
  momento. La única forma segura de garantizar que la suite nunca escribe en
  data/ es fijar la variable ANTES de que se importe nada.

Regla dura: los tests JAMÁS tocan data/memory.json, data/sessions/ ni
data/agent_state.json de producción. Un test que ensucia los datos de Alfa es
peor que un test que no existe.
"""
import atexit
import json
import os
import shutil
import tempfile
from pathlib import Path

_RAIZ_TMP = Path(tempfile.mkdtemp(prefix="violeta_suite_"))

# Estructura mínima que Violeta espera encontrar.
(_RAIZ_TMP / "sessions").mkdir(parents=True, exist_ok=True)
(_RAIZ_TMP / "memory.json").write_text(json.dumps({
    "identity": {"name": "Violeta", "project": "Escarlatia", "needs_name": True},
    "users": {}, "current_user": None, "episodes": [], "projects": [],
    "learning": [], "preferences": [], "facts": [], "skills": [],
    "daily_log": [], "personality_evolution": [],
}, ensure_ascii=False), encoding="utf-8")
(_RAIZ_TMP / "agent_state.json").write_text(json.dumps({
    "cwd": "C:/AI/ESCARLATIA", "history": [],
    "agent_memory": {"files_read": [], "files_edited": [], "decisions": [],
                     "open_tasks": [], "discovered_bugs": []},
}, ensure_ascii=False), encoding="utf-8")

os.environ["VIOLETA_DATA_DIR"] = str(_RAIZ_TMP)

atexit.register(lambda: shutil.rmtree(_RAIZ_TMP, ignore_errors=True))
