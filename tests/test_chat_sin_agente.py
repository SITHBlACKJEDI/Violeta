"""Un chat normal, sin herramientas, no puede reventar.

Regresión de un fallo que dejó a Violeta muda: al añadir los dos cerebros
(modelo de chat y modelo de agente) se guardó `agent_model_used` dentro de la
rama que solo corre cuando el modelo emite un bloque [AGENTE]. Al final se leía
siempre, hubiera pasado por ahí o no.

Resultado: cualquier "hola" devolvía 500, y el frontend enseñaba
"Unexpected token 'I', "Internal S"... is not valid JSON" — porque intentaba
leer como JSON la página de error del servidor.

Lección que se queda en el código: las variables que se leen SIEMPRE se
inicializan SIEMPRE, no dentro de un if.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import VioletaTestCase
from core.agent import VioletaAgent


class RouterCharlatan:
    """Devuelve prosa normal: ni bloques de memoria ni bloques de agente."""

    def __init__(self, texto="Hola Alfa, aquí estoy."):
        self.texto = texto
        self.active_backend = None
        self.active_model = "modelo-falso"

    def generate(self, prompt, system="", temperature=0.7, **kw):
        return {"success": True, "content": self.texto,
                "model_used": self.active_model, "backend_used": "falso"}


class TestChatNormal(VioletaTestCase):

    def setUp(self):
        super().setUp()
        self.agente = VioletaAgent()
        self.agente.router = RouterCharlatan()

    def test_un_saludo_no_revienta(self):
        r = self.agente.chat("hola")

        self.assertTrue(r["success"])
        self.assertIn("Hola Alfa", r["content"])

    def test_la_respuesta_trae_los_campos_de_agente_aunque_no_se_use(self):
        """El frontend los lee siempre; que falte uno es un 500."""
        r = self.agente.chat("hola")

        for campo in ("agent_status", "agent_pending_step",
                      "agent_history", "agent_final_answer", "agent_model_used"):
            self.assertIn(campo, r, f"falta {campo} en la respuesta del chat")

    def test_sin_bloque_agente_el_estado_es_nulo(self):
        r = self.agente.chat("¿qué tal?")

        self.assertIsNone(r["agent_status"])

    def test_dos_mensajes_seguidos_siguen_funcionando(self):
        self.agente.chat("hola")

        r = self.agente.chat("¿sigues ahí?")

        self.assertTrue(r["success"])


if __name__ == "__main__":
    unittest.main()
