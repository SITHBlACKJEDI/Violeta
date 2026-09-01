"""Tests for TAREA A1: capabilities block auto-generated from AGENT_TOOLS."""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.agent_prompt import build_capabilities_block, build_session_index
from core.agent_mode import AGENT_TOOLS
from core.filesystem import ALLOWED_ROOTS


class TestCapabilitiesBlock(unittest.TestCase):
    def test_contains_all_tool_names(self):
        """Block must contain all tool names from AGENT_TOOLS."""
        block = build_capabilities_block()
        for tool in AGENT_TOOLS:
            self.assertIn(tool["name"], block,
                f"Tool '{tool['name']}' not found in capabilities block")
    
    def test_contains_sandbox_roots(self):
        """Block must contain all 3 sandbox roots."""
        block = build_capabilities_block()
        for root in ALLOWED_ROOTS:
            self.assertIn(str(root), block,
                f"Root '{root}' not found in capabilities block")
    
    def test_contains_cwd(self):
        """Block must contain the current working directory."""
        block = build_capabilities_block("C:/AI/TEST")
        self.assertIn("C:/AI/TEST", block)
    
    def test_contains_memory_phrase(self):
        """Block must explicitly say Violeta has persistent memory."""
        block = build_capabilities_block()
        self.assertIn("memoria persistente", block.lower())
    
    def test_confirm_required_tools_marked(self):
        """Violeta tiene que saber CUALES le piden permiso y cuales no.

        Antes esto buscaba la palabra "confirmacion" en el bloque; al reescribirlo
        mas corto se rompio sin que nada funcionara peor. Ahora comprueba lo que
        de verdad importa: que cada herramienta este del lado correcto.
        """
        bloque = build_capabilities_block()
        lineas = bloque.splitlines()
        con_permiso = next(l for l in lineas if "permiso a" in l.lower())
        libres = next(l for l in lineas if "sin pedir permiso" in l.lower())

        for tool in AGENT_TOOLS:
            if tool["requires_confirm"]:
                self.assertIn(tool["name"], con_permiso,
                              f"{tool['name']} pide permiso y no aparece asi")
            else:
                self.assertIn(tool["name"], libres,
                              f"{tool['name']} no pide permiso y no aparece asi")

    def test_new_tool_appears_auto(self):
        """If we add a fake tool to AGENT_TOOLS, it should appear in the block."""
        fake_tool = {
            "name": "fake_tool_test",
            "description": "Herramienta falsa para test",
            "args": {},
            "requires_confirm": False,
        }
        AGENT_TOOLS.append(fake_tool)
        try:
            block = build_capabilities_block()
            self.assertIn("fake_tool_test", block,
                "New tool must appear automatically in capabilities block")
        finally:
            AGENT_TOOLS.remove(fake_tool)


class TestSessionIndex(unittest.TestCase):
    def test_contains_session_ids(self):
        """Session index must contain real session IDs."""
        sessions = [
            {"id": "20260826_015223", "name": "Test Session", "created": "2026-08-26T01:52:23"},
            {"id": "20260825_124553", "name": "Another Session", "created": "2026-08-25T12:45:53"},
        ]
        index = build_session_index(sessions)
        self.assertIn("20260826_015223", index)
        self.assertIn("20260825_124553", index)
    
    def test_empty_sessions(self):
        """Empty sessions list should return a message."""
        index = build_session_index([])
        self.assertIn("No hay sesiones", index)


if __name__ == '__main__':
    unittest.main()
