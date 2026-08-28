"""Tests for M4: GBNF grammar generation from AGENT_TOOLS."""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.agent_grammar import generate_agent_grammar, get_tool_names
from core.agent_mode import AGENT_TOOLS


class TestGrammarGeneration(unittest.TestCase):
    def test_grammar_contains_all_tool_names(self):
        """Grammar must contain all 9 tool names from AGENT_TOOLS."""
        grammar = generate_agent_grammar()
        tool_names = get_tool_names()
        for name in tool_names:
            self.assertIn(f'"{name}"', grammar, f"Tool '{name}' not found in grammar")

    def test_grammar_contains_action_rule(self):
        """Grammar must have an action rule with tool alternation."""
        grammar = generate_agent_grammar()
        self.assertIn("action ::=", grammar)

    def test_grammar_has_steps_rule(self):
        """Grammar must have steps rule allowing [] or single step."""
        grammar = generate_agent_grammar()
        self.assertIn("steps ::=", grammar)
        self.assertIn('"[]"', grammar)

    def test_fake_tool_appears_in_grammar(self):
        """If we add a fake tool, it should appear in the grammar."""
        fake_tools = [{"name": "fs_list"}, {"name": "fs_read"}, {"name": "fake_action"}]
        tool_names = [t["name"] for t in fake_tools]
        grammar = generate_agent_grammar(tool_names=tool_names)
        self.assertIn('"fake_action"', grammar)
        self.assertIn('"fs_list"', grammar)
        self.assertIn('"fs_read"', grammar)

    def test_grammar_does_not_allow_two_steps(self):
        """The steps rule should only allow [] or single step, not array of 2+."""
        grammar = generate_agent_grammar()
        # steps ::= "[]" | "[" ws step ws "]"
        # This means only empty or single step
        self.assertIn('"[]"', grammar)
        # Should NOT have something like "[" ws step ws "," ws step ws "]"
        self.assertNotIn("step ws \",\" ws step", grammar)

    def test_tool_names_matches_agent_tools(self):
        """get_tool_names() should return exactly the names from AGENT_TOOLS."""
        names = get_tool_names()
        expected = [t["name"] for t in AGENT_TOOLS]
        self.assertEqual(names, expected)


if __name__ == '__main__':
    unittest.main()
