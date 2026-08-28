"""Tests for TAREA A3: [AGENTE] handoff from chat."""
import sys
import os
import json
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from tests.base import VioletaTestCase
from core.agent import VioletaAgent
from core.agent_mode import run_agent_loop


class FakeBackend:
    def __init__(self, responses):
        self._responses = list(responses)
        self._call_count = 0
    
    def generate(self, prompt, system, temperature):
        if self._call_count < len(self._responses):
            resp = self._responses[self._call_count]
            self._call_count += 1
            return {"success": True, "content": resp}
        return {"success": True, "content": "ok"}


class FakeRouter:
    def __init__(self, responses):
        self.active_backend = FakeBackend(responses)
        self.active_model = "fake-model"
        self.backends = {}
    
    def generate(self, prompt, system, temperature):
        return self.active_backend.generate(prompt, system, temperature)
    
    def select(self, backend, model):
        pass


class TestAgentBlockDetection(VioletaTestCase):
    def test_agent_block_is_detected(self):
        """Response with [AGENTE]...[/AGENTE] should be detected."""
        agent = VioletaAgent()
        agent.start_session()
        
        # Simulate model response with agent block
        response = 'Voy a leer el archivo. [AGENTE] lee el archivo C:/AI/ESCARLATIA/run.py [/AGENTE]'
        
        # Test the parsing
        clean, agent_instruction = agent._parse_agent_blocks(response)
        
        self.assertIsNotNone(agent_instruction)
        self.assertIn("lee el archivo", agent_instruction)
    
    def test_agent_block_cleaned_from_visible_text(self):
        """The [AGENTE] block must not appear in visible text."""
        agent = VioletaAgent()
        agent.start_session()
        
        response = 'Claro, voy a leerlo. [AGENTE] lee C:/AI/ESCARLATIA/run.py [/AGENTE]'
        clean, instruction = agent._parse_agent_blocks(response)
        
        self.assertNotIn("[AGENTE]", clean)
        self.assertNotIn("[/AGENTE]", clean)
        self.assertIn("Claro, voy a leerlo", clean)
        self.assertEqual(instruction, "lee C:/AI/ESCARLATIA/run.py")
    
    def test_no_agent_block_returns_none(self):
        """Response without [AGENTE] should return None instruction."""
        agent = VioletaAgent()
        agent.start_session()
        
        response = 'Hola, soy Violeta. ¿En qué te ayudo?'
        clean, instruction = agent._parse_agent_blocks(response)
        
        self.assertEqual(clean, response)
        self.assertIsNone(instruction)


if __name__ == '__main__':
    unittest.main()
