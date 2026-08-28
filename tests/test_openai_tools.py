"""Tests para N4: function calling nativo de llama.cpp."""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backends.llamacpp_backend import generate_openai_tools
from core.agent_mode import AGENT_TOOLS


class TestOpenAITools(unittest.TestCase):
    def test_tools_contienen_las_9_herramientas(self):
        """Las tools en formato OpenAI deben contener las 9 herramientas de AGENT_TOOLS."""
        openai_tools = generate_openai_tools(AGENT_TOOLS)
        self.assertEqual(len(openai_tools), 9)

        nombres_esperados = {t["name"] for t in AGENT_TOOLS}
        nombres_openai = {t["function"]["name"] for t in openai_tools}
        self.assertEqual(nombres_esperados, nombres_openai)

    def test_tool_falsa_aparece_en_openai(self):
        """Si anado una tool falsa a AGENT_TOOLS, debe aparecer en el formato OpenAI."""
        tools_con_falsa = AGENT_TOOLS + [{
            "name": "fake_tool",
            "description": "Una herramienta falsa para pruebas",
            "args": {"param1": "string requerido", "param2": "string opcional"},
        }]
        openai_tools = generate_openai_tools(tools_con_falsa)

        nombres = {t["function"]["name"] for t in openai_tools}
        self.assertIn("fake_tool", nombres)
        self.assertEqual(len(openai_tools), 10)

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
