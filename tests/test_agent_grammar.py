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

    def test_la_gramatica_y_el_prompt_leen_la_misma_lista(self):
        """La garantía que importa: lo que se le DICE al modelo que tiene y lo
        que la gramática le PERMITE escribir en `action` no pueden discrepar.

        Esta prueba decía «exactamente los nombres de AGENT_TOOLS», y eso era
        cierto cuando AGENT_TOOLS era la única fuente. Desde el registro
        (SPEC §5.1) las herramientas nuevas nacen allí y no en la lista vieja;
        el 2026-09-07 `violeta_que_tengo` entró por el registro y esta prueba
        falló por eso. Si se hubiera «arreglado» quitándola de la gramática,
        el modelo habría tenido una herramienta descrita en el prompt y
        prohibida por la gramática: descrita e inalcanzable.
        """
        from core.agent_mode import herramientas_todas
        names = get_tool_names()
        self.assertEqual(names, [t["name"] for t in herramientas_todas()])

    def test_la_migracion_no_pierde_ninguna_herramienta_vieja(self):
        """Todo lo que estaba en AGENT_TOOLS sigue en la gramática. El registro
        añade; no puede quitar sin que se note."""
        names = set(get_tool_names())
        for t in AGENT_TOOLS:
            self.assertIn(t["name"], names, f"{t['name']} desapareció de la gramática")


if __name__ == '__main__':
    unittest.main()
