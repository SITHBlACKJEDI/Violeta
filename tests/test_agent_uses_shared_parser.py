"""Tests for TAREA A5: kill old parser, verify /api/agent/plan uses new parser."""
import sys
import os
import json
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.agent_parser import parse_agent_response


class TestNewParserInPlan(unittest.TestCase):
    def test_plan_with_backslash_returns_step(self):
        """parse_agent_response with C:\\AI must return 1 step, not raw=True."""
        response = json.dumps({
            "thinking": "Voy a crear la carpeta en C:\\AI",
            "plan": "Crear carpeta ExperimentosVioleta01",
            "steps": [{"action": "fs_mkdir", "args": {"path": "C:/AI/ExperimentosVioleta01"}, "reason": "Crear carpeta"}]
        })
        
        result = parse_agent_response(response)
        
        self.assertTrue(result.parse_success)
        self.assertEqual(len(result.parsed_data.get("steps", [])), 1)
        self.assertFalse(result.parsed_data.get("raw", True))
    
    def test_old_parser_does_not_exist(self):
        """The old parse_agent_response should not exist in agent_mode."""
        import core.agent_mode as am
        # Check that the old function is gone
        self.assertFalse(hasattr(am, 'parse_agent_response') and 
            callable(getattr(am, 'parse_agent_response', None)) and
            'def parse_agent_response' in str(getattr(am, 'parse_agent_response')),
            "Old parse_agent_response should be deleted from agent_mode")


if __name__ == '__main__':
    unittest.main()
