"""Tests para N4: function calling nativo de llama.cpp."""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backends.llamacpp_backend import generate_openai_tools
from core.agent_mode import AGENT_TOOLS


class TestOpenAITools(unittest.TestCase):
    """Estos tests fijaban el número de herramientas a mano (9), así que se
    rompían cada vez que añadíamos una. Lo que importa no es cuántas hay, sino
    que estén TODAS: la conversión se genera desde AGENT_TOOLS, y una que se
    quedara fuera sería invisible para el modelo."""

    def test_estan_todas_las_herramientas_declaradas(self):
        openai_tools = generate_openai_tools(AGENT_TOOLS)

        self.assertEqual({t["name"] for t in AGENT_TOOLS},
                         {t["function"]["name"] for t in openai_tools})

    def test_anadir_una_herramienta_la_hace_aparecer_sola(self):
        """Si mañana añadimos una tool, no hay que tocar nada más."""
        con_falsa = AGENT_TOOLS + [{
            "name": "fake_tool",
            "description": "Una herramienta falsa para pruebas",
            "args": {"param1": "string requerido", "param2": "string opcional"},
        }]
        openai_tools = generate_openai_tools(con_falsa)

        self.assertIn("fake_tool", {t["function"]["name"] for t in openai_tools})
        self.assertEqual(len(openai_tools), len(AGENT_TOOLS) + 1)

    def test_la_biblioteca_llega_al_modelo(self):
        """Regresión: las tools de biblioteca son nuevas y deben viajar igual."""
        nombres = {t["function"]["name"] for t in generate_openai_tools(AGENT_TOOLS)}

        self.assertIn("biblio_buscar", nombres)
        self.assertIn("biblio_guardar", nombres)

    def test_tool_formato_openai_correcto(self):
        """Cada tool debe tener el formato OpenAI correcto."""
        openai_tools = generate_openai_tools(AGENT_TOOLS)
        for tool in openai_tools:
            self.assertEqual(tool["type"], "function")
            self.assertIn("function", tool)
            func = tool["function"]
            self.assertIn("name", func)
            self.assertIn("description", func)
            self.assertIn("parameters", func)
            self.assertEqual(func["parameters"]["type"], "object")
            self.assertIn("properties", func["parameters"])
            self.assertIn("required", func["parameters"])


if __name__ == '__main__':
    unittest.main()
