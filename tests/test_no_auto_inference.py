"""Tests for TAREA A8: kill automatic memory writing from inference."""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.agent import VioletaAgent


class TestNoAutoInference(unittest.TestCase):
    def setUp(self):
        self.agent = VioletaAgent()
        self.agent.start_session()

    def test_soy_desarrollador_does_not_create_memory(self):
        """'soy desarrollador fullstack' must NOT create any memory entry."""
        initial_facts = len(self.agent.memory.get_facts())
        
        # Process the message
        self.agent.chat("soy desarrollador fullstack y trabajo con Python")
        
        # No new facts should be created
        final_facts = len(self.agent.memory.get_facts())
        self.assertEqual(initial_facts, final_facts,
            "Processing 'soy desarrollador' must NOT create memory entries")
    
    def test_mi_nombre_es_does_create_memory(self):
        """'me llamo Juan' must create a name entry when no name is set."""
        # Force needs_name state
        self.agent.memory._data["identity"]["needs_name"] = True
        self.agent.memory._data["identity"]["user_name"] = None
        
        self.agent.chat("me llamo Juan")
        
        # Name should be set
        user = self.agent.memory.get_user_name()
        self.assertEqual(user, "Juan")
    
    def test_recuerda_que_does_not_auto_save(self):
        """'recuerda que me gusta Python' must NOT auto-save (needs [MEMORY:*] block)."""
        initial_learning = len(self.agent.memory.get_learning())
        
        # Process the message
        self.agent.chat("recuerda que me gusta Python")
        
        # No learnings should be created automatically
        final_learning = len(self.agent.memory.get_learning())
        self.assertEqual(initial_learning, final_learning,
            "Processing 'recuerda que' must NOT auto-save (needs [MEMORY:*] block)")


if __name__ == '__main__':
    unittest.main()
