"""Tests for TAREA A7: prohibit self-limiting beliefs in memory."""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from tests.base import VioletaTestCase
from core.agent import VioletaAgent


class TestSelfLimitingRejection(VioletaTestCase):
    def setUp(self):
        super().setUp()
        self.agent = VioletaAgent()
        self.agent.start_session()

    def test_reject_self_limiting_fact(self):
        """Storing 'No tengo acceso al sistema de archivos' must be rejected."""
        action = {
            "type": "save",
            "data": {"category": "fact", "key": "test", "value": "No tengo acceso al sistema de archivos"}
        }
        result = self.agent._execute_memory_action(action)
        self.assertIn("RECHAZADO", result)
    
    def test_reject_learning_limitation(self):
        """Storing 'sin acceso directo a MCP' must be rejected."""
        action = {
            "type": "save",
            "data": {"category": "learning", "value": "sin acceso directo a MCP"}
        }
        result = self.agent._execute_memory_action(action)
        self.assertIn("RECHAZADO", result)
    
    def test_accept_normal_fact(self):
        """Storing 'A Alfa le gusta Python' must be accepted."""
        action = {
            "type": "save",
            "data": {"category": "fact", "key": "test", "value": "A Alfa le gusta Python"}
        }
        result = self.agent._execute_memory_action(action)
        self.assertIn("guardado", result)
    
    def test_rejection_logged(self):
        """Rejection must leave a trace in daily_log."""
        action = {
            "type": "save",
            "data": {"category": "fact", "key": "test", "value": "no tengo acceso a nada"}
        }
        self.agent._execute_memory_action(action)
        
        daily_log = self.agent.memory.get_daily_log()
        found = any("rechazada auto-limitación" in entry.get("entry", "") for entry in daily_log)
        self.assertTrue(found, "Rejection must be logged in daily_log")


if __name__ == '__main__':
    unittest.main()
