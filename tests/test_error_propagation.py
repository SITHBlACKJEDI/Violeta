"""Tests for BUG A: error propagation"""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.agent_mode import execute_step, result_to_human, result_for_model


class TestErrorPropagation(unittest.TestCase):
    def test_execute_step_exposes_error_at_top_level(self):
        """execute_step must expose error at top level, not nested in result"""
        step = {'action': 'shell_run', 'args': {'command': 'pwd'}}
        result = execute_step(step, 'C:/AI/ESCARLATIA', auto_confirm=True)
        
        # The error should be at result['error'], not result['result']['error']
        self.assertIn('error', result)
        self.assertIsNotNone(result['error'])
        self.assertNotIn('desconocido', result.get('error', ''))
    
    def test_result_to_human_contains_real_error(self):
        """result_to_human must contain the actual error message"""
        step = {'action': 'shell_run', 'args': {'command': 'pwd'}}
        result = execute_step(step, 'C:/AI/ESCARLATIA', auto_confirm=True)
        
        human_msg = result_to_human('shell_run', result)
        # Must contain the actual error, not "error" or "desconocido"
        self.assertIn('pwd', human_msg)
        self.assertNotIn('desconocido', human_msg)
    
    def test_result_for_model_contains_real_error(self):
        """result_for_model must contain the actual error message"""
        step = {'action': 'shell_run', 'args': {'command': 'pwd'}}
        result = execute_step(step, 'C:/AI/ESCARLATIA', auto_confirm=True)
        
        model_msg = result_for_model('shell_run', result)
        # Must contain the actual error, not "desconocido"
        self.assertIn('pwd', model_msg)
        self.assertNotIn('desconocido', model_msg)


if __name__ == '__main__':
    unittest.main()
