"""Tests for TAREA A2: read_session revived with real session IDs in prompt."""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.prompts import build_system_prompt
from core.sessions import SessionManager


class TestSessionIndexInPrompt(unittest.TestCase):
    def test_prompt_contains_real_session_ids(self):
        """System prompt must contain at least one real session ID."""
        sm = SessionManager()
        sessions = sm.list_all()
        
        prompt = build_system_prompt(
            include_agent=True,
            sessions=sessions,
        )
        
        # Must contain at least one real session ID
        real_ids = [s["id"] for s in sessions]
        found = any(sid in prompt for sid in real_ids)
        self.assertTrue(found,
            f"Prompt must contain at least one real session ID from {real_ids}")
    
    def test_no_forbid_invent_session_id(self):
        """Prompt must NOT say 'NO inventes session_id'."""
        prompt = build_system_prompt(include_agent=True)
        self.assertNotIn("NO inventes session_id", prompt)
    
    def test_prompt_says_use_real_ids(self):
        """Prompt must say to use real IDs from the list."""
        prompt = build_system_prompt(include_agent=True)
        self.assertIn("session_id", prompt.lower())
    
    def test_session_index_shows_ids(self):
        """Session index must show IDs."""
        from core.agent_prompt import build_session_index
        sessions = [
            {"id": "20260826_015223", "name": "Test", "created": "2026-08-26"},
        ]
        index = build_session_index(sessions)
        self.assertIn("20260826_015223", index)


if __name__ == '__main__':
    unittest.main()
