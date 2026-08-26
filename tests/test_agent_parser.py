"""Tests unitarios para agent_parser.py"""
import sys
import os
import unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.agent_parser import (
    parse_agent_response,
    is_task_complete,
    get_step,
    get_thinking,
    get_plan,
    ParseResult,
)


class TestJsonPure(unittest.TestCase):
    def test_json_pure(self):
        """Test: JSON puro valido"""
        json_str = '''
{
    "thinking": "Necesito leer el archivo",
    "plan": "Leer run.py",
    "steps": [
        {
            "action": "fs_read",
            "args": {"path": "run.py"},
            "reason": "El usuario solicito leerlo"
        }
    ]
}
'''
        result = parse_agent_response(json_str)
        self.assertTrue(result.parse_success, f"Should parse successfully: {result.error}")
        self.assertEqual(result.parsed_data["thinking"], "Necesito leer el archivo")
        self.assertEqual(result.parsed_data["plan"], "Leer run.py")
        self.assertEqual(len(result.parsed_data["steps"]), 1)
        self.assertEqual(result.parsed_data["steps"][0]["action"], "fs_read")


class TestJsonInMarkdown(unittest.TestCase):
    def test_json_in_markdown(self):
        """Test: JSON dentro de bloque markdown"""
        json_str = '''Aqui esta mi respuesta:

```json
{
    "thinking": "Necesito buscar el archivo",
    "plan": "Buscar run.py",
    "steps": [
        {
            "action": "fs_search",
            "args": {"path": ".", "pattern": "run.py"},
            "reason": "Encontrar el archivo"
        }
    ]
}
```

Espero que sea util.'''
        result = parse_agent_response(json_str)
        self.assertTrue(result.parse_success, f"Should parse markdown JSON: {result.error}")
        self.assertEqual(len(result.parsed_data["steps"]), 1)
        self.assertEqual(result.parsed_data["steps"][0]["action"], "fs_search")


class TestEmptySteps(unittest.TestCase):
    def test_empty_steps(self):
        """Test: steps vacio (tarea completada)"""
        json_str = '''
{
    "thinking": "La tarea ya esta completada",
    "plan": "Tarea completada",
    "steps": []
}
'''
        result = parse_agent_response(json_str)
        self.assertTrue(result.parse_success, f"Should parse empty steps: {result.error}")
        self.assertEqual(len(result.parsed_data["steps"]), 0)
        self.assertTrue(is_task_complete(result.parsed_data))


class TestNoStepsField(unittest.TestCase):
    def test_no_steps_field(self):
        """Test: sin campo steps (tarea completada implicita)"""
        json_str = '''
{
    "thinking": "No necesito hacer nada mas",
    "plan": "Tarea completada"
}
'''
        result = parse_agent_response(json_str)
        self.assertTrue(result.parse_success, f"Should parse without steps field: {result.error}")
        self.assertEqual(len(result.parsed_data["steps"]), 0)


class TestInvalidJson(unittest.TestCase):
    def test_invalid_json(self):
        """Test: JSON invalido"""
        json_str = '''
{
    "thinking": "Esto no es JSON valido",
    "plan": "Algo",
    "steps": [
    }
}
'''
        result = parse_agent_response(json_str)
        self.assertFalse(result.parse_success, "Should fail on invalid JSON")
        self.assertIsNotNone(result.error)


class TestFreeText(unittest.TestCase):
    def test_free_text(self):
        """Test: texto libre sin JSON"""
        text = "Hola, esto es una respuesta sin JSON estructurado. No hay ningun objeto aqui."
        result = parse_agent_response(text)
        self.assertFalse(result.parse_success, "Should fail on free text")
        self.assertEqual(result.raw_content, text)


class TestMultipleStepsRejected(unittest.TestCase):
    def test_multiple_steps_rejected(self):
        """Test: multiples steps rechazados"""
        json_str = '''
{
    "thinking": "Voy a hacer muchas cosas",
    "plan": "Hacer todo",
    "steps": [
        {"action": "fs_read", "args": {"path": "a.py"}, "reason": "leer"},
        {"action": "fs_read", "args": {"path": "b.py"}, "reason": "leer otro"}
    ]
}
'''
        result = parse_agent_response(json_str)
        self.assertFalse(result.parse_success, "Should reject multiple steps")


class TestMissingAction(unittest.TestCase):
    def test_missing_action(self):
        """Test: step sin action"""
        json_str = '''
{
    "thinking": "Algo",
    "plan": "Algo",
    "steps": [
        {"args": {"path": "a.py"}, "reason": "leer"}
    ]
}
'''
        result = parse_agent_response(json_str)
        self.assertFalse(result.parse_success, "Should reject step without action")


