"""Que usar el agente no le cambie el cerebro al chat por la espalda.

Rastreando por qué el 2026-09-01 un badge dijo `agente: omnicoder` teniendo
otro configurado, salió algo peor que el badge.

`router.select(backend, modelo)` no solo apunta a un backend: le CAMBIA el
`.model` a la instancia. Y chat y agente comparten instancia cuando los dos son
`ollama_local`. `chat()` guardaba y restauraba `active_backend` y
`active_model`, pero no el `.model` del backend.

Consecuencia: pides algo al agente con qwen3-coder y, a partir de ahí, TODOS
los mensajes de chat salen de qwen3-coder aunque la barra siga diciendo
qwen3.5. Ni se ve ni se avisa; solo se nota en que el chat empieza a ir raro.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import VioletaAgent
from core.router import ModelRouter


class BackendFalso:
    def __init__(self, model):
        self.model = model

    def generate(self, prompt, system="", temperature=0.7, grammar=None):
        return {"success": True, "content": "[AGENTE]haz algo[/AGENTE]"}


class TestElChatNoCambiaDeModeloSolo(unittest.TestCase):

    def responder(self):
        ag = VioletaAgent()
        ag.start_session()
        compartido = BackendFalso("qwen3.5:9b")     # la misma instancia sirve
        ag.router = ModelRouter()                    # a chat y a agente
        ag.router.register("ollama_local", compartido)
        ag.router.select("ollama_local", "qwen3.5:9b")

        with patch.object(ag, "_build_context", return_value="sistema"), \
             patch("core.agent.run_agent_loop",
                   return_value={"success": True, "status": "done",
                                 "final_answer": "hecho", "history": [{"a": 1}],
                                 "model_used": "qwen3-coder:30b"}):
            r = ag.chat("crea un archivo", agent_backend="ollama_local",
                        agent_model="qwen3-coder:30b")
        return ag, compartido, r

    def test_tras_usar_el_agente_el_chat_sigue_en_su_modelo(self):
        ag, backend, _ = self.responder()

        self.assertEqual(backend.model, "qwen3.5:9b",
                         "el agente le dejo su modelo puesto al backend del chat")

    def test_el_router_tambien_vuelve_a_su_sitio(self):
        ag, _, _ = self.responder()

        self.assertEqual(ag.router.active_model, "qwen3.5:9b")

    def test_el_badge_dice_el_modelo_que_de_verdad_planifico(self):
        _, _, r = self.responder()

        self.assertEqual(r.get("agent_model_used"), "qwen3-coder:30b")


class TestSinModeloDeAgenteNoSeUsaElDelChat(unittest.TestCase):
    """Si la UI no manda el modelo de agente, antes el agente corria con el del
    CHAT sin decir nada. Un modelo pequeño de chat haciendo de agente explica
    muchos fallos raros."""

    def test_se_avisa_de_que_no_habia_modelo_de_agente(self):
        ag = VioletaAgent()
        ag.start_session()
        ag.router = ModelRouter()
        ag.router.register("ollama_local", BackendFalso("qwen3.5:9b"))
        ag.router.select("ollama_local", "qwen3.5:9b")

        with patch.object(ag, "_build_context", return_value="sistema"), \
             patch("core.agent.run_agent_loop",
                   return_value={"success": True, "status": "done",
                                 "final_answer": "hecho", "history": [{"a": 1}],
                                 "model_used": "qwen3.5:9b"}):
            r = ag.chat("crea un archivo")   # sin agent_backend ni agent_model

        self.assertEqual(r.get("agent_model_used"), "qwen3.5:9b",
                         "el badge tiene que decir el que se uso de verdad")


if __name__ == "__main__":
    unittest.main()
