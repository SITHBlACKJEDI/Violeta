"""Tests del loop de agente — confirmación, pausa y reanudación.

Estos tests existen por un bug real: durante 13 ejecuciones el modo agente fue
de solo lectura y nadie se enteró, porque un rechazo por falta de confirmación
se le presentaba al modelo como "[ERROR] error desconocido".

Se ejecutan sin Ollama: el router se inyecta como doble.
Ejecutar con:  python -m unittest discover tests -v
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import agent_mode
from core.agent_mode import (
    append_history_entry, load_agent_state, result_for_model, run_agent_loop,
    save_agent_state,
)


# C:/AI es una raíz del sandbox, así que los temporales van bajo el proyecto.
SANDBOX_TMP_PARENT = Path(__file__).parent.parent


def plan_json(action, args, thinking="paso", plan="plan"):
    return json.dumps({
        "thinking": thinking,
        "plan": plan,
        "steps": [{"action": action, "args": args, "reason": "porque sí"}],
    })


DONE = json.dumps({"thinking": "terminé", "plan": "nada más", "steps": []})


class FakeRouter:
    """Doble del ModelRouter: devuelve respuestas preprogramadas en orden."""

    def __init__(self, responses):
        self._responses = list(responses)
        self.prompts_received = []
        self.active_backend = None
        self.active_model = "fake-model"

    def generate(self, prompt, system="", temperature=0.7, **kwargs):
        self.prompts_received.append({"user": prompt, "system": system})
        content = self._responses.pop(0) if self._responses else DONE
        return {"success": True, "content": content}


class AgentLoopTestCase(unittest.TestCase):
    """Aísla el estado del agente y da un cwd temporal dentro del sandbox."""

    def setUp(self):
        self.workdir = Path(tempfile.mkdtemp(prefix="viotest_", dir=SANDBOX_TMP_PARENT))
        self.cwd = str(self.workdir)

        self._state_file = self.workdir / "agent_state.json"
        patcher = patch.object(agent_mode, "AGENT_STATE_FILE", self._state_file)
        patcher.start()
        self.addCleanup(patcher.stop)

        # Aislar VIOLETA_DATA_DIR para que memory.py no toque data/ real
        self._original_data_dir = os.environ.get("VIOLETA_DATA_DIR")
        os.environ["VIOLETA_DATA_DIR"] = str(self.workdir)
        self.addCleanup(self._restore_data_dir)

        self.addCleanup(shutil.rmtree, self.workdir, True)

    def _restore_data_dir(self):
        if self._original_data_dir is None:
            os.environ.pop("VIOLETA_DATA_DIR", None)
        else:
            os.environ["VIOLETA_DATA_DIR"] = self._original_data_dir


class TestRejectionIsExplainedToTheModel(AgentLoopTestCase):

    def test_rejected_step_tells_the_model_it_needs_confirmation(self):
        rejection = {
            "success": False,
            "needs_confirm": True,
            "action": "fs_write",
            "args": {"path": "hola.py"},
            "reason": "crear el archivo",
        }

        message = result_for_model("fs_write", rejection)

        self.assertNotIn("desconocido", message.lower())
        self.assertIn("confirm", message.lower())


class TestLoopPausesForConfirmation(AgentLoopTestCase):

    def test_loop_pauses_and_reports_the_pending_step(self):
        router = FakeRouter([plan_json("fs_write", {
            "path": str(self.workdir / "hola.py"),
            "content": "print('hola')\n",
        })])

        result = run_agent_loop("crea hola.py", router, self.cwd, max_steps=5)

        self.assertEqual(result["status"], "needs_confirm")
        self.assertEqual(result["pending_step"]["action"], "fs_write")
        self.assertFalse((self.workdir / "hola.py").exists())

    def test_read_only_steps_run_without_asking(self):
        router = FakeRouter([plan_json("fs_list", {"path": self.cwd}), DONE])

        result = run_agent_loop("lista el directorio", router, self.cwd, max_steps=5)

        self.assertEqual(result["status"], "done")
        self.assertTrue(result["history"][0]["success"])


class TestLoopResumesAfterApproval(AgentLoopTestCase):

    def test_approved_step_is_executed_and_writes_the_file(self):
        target = self.workdir / "hola.py"
        approved = {
            "action": "fs_write",
            "args": {"path": str(target), "content": "print('hola')\n"},
            "reason": "crear el archivo",
        }
        router = FakeRouter([DONE])

        result = run_agent_loop(
            "crea hola.py", router, self.cwd, max_steps=5, approved_step=approved,
        )

        self.assertEqual(result["status"], "done")
        self.assertTrue(target.exists())
        self.assertEqual(target.read_text(encoding="utf-8"), "print('hola')\n")

    def test_resumed_loop_keeps_the_previous_history(self):
        target = self.workdir / "hola.py"
        approved = {
            "action": "fs_write",
            "args": {"path": str(target), "content": "x\n"},
            "reason": "crear",
        }
        previous = [{
            "human": "📂 Listar: .",
            "action": "fs_list",
            "args": {"path": self.cwd},
            "result": "(directorio vacío)",
            "success": True,
        }]
        router = FakeRouter([DONE])

        result = run_agent_loop(
            "crea hola.py", router, self.cwd, max_steps=5,
            history=previous, approved_step=approved,
        )

        actions = [h["action"] for h in result["history"]]
        self.assertEqual(actions, ["fs_list", "fs_write"])


class TestAutoConfirm(AgentLoopTestCase):

    def test_auto_confirm_executes_destructive_steps_without_pausing(self):
        target = self.workdir / "hola.py"
        router = FakeRouter([
            plan_json("fs_write", {"path": str(target), "content": "print('hola')\n"}),
            DONE,
        ])

        result = run_agent_loop(
            "crea hola.py", router, self.cwd, max_steps=5, auto_confirm=True,
        )

        self.assertEqual(result["status"], "done")
        self.assertTrue(target.exists())


class TestHistoryDoesNotClobberAgentMemory(AgentLoopTestCase):
    """Regresión: el handler HTTP guardaba una copia del estado cargada ANTES del
    loop, borrando la agent_memory que el loop acababa de escribir."""

    def test_appending_history_preserves_agent_memory_written_earlier(self):
        state = load_agent_state()
        state["agent_memory"]["files_read"] = ["run.py"]
        save_agent_state(state)

        append_history_entry("lee run.py", self.cwd, steps=3)

        reloaded = load_agent_state()
        self.assertEqual(reloaded["agent_memory"]["files_read"], ["run.py"])
        self.assertEqual(reloaded["history"][-1]["instruction"], "lee run.py")


if __name__ == "__main__":
    unittest.main()
