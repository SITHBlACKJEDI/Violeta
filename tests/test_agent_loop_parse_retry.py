"""Tests for BUG B: run_agent_loop parse failure handling"""
import sys
import os
import unittest
from unittest.mock import MagicMock, patch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.agent_mode import run_agent_loop


class MockRouter:
    def __init__(self, responses):
        self.responses = responses
        self.call_count = 0
        self.active_backend = MagicMock()
        self.active_backend.__class__.__name__ = "MockBackend"
        self.active_model = "mock-model"
    
    def generate(self, prompt, system="", temperature=0.7, **kwargs):
        if self.call_count < len(self.responses):
            resp = self.responses[self.call_count]
            self.call_count += 1
            return resp
        return {"success": False, "error": "No more responses"}


class TestParseFailureHandling(unittest.TestCase):
    def test_parse_failure_retries(self):
        """Parse failure should retry up to 2 times"""
        responses = [
            # First response: invalid JSON
            {"success": True, "content": "This is not JSON at all"},
            # Second response: still invalid
            {"success": True, "content": "Still not JSON"},
            # Third response: also invalid
            {"success": True, "content": "Still broken"},
        ]
        router = MockRouter(responses)
        
        result = run_agent_loop(
            "test instruction",
            router,
            "C:/AI/ESCARLATIA",
            max_steps=5,
        )
        
        # Should have retried 2 times (3 total calls)
        self.assertEqual(router.call_count, 3)
        # Should return parse_failed status
        self.assertEqual(result.get("status"), "parse_failed")
        self.assertIn("raw_response", result)
    
    def test_parse_success_on_retry(self):
        """Parse should succeed on retry"""
        responses = [
            # First response: invalid JSON
            {"success": True, "content": "This is not JSON"},
            # Second response: valid JSON with steps
            {"success": True, "content": '{"thinking": "done", "plan": "completed", "steps": []}'},
        ]
        router = MockRouter(responses)
        
        result = run_agent_loop(
            "test instruction",
            router,
            "C:/AI/ESCARLATIA",
            max_steps=5,
        )
        
        # Should have retried once (2 total calls)
        self.assertEqual(router.call_count, 2)
        # Should succeed
        self.assertEqual(result.get("status"), "done")


if __name__ == '__main__':
    unittest.main()