class TestEmptyAction(unittest.TestCase):
    def test_empty_action(self):
        """Test: step con action vacia"""
        json_str = '''
{
    "thinking": "Algo",
    "plan": "Algo",
    "steps": [
        {"action": "", "args": {"path": "a.py"}, "reason": "leer"}
    ]
}
'''
        result = parse_agent_response(json_str)
        self.assertFalse(result.parse_success, "Should reject empty action")


class TestMissingArgs(unittest.TestCase):
    def test_missing_args(self):
        """Test: step sin args"""
        json_str = '''
{
    "thinking": "Algo",
    "plan": "Algo",
    "steps": [
        {"action": "fs_read", "reason": "leer"}
    ]
}
'''
        result = parse_agent_response(json_str)
        self.assertTrue(result.parse_success, f"Should accept step without args (defaults to empty dict): {result.error}")
        self.assertEqual(result.parsed_data["steps"][0]["args"], {})


class TestStepNotDict(unittest.TestCase):
    def test_step_not_dict(self):
        """Test: step que no es diccionario"""
        json_str = '''
{
    "thinking": "Algo",
    "plan": "Algo",
    "steps": ["not a dict"]
}
'''
        result = parse_agent_response(json_str)
        self.assertFalse(result.parse_success, "Should reject non-dict step")


class TestEmptyResponse(unittest.TestCase):
    def test_empty_response(self):
        """Test: respuesta vacia"""
        result = parse_agent_response("")
        self.assertFalse(result.parse_success, "Should fail on empty response")
        self.assertIsNotNone(result.error)


class TestWhitespaceOnly(unittest.TestCase):
    def test_whitespace_only(self):
        """Test: solo espacios en blanco"""
        result = parse_agent_response("   \n  \n  ")
        self.assertFalse(result.parse_success, "Should fail on whitespace only")


class TestJsonWithTextBefore(unittest.TestCase):
    def test_json_with_text_before(self):
        """Test: JSON con texto antes"""
        json_str = '''He analizado la situacion y aqui esta mi plan:

{
    "thinking": "Necesito crear un archivo",
    "plan": "Crear tests/hola.py",
    "steps": [
        {
            "action": "fs_write",
            "args": {"path": "tests/hola.py", "content": "print('hola')"},
            "reason": "Crear el archivo solicitado"
        }
    ]
}

Te parece bien?'''
        result = parse_agent_response(json_str)
        self.assertTrue(result.parse_success, f"Should parse JSON with text before: {result.error}")
        self.assertEqual(result.parsed_data["steps"][0]["action"], "fs_write")


class TestJsonWithTextAfter(unittest.TestCase):
    def test_json_with_text_after(self):
        """Test: JSON con texto despues"""
        json_str = '''{
    "thinking": "Necesito listar archivos",
    "plan": "Listar directorio actual",
    "steps": [
        {
            "action": "fs_list",
            "args": {"path": "."},
            "reason": "Ver estructura"
        }
    ]
}

Esto es todo por ahora.'''
        result = parse_agent_response(json_str)
        self.assertTrue(result.parse_success, f"Should parse JSON with text after: {result.error}")


class TestHelperFunctions(unittest.TestCase):
    def test_helper_functions(self):
        """Test: funciones helper"""
        parsed = {
            "thinking": "test thinking",
            "plan": "test plan",
            "steps": [{"action": "fs_read", "args": {}, "reason": "test"}],
        }
        self.assertFalse(is_task_complete(parsed))
        self.assertEqual(get_step(parsed)["action"], "fs_read")
        self.assertEqual(get_thinking(parsed), "test thinking")
        self.assertEqual(get_plan(parsed), "test plan")
        
        parsed_empty = {"thinking": "", "plan": "", "steps": []}
        self.assertTrue(is_task_complete(parsed_empty))
        self.assertIsNone(get_step(parsed_empty))


class TestThinkingTruncated(unittest.TestCase):
    def test_thinking_truncated(self):
        """Test: thinking se trunca a 2000 chars"""
        long_thinking = "x" * 3000
        json_str = f'{{"thinking": "{long_thinking}", "plan": "test", "steps": []}}'
        result = parse_agent_response(json_str)
        self.assertTrue(result.parse_success)
        self.assertLessEqual(len(result.parsed_data["thinking"]), 2000)


class TestPlanTruncated(unittest.TestCase):
    def test_plan_truncated(self):
        """Test: plan se trunca a 2000 chars"""
        long_plan = "x" * 3000
        json_str = f'{{"thinking": "test", "plan": "{long_plan}", "steps": []}}'
        result = parse_agent_response(json_str)
        self.assertTrue(result.parse_success)
        self.assertLessEqual(len(result.parsed_data["plan"]), 2000)


if __name__ == "__main__":
    unittest.main()
