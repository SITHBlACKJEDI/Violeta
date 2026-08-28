"""Tests for TAREA A9: fix session counter."""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from tests.base import VioletaTestCase
from core.agent import VioletaAgent


class TestSessionCounter(VioletaTestCase):
    def test_start_session_twice_does_not_increment(self):
        """Calling start_session() twice must NOT increment the counter."""
        agent = VioletaAgent()
        
        # First call - may or may not create new session
        agent.start_session()
        user = agent.memory.get_user_name()
        sessions_after_first = agent.memory._data["users"].get(user, {}).get("session_count", 0)
        
        # Second call - should NOT increment
        agent.start_session()
        sessions_after_second = agent.memory._data["users"].get(user, {}).get("session_count", 0)
        
        self.assertEqual(sessions_after_first, sessions_after_second,
            "start_session() must NOT increment counter on resume")


if __name__ == '__main__':
    unittest.main()
