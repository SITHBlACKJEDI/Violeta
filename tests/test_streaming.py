"""Streaming: Violeta cuenta lo que hace MIENTRAS lo hace.

Hasta ahora Alfa escribía algo y se quedaba entre 60 y 146 segundos mirando una
pantalla quieta, sin saber si el modelo pensaba, ejecutaba o se había muerto.
El loop ya sabía todo eso por dentro; simplemente no lo contaba.

Ejecutar con:  python -m unittest discover tests -v
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import agent_mode
from core.agent_mode import build_tools_block, run_agent_loop

SANDBOX_TMP_PARENT = Path(__file__).parent.parent
FIN = json.dumps({"thinking": "listo", "plan": "nada más", "steps": []})


def plan(action, args):
    return json.dumps({
        "thinking": "voy a ello", "plan": "un paso",
        "steps": [{"action": action, "args": args, "reason": "porque sí"}],
    })


class RouterFalso:
    def __init__(self, respuestas):
        self._r = list(respuestas)
        self.active_backend = None
        self.active_model = "falso"

    def generate(self, prompt, system="", temperature=0.7, **kw):
        return {"success": True, "content": self._r.pop(0) if self._r else FIN}


class BaseLoop(unittest.TestCase):
    def setUp(self):
        self.workdir = Path(tempfile.mkdtemp(prefix="viostream_", dir=SANDBOX_TMP_PARENT))
        self.cwd = str(self.workdir)
        p = patch.object(agent_mode, "AGENT_STATE_FILE", self.workdir / "estado.json")
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.workdir, True)
        self.eventos = []

    def emitir(self, tipo, datos=None):
        self.eventos.append({"tipo": tipo, **(datos or {})})

    def tipos(self):
        return [e["tipo"] for e in self.eventos]


class TestEventosDelLoop(BaseLoop):

    def test_avisa_antes_de_pensar_y_antes_de_ejecutar(self):
        router = RouterFalso([plan("fs_list", {"path": self.cwd}), FIN])

        run_agent_loop("lista el directorio", router, self.cwd,
                       max_steps=4, on_evento=self.emitir)

        self.assertIn("pensando", self.tipos())
        self.assertIn("ejecutando", self.tipos())
        self.assertIn("resultado", self.tipos())
        # Primero piensa, luego ejecuta. Nunca al revés.
        self.assertLess(self.tipos().index("pensando"), self.tipos().index("ejecutando"))

    def test_el_evento_ejecutando_dice_QUE_esta_haciendo(self):
        router = RouterFalso([plan("fs_list", {"path": self.cwd}), FIN])

        run_agent_loop("lista", router, self.cwd, max_steps=4, on_evento=self.emitir)

        ev = next(e for e in self.eventos if e["tipo"] == "ejecutando")
        self.assertEqual(ev["accion"], "fs_list")
        self.assertIn("Listar", ev["humano"])

    def test_avisa_cuando_necesita_permiso(self):
        destino = self.workdir / "hola.py"
        router = RouterFalso([plan("fs_write", {"path": str(destino), "content": "x"})])

        run_agent_loop("crea hola.py", router, self.cwd,
                       max_steps=4, on_evento=self.emitir)

        self.assertIn("necesita_confirmacion", self.tipos())
        ev = next(e for e in self.eventos if e["tipo"] == "necesita_confirmacion")
        self.assertEqual(ev["accion"], "fs_write")
        self.assertFalse(destino.exists())

    def test_termina_avisando(self):
        router = RouterFalso([plan("fs_list", {"path": self.cwd}), FIN])

        run_agent_loop("lista", router, self.cwd, max_steps=4, on_evento=self.emitir)

        self.assertEqual(self.tipos()[-1], "fin")

    def test_sin_callback_no_revienta(self):
        """El loop tiene que seguir funcionando para quien no escuche eventos."""
        router = RouterFalso([plan("fs_list", {"path": self.cwd}), FIN])

        r = run_agent_loop("lista", router, self.cwd, max_steps=4)

        self.assertEqual(r["status"], "done")


class TestEjemploDeTestsEnElPrompt(unittest.TestCase):
    """ZEL encontró que el few-shot enseñaba a Violeta a usar pytest, que no
    está instalado. Le estábamos enseñando a proponer un comando que falla."""

    def test_el_few_shot_usa_unittest_no_pytest(self):
        bloque = build_tools_block("C:/AI/ESCARLATIA")

        self.assertNotIn("pytest", bloque)
        self.assertIn("unittest", bloque)


class TestPromptSegunElBackend(unittest.TestCase):
    """Con function calling nativo NO se le puede pedir además el contrato JSON.

    qwen3.6 obedecía al prompt y escribía el JSON como texto en vez de invocar
    la tool — y ese JSON crudo acababa en la cara de Alfa. Es lo que explicaba
    el 0/5 de ejecución de tools en la evaluación, pese a 4/5 de intención.
    """

    def _sistema(self, nativo):
        from core.agent_mode import build_agent_system
        return build_agent_system(
            tools_block="HERRAMIENTAS...", memory_context="", agent_memory_text="",
            native_tools=nativo,
        )

    def test_con_tools_nativas_no_se_pide_json(self):
        s = self._sistema(nativo=True)

        self.assertNotIn('"steps"', s)
        self.assertNotIn("Responde SOLO con JSON", s)

    def test_sin_tools_nativas_si_se_pide_json(self):
        s = self._sistema(nativo=False)

        self.assertIn('"steps"', s)

    def test_con_tools_nativas_se_le_dice_que_las_llame_no_que_las_describa(self):
        s = self._sistema(nativo=True).lower()

        self.assertIn("llama a la herramienta", s)
        self.assertIn("no escribas json", s)

    def test_el_bloque_de_tools_tampoco_pide_json_en_modo_nativo(self):
        """El primer arreglo se quedó corto: quité el contrato JSON del final
        del prompt, pero build_tools_block seguía metiéndolo en medio, con sus
        ejemplos en JSON. La batería lo cazó: 5 de 10 pruebas devolvían el JSON
        como texto en vez de invocar nada."""
        from core.agent_mode import build_tools_block

        nativo = build_tools_block("C:/AI/ESCARLATIA", native_tools=True)

        self.assertNotIn("FORMATO OBLIGATORIO", nativo)
        self.assertNotIn('"thinking"', nativo)
        self.assertNotIn("EJEMPLOS DE RESPUESTAS", nativo)
        # pero las herramientas y el sandbox siguen ahí
        self.assertIn("fs_read", nativo)
        self.assertIn("SANDBOX", nativo)

    def test_sin_tools_nativas_el_bloque_conserva_el_contrato(self):
        from core.agent_mode import build_tools_block

        clasico = build_tools_block("C:/AI/ESCARLATIA")

        self.assertIn("FORMATO OBLIGATORIO", clasico)
        self.assertIn('"thinking"', clasico)


class TestEndpointSSE(unittest.TestCase):
    """El endpoint que le da a la UI los eventos según ocurren."""

    def _eventos(self, cuerpo: str):
        return [json.loads(l[6:]) for l in cuerpo.splitlines()
                if l.startswith("data: ")]

    def test_el_stream_va_llegando_como_event_stream(self):
        from fastapi.testclient import TestClient
        import server

        router = RouterFalso([plan("fs_cwd", {}), FIN])
        with patch.object(server.agent, "router", router):
            with TestClient(server.app) as c:
                r = c.post("/api/agent/stream", json={
                    "instruction": "en qué directorio estás",
                    "cwd": "C:/AI/ESCARLATIA",
                    "max_steps": 3,
                })
                self.assertEqual(r.status_code, 200)
                self.assertIn("text/event-stream", r.headers["content-type"])
                tipos = [e["tipo"] for e in self._eventos(r.text)]

        self.assertIn("pensando", tipos)
        self.assertIn("ejecutando", tipos)
        self.assertIn("fin", tipos)
        # "fin" es el remate narrativo; "estado" es el cierre de máquina y lleva
        # agent_history para poder reanudar. Cuando el loop pausa pidiendo
        # permiso no hay "fin", así que el terminal siempre es "estado".
        self.assertEqual(tipos[-1], "estado")
        estado = self._eventos(r.text)[-1]
        self.assertEqual(estado["status"], "done")
        self.assertIn("agent_history", estado)

    def test_un_fallo_del_modelo_llega_como_evento_no_como_500(self):
        from fastapi.testclient import TestClient
        import server

        class RouterRoto:
            active_backend = None
            active_model = "roto"
            def generate(self, *a, **k):
                raise RuntimeError("ollama se cayó")

        with patch.object(server.agent, "router", RouterRoto()):
            with TestClient(server.app) as c:
                r = c.post("/api/agent/stream", json={
                    "instruction": "algo", "cwd": "C:/AI/ESCARLATIA",
                })
                self.assertEqual(r.status_code, 200)
                eventos = self._eventos(r.text)

        # La UI tiene que enterarse del fallo, no quedarse colgada esperando.
        self.assertTrue(any(e["tipo"] == "error" for e in eventos),
                        f"esperaba un evento de error, llegaron: {[e['tipo'] for e in eventos]}")


if __name__ == "__main__":
    unittest.main()
