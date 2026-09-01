"""Tests for TAREA A6: hierarchy of truth in capabilities block."""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.prompts import build_system_prompt


class TestHierarchyOfTruth(unittest.TestCase):
    def test_capabilities_block_contains_truth_rule(self):
        """Las capacidades mandan sobre la memoria.

        Violeta llegó a guardarse a sí misma que no tenía acceso a archivos, y
        luego se lo creía. Esta regla es lo que impide que vuelva a pasar; la
        redacción puede cambiar, la regla no.
        """
        prompt = build_system_prompt(include_agent=True)
        self.assertIn("memoria está equivocada", prompt)
        self.assertIn("nunca guardes en memoria", prompt.lower())
    
    def test_capabilities_after_memory(self):
        """Capabilities block must appear AFTER memory context."""
        prompt = build_system_prompt(
            memory_context="MEMORIA DE PRUEBA",
            include_agent=True,
        )
        memory_pos = prompt.find("TU MEMORIA SOBRE EL USUARIO")
        capabilities_pos = prompt.find("TUS CAPACIDADES")
        self.assertGreater(capabilities_pos, memory_pos,
            "Capabilities must appear after memory context")
    
    def test_no_self_limiting_in_prompt(self):
        """Prompt must not contain self-limiting statements."""
        prompt = build_system_prompt(include_agent=True)
        self.assertNotIn("no tengo acceso", prompt.lower())
        self.assertNotIn("sin acceso directo", prompt.lower())


if __name__ == '__main__':
    unittest.main()
