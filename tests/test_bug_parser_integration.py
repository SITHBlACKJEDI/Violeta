"""Tests for BLOQUE 3: parser integration into the agent loop.

The key test: call run_agent_loop with a fake router that returns JSON
with a Windows backslash path. The loop MUST propose the step (not raw=True).
"""
import sys
import os
import json
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.agent_mode import run_agent_loop, parse_agent_response
from core.agent_parser import parse_agent_response as new_parse_agent_response


class FakeBackend:
    def __init__(self, responses):
        self._responses = list(responses)
        self._call_count = 0
    
    def generate(self, prompt, system, temperature):
        if self._call_count < len(self._responses):
            resp = self._responses[self._call_count]
            self._call_count += 1
            return {"success": True, "content": resp}
        return {"success": True, "content": '{"thinking":"done","plan":"done","steps":[]}'}


class FakeRouter:
    def __init__(self, responses):
        self.active_backend = FakeBackend(responses)
        self.active_model = "fake-model"
    
    def generate(self, prompt, system, temperature):
        return self.active_backend.generate(prompt, system, temperature)


class TestOldParserFails(unittest.TestCase):
    """Demonstrate that the OLD parser fails with Windows backslash paths."""
    
    def test_old_parser_fails_with_backslash(self):
        """The old parse_agent_response in agent_mode.py fails with C:\\AI\\test."""
        response = '```json\n{"thinking":"Voy a crear C:\\AI\\test.py","plan":"Crear archivo","steps":[{"action":"fs_mkdir","args":{"path":"C:\\AI\\ExperimentosVioleta01"},"reason":"Crear carpeta"}]}\n```'
        
        # Old parser (in agent_mode.py)
        old_result = parse_agent_response(response)
        # New parser (in agent_parser.py)
        new_result = new_parse_agent_response(response)
        
        # OLD parser returns raw=True (FAILS)
        self.assertTrue(old_result.get("raw", False), 
            "Old parser MUST return raw=True with Windows backslash - this is the bug")
        
        # NEW parser returns parse_success=True (WORKS)
        self.assertTrue(new_result.parse_success,
            "New parser MUST parse Windows backslash correctly")


class TestNewParserIntegration(unittest.TestCase):
    """Test that the loop uses the new parser when integrated."""
    
    def test_loop_uses_new_parser_with_backslash(self):
        """run_agent_loop with a fake router returning backslash JSON must propose the step."""
        response = json.dumps({
            "thinking": "Voy a crear la carpeta en C:\\AI",
            "plan": "Crear carpeta ExperimentosVioleta01",
            "steps": [{"action": "fs_mkdir", "args": {"path": "C:/AI/ExperimentosVioleta01"}, "reason": "Crear carpeta"}]
        })
        
        router = FakeRouter([response, '{"thinking":"done","plan":"done","steps":[]}'])
        
        result = run_agent_loop(
            instruction="crea la carpeta C:/AI/ExperimentosVioleta01",
            router=router,
            cwd="C:/AI/ESCARLATIA",
            max_steps=3,
            auto_confirm=True,
        )
        
        # The loop must have executed at least 1 step
        self.assertGreater(len(result.get("history", [])), 0,
            "Loop must execute at least 1 step - not return raw=True")
        
        # The step must be fs_mkdir
        first_step = result["history"][0]
        self.assertEqual(first_step.get("action"), "fs_mkdir",
            "First step must be fs_mkdir")
    
    def test_loop_handles_raw_response_with_retry(self):
        """If the model returns garbage, loop retries and eventually returns parse_failed."""
        garbage = "I don't know how to respond to this"
        
        router = FakeRouter([garbage, garbage, garbage, garbage])
        
        result = run_agent_loop(
            instruction="do something",
            router=router,
            cwd="C:/AI/ESCARLATIA",
            max_steps=3,
            auto_confirm=True,
        )
        
        # Should return parse_failed after retries
        self.assertEqual(result.get("status"), "parse_failed",
            "Loop must return parse_failed after max retries")


class TestParserBugs(unittest.TestCase):
    """Fix two real bugs in agent_parser.py."""
    
    def test_markdown_with_invalid_schema_returns_specific_error(self):
        """When JSON parses but schema fails (2 steps), error must be specific."""
        response = '```json\n{"thinking":"test","plan":"test","steps":[{"action":"fs_read","args":{}},{"action":"fs_write","args":{}}]}\n```'
        
        from core.agent_parser import parse_agent_response
        result = parse_agent_response(response)
        
        # Must fail with specific error about 2 steps, not generic
        self.assertFalse(result.parse_success)
        self.assertIn("2", result.error, 
            "Error must mention the number of steps")
    
    def test_json_pure_schema_invalid_shows_error_not_none(self):
        """_try_json_pure with invalid schema must show error, not 'None'."""
        from core.agent_parser import _try_json_pure
        
        # Valid JSON but invalid schema (2 steps)
        text = '{"thinking":"test","plan":"test","steps":[{"action":"a","args":{}},{"action":"b","args":{}}]}'
        
        result = _try_json_pure(text)
        
        self.assertIsNotNone(result)
        self.assertFalse(result.parse_success)
        self.assertNotIn("None", result.error,
            "Error message must not contain literal 'None'")


if __name__ == '__main__':
    unittest.main()
