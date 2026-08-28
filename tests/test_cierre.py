"""Tests para N1: paso de cierre conversacional."""
import sys
import os
import unittest
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core import agent_mode


SANDBOX_TMP_PARENT = Path(__file__).parent.parent / "data" / ".test_tmp"
SANDBOX_TMP_PARENT.mkdir(parents=True, exist_ok=True)


DONE = '{"thinking":"tarea completa","plan":"done","steps":[]}'


class FakeRouterCierre:
    """Router falso que devuelve respuestas preprogramadas y registra llamadas."""

    def __init__(self, responses):
        self._responses = list(responses)
        self.prompts = []
        self.active_backend = MagicMock()
        self.active_backend.__class__.__name__ = "FakeBackend"
        self.active_model = "fake-model"

    def generate(self, prompt, system="", temperature=0.7, **kwargs):
        self.prompts.append(prompt)
        if self._responses:
            return {"success": True, "content": self._responses.pop(0)}
        return {"success": True, "content": "done"}


class TestCierreConversacional(unittest.TestCase):
    def setUp(self):
        self.workdir = Path(tempfile.mkdtemp(prefix="viotest_", dir=SANDBOX_TMP_PARENT))
        self.cwd = str(self.workdir)
        self._state_file = self.workdir / "agent_state.json"
        self._patcher = patch.object(agent_mode, "AGENT_STATE_FILE", self._state_file)
        self._patcher.start()

        # Aislar VIOLETA_DATA_DIR para que memory.py no toque data/ real
        self._original_data_dir = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = str(self.workdir)

    def tearDown(self):
        self._patcher.stop()
        if self._original_data_dir is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._original_data_dir
        shutil.rmtree(self.workdir, True)

    def test_cierre_contiene_contenido_leido(self):
        """Un loop que ejecuta fs_read debe producir una respuesta final con el contenido real."""
        # Crear archivo con contenido conocido
        test_file = self.workdir / "run.py"
        test_file.write_text("import uvicorn\n\ndef main():\n    uvicorn.run(app)\n", encoding="utf-8")

        # Respuestas del modelo: primero un plan con fs_read, luego "listo", luego el cierre
        path_str = str(test_file).replace('\\', '/')
        respuestas = [
            '{"thinking":"Voy a leer run.py","plan":"Leer archivo","steps":[{"action":"fs_read","args":{"path":"' + path_str + '"},"reason":"Leer el archivo"}]}',
            '{"thinking":"listo","plan":"done","steps":[]}',
            "Encontré que run.py contiene: import uvicorn y def main(). Es un archivo que ejecuta uvicorn.",
        ]
        router = FakeRouterCierre(respuestas)

        result = agent_mode.run_agent_loop(
            "lee run.py",
            router,
            self.cwd,
            max_steps=3,
            auto_confirm=True,
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "done")
        # La respuesta final debe contener el contenido real del archivo
        self.assertIn("uvicorn", result["final_answer"],
                       "La respuesta final debe mencionar 'uvicorn' del archivo real")

    def test_cierre_sin_pasos_no_llama_extra(self):
        """Un loop sin pasos ejecutados NO debe hacer la llamada de cierre."""
        # Solo devuelve "done" (sin steps)
        respuestas = [DONE]
        router = FakeRouterCierre(respuestas)

        result = agent_mode.run_agent_loop(
            "hola",
            router,
            self.cwd,
            max_steps=3,
            auto_confirm=True,
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "done")
        # Solo debe haber 1 llamada al modelo (la del plan), no 2
        self.assertEqual(len(router.prompts), 1,
                         "No debe hacer llamada de cierre si no ejecutó pasos")


if __name__ == '__main__':
    unittest.main()
