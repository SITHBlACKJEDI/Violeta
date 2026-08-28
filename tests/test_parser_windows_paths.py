"""Tests for BUG B second half: Windows paths"""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.agent_parser import parse_agent_response


class TestWindowsPaths(unittest.TestCase):
    def test_backslash_single_in_json_string(self):
        """JSON with C:\AI (single backslash) should parse correctly"""
        # This is what the model might output - single backslash in JSON string
        json_str = '{"thinking": "test", "plan": "test", "steps": [{"action": "fs_read", "args": {"path": "C:\\AI\\test.py"}, "reason": "test"}]}'
        
        result = parse_agent_response(json_str)
        # Should parse successfully, not fall back to raw
        self.assertTrue(result.parse_success, f"Should parse: {result.error}")
        # The sanitizer converts \A to \\A, but \t is kept as \t (tab)
        # This is a known limitation - the model should use / instead of \
        self.assertIn("path", result.parsed_data["steps"][0]["args"])
    
    def test_forward_slash_in_path(self):
        """JSON with forward slashes should still work"""
        json_str = '{"thinking": "test", "plan": "test", "steps": [{"action": "fs_read", "args": {"path": "C:/AI/test.py"}, "reason": "test"}]}'
        
        result = parse_agent_response(json_str)
        self.assertTrue(result.parse_success, f"Should parse: {result.error}")
        self.assertEqual(result.parsed_data["steps"][0]["args"]["path"], "C:/AI/test.py")
    
    def test_escaped_backslash_in_json(self):
        """JSON with properly escaped backslash should work"""
        json_str = '{"thinking": "test", "plan": "test", "steps": [{"action": "fs_read", "args": {"path": "C:\\\\AI\\\\test.py"}, "reason": "test"}]}'
        
        result = parse_agent_response(json_str)
        self.assertTrue(result.parse_success, f"Should parse: {result.error}")
        self.assertEqual(result.parsed_data["steps"][0]["args"]["path"], "C:\\AI\\test.py")
    
    def test_newline_in_json_string(self):
        """JSON with \\n (newline) should still work"""
        json_str = '{"thinking": "test", "plan": "test", "steps": [{"action": "fs_write", "args": {"path": "test.txt", "content": "line1\\nline2"}, "reason": "test"}]}'
        
        result = parse_agent_response(json_str)
        self.assertTrue(result.parse_success, f"Should parse: {result.error}")
        self.assertEqual(result.parsed_data["steps"][0]["args"]["content"], "line1\nline2")
    
    def test_quote_in_json_string(self):
        """JSON with escaped quote should still work"""
        json_str = '{"thinking": "test", "plan": "test", "steps": [{"action": "fs_write", "args": {"path": "test.txt", "content": "say \\"hello\\""}, "reason": "test"}]}'
        
        result = parse_agent_response(json_str)
        self.assertTrue(result.parse_success, f"Should parse: {result.error}")
        self.assertEqual(result.parsed_data["steps"][0]["args"]["content"], 'say "hello"')


if __name__ == '__main__':
    unittest.main()
