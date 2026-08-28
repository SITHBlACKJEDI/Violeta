"""Base de tests aislada — redirige todo el almacenamiento a un directorio temporal.

Cada test crea un VIOLETA_DATA_DIR temporal, y lo borra al terminar.
NUNCA toca data/memory.json ni data/sessions/ de producción.

Patrón copiado de test_agent_mode.py (AGENT_STATE_FILE patching).
"""
import os
import shutil
import tempfile
import unittest
from pathlib import Path


class VioletaTestCase(unittest.TestCase):
    """TestCase que aísla el almacenamiento de Violeta en un directorio temporal.

    En setUp:
      - Crea un directorio temporal
      - Setea VIOLETA_DATA_DIR apuntando a él
      - Crea subdirectorios y archivos base que Violeta espera

    En tearDown:
      - Restaura VIOLETA_DATA_DIR a su valor original
      - Borra el directorio temporal
    """

    def setUp(self):
        self._original_data_dir = os.environ.get("VIOLETA_DATA_DIR")
        self._tmpdir = Path(tempfile.mkdtemp(prefix="violeta_test_"))
        os.environ["VIOLETA_DATA_DIR"] = str(self._tmpdir)

        # Crear la estructura mínima que Violeta espera
        (self._tmpdir / "sessions").mkdir(parents=True, exist_ok=True)
        (self._tmpdir / "memory.json").write_text(
            '{"identity":{"name":"Violeta","project":"Escarlatia","needs_name":true},'
            '"users":{},"current_user":null,"episodes":[],"projects":[],"learning":[],'
            '"preferences":[],"facts":[],"skills":[],"daily_log":[],"personality_evolution":[]}',
            encoding="utf-8",
        )
        (self._tmpdir / "agent_state.json").write_text(
            '{"cwd":"C:/AI/ESCARLATIA","history":[],"agent_memory":{'
            '"files_read":[],"files_edited":[],"decisions":[],"open_tasks":[]}}',
            encoding="utf-8",
        )

    def tearDown(self):
        # Restaurar env var
        if self._original_data_dir is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._original_data_dir

        # Borrar directorio temporal
        shutil.rmtree(self._tmpdir, ignore_errors=True)
