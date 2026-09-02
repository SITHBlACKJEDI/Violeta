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


# El contrato gano el campo `respuesta` el 2026-09-01: `thinking` es la cabeza
# del modelo y no se enseña; `respuesta` es lo que lee Alfa. Un DONE que rellena
# `respuesta` no necesita una segunda llamada; uno que no, si.
DONE = ('{"thinking":"tarea completa","plan":"done",'
        '"respuesta":"Ya esta, no hacia falta ninguna herramienta.","steps":[]}')
DONE_SIN_RESPUESTA = '{"thinking":"tarea completa","plan":"done","steps":[]}'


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
        """Sin pasos y CON respuesta en el contrato: una sola llamada.

        La segunda llamada cuesta 10-20s con el modelo de agente. Si el modelo
        rellena `respuesta`, no hay nada que redactar.
        """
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
                         "No debe hacer llamada de cierre si ya hay respuesta")
        self.assertIn("no hacia falta", result["final_answer"])

    def test_si_el_modelo_no_rellena_respuesta_se_redacta(self):
        """Sin pasos y SIN respuesta: hay que preguntarle otra vez.

        Antes se devolvia `thinking` tal cual, y a Alfa le llego "El usuario
        quiere una respuesta rapida a una operacion matematica..." donde
        esperaba un 51. Vale mas una llamada extra que enseñarle la cabeza.
        """
        router = FakeRouterCierre([DONE_SIN_RESPUESTA, "51."])

        result = agent_mode.run_agent_loop(
            "cuanto es 17 por 3?", router, self.cwd, max_steps=3, auto_confirm=True)

        self.assertEqual(len(router.prompts), 2)
        self.assertNotIn("tarea completa", result["final_answer"])


if __name__ == '__main__':
    unittest.main()
