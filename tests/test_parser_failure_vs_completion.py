"""Tests for BUG B: parse failure vs task completion"""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.agent_parser import parse_agent_response, is_task_complete


class TestParseFailureVsCompletion(unittest.TestCase):
    def test_free_text_is_parse_failure_not_completion(self):
        """Free text must be parse_failure, not steps=[] completion"""
        text = "Hola, esto es una respuesta sin JSON"
        result = parse_agent_response(text)
        
        # Must be parse failure, not success with empty steps
        self.assertFalse(result.parse_success)
        # Must NOT look like a completed task
        self.assertNotEqual(result.parsed_data, {"thinking": text[:500], "plan": text[:500], "steps": [], "raw": True})
    
    def test_invalid_json_is_parse_failure(self):
        """Invalid JSON must be parse_failure"""
        json_str = '{"thinking": "test", "steps": [invalid}'
        result = parse_agent_response(json_str)
        
        self.assertFalse(result.parse_success)
        self.assertIsNotNone(result.error)
    
    def test_empty_steps_is_legitimate_completion(self):
        """Empty steps with valid JSON is a legitimate completion"""
        json_str = '{"thinking": "done", "plan": "completed", "steps": []}'
        result = parse_agent_response(json_str)
        
        self.assertTrue(result.parse_success)
        self.assertTrue(is_task_complete(result.parsed_data))


if __name__ == '__main__':
    unittest.main()
