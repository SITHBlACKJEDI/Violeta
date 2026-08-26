"""Tests unitarios para agent_parser.py"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from core.agent_parser import (
    parse_agent_response,
    is_task_complete,
    get_step,
    get_thinking,
    get_plan,
    ParseResult,
)


def test_json_pure():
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
    assert result.parse_success is True, f"Should parse successfully: {result.error}"
    assert result.parsed_data["thinking"] == "Necesito leer el archivo"
    assert result.parsed_data["plan"] == "Leer run.py"
    assert len(result.parsed_data["steps"]) == 1
    assert result.parsed_data["steps"][0]["action"] == "fs_read"
    print("[OK] test_json_pure")


def test_json_in_markdown():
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
    assert result.parse_success is True, f"Should parse markdown JSON: {result.error}"
    assert len(result.parsed_data["steps"]) == 1
    assert result.parsed_data["steps"][0]["action"] == "fs_search"
    print("[OK] test_json_in_markdown")


def test_empty_steps():
    """Test: steps vacio (tarea completada)"""
    json_str = '''
{
    "thinking": "La tarea ya esta completada",
    "plan": "Tarea completada",
    "steps": []
}
'''
    result = parse_agent_response(json_str)
    assert result.parse_success is True, f"Should parse empty steps: {result.error}"
    assert len(result.parsed_data["steps"]) == 0
    assert is_task_complete(result.parsed_data) is True
    print("[OK] test_empty_steps")


def test_no_steps_field():
    """Test: sin campo steps (tarea completada implicita)"""
    json_str = '''
{
    "thinking": "No necesito hacer nada mas",
    "plan": "Tarea completada"
}
'''
    result = parse_agent_response(json_str)
    assert result.parse_success is True, f"Should parse without steps field: {result.error}"
    assert len(result.parsed_data["steps"]) == 0
    print("[OK] test_no_steps_field")


def test_invalid_json():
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
    assert result.parse_success is False, "Should fail on invalid JSON"
    assert result.error is not None
    print("[OK] test_invalid_json")


def test_free_text():
    """Test: texto libre sin JSON"""
    text = "Hola, esto es una respuesta sin JSON estructurado. No hay ningun objeto aqui."
    result = parse_agent_response(text)
    assert result.parse_success is False, "Should fail on free text"
    assert result.raw_content == text
    print("[OK] test_free_text")


def test_multiple_steps_rejected():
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
    assert result.parse_success is False, "Should reject multiple steps"
    print("[OK] test_multiple_steps_rejected")


def test_missing_action():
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
    assert result.parse_success is False, "Should reject step without action"
    print("[OK] test_missing_action")


def test_empty_action():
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
    assert result.parse_success is False, "Should reject empty action"
    print("[OK] test_empty_action")


def test_missing_args():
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
    assert result.parse_success is True, f"Should accept step without args (defaults to empty dict): {result.error}"
    assert result.parsed_data["steps"][0]["args"] == {}
    print("[OK] test_missing_args")


def test_step_not_dict():
    """Test: step que no es diccionario"""
    json_str = '''
{
    "thinking": "Algo",
    "plan": "Algo",
    "steps": ["not a dict"]
}
'''
    result = parse_agent_response(json_str)
    assert result.parse_success is False, "Should reject non-dict step"
    print("[OK] test_step_not_dict")


def test_empty_response():
    """Test: respuesta vacia"""
    result = parse_agent_response("")
    assert result.parse_success is False, "Should fail on empty response"
    assert result.error is not None
    print("[OK] test_empty_response")


def test_whitespace_only():
    """Test: solo espacios en blanco"""
    result = parse_agent_response("   \n  \n  ")
    assert result.parse_success is False, "Should fail on whitespace only"
    print("[OK] test_whitespace_only")


def test_json_with_text_before():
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
    assert result.parse_success is True, f"Should parse JSON with text before: {result.error}"
    assert result.parsed_data["steps"][0]["action"] == "fs_write"
    print("[OK] test_json_with_text_before")


def test_json_with_text_after():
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
    assert result.parse_success is True, f"Should parse JSON with text after: {result.error}"
    print("[OK] test_json_with_text_after")


def test_helper_functions():
    """Test: funciones helper"""
    parsed = {
        "thinking": "test thinking",
        "plan": "test plan",
        "steps": [{"action": "fs_read", "args": {}, "reason": "test"}],
    }
    assert is_task_complete(parsed) is False
    assert get_step(parsed)["action"] == "fs_read"
    assert get_thinking(parsed) == "test thinking"
    assert get_plan(parsed) == "test plan"
    
    parsed_empty = {"thinking": "", "plan": "", "steps": []}
    assert is_task_complete(parsed_empty) is True
    assert get_step(parsed_empty) is None
    print("[OK] test_helper_functions")


def test_thinking_truncated():
    """Test: thinking se trunca a 2000 chars"""
    long_thinking = "x" * 3000
    json_str = f'{{"thinking": "{long_thinking}", "plan": "test", "steps": []}}'
    result = parse_agent_response(json_str)
    assert result.parse_success is True
    assert len(result.parsed_data["thinking"]) <= 2000
    print("[OK] test_thinking_truncated")


def test_plan_truncated():
    """Test: plan se trunca a 2000 chars"""
    long_plan = "x" * 3000
    json_str = f'{{"thinking": "test", "plan": "{long_plan}", "steps": []}}'
    result = parse_agent_response(json_str)
    assert result.parse_success is True
    assert len(result.parsed_data["plan"]) <= 2000
    print("[OK] test_plan_truncated")


if __name__ == "__main__":
    print("=" * 50)
    print("Ejecutando tests de agent_parser.py")
    print("=" * 50)
    
    tests = [
        test_json_pure,
        test_json_in_markdown,
        test_empty_steps,
        test_no_steps_field,
        test_invalid_json,
        test_free_text,
        test_multiple_steps_rejected,
        test_missing_action,
        test_empty_action,
        test_missing_args,
        test_step_not_dict,
        test_empty_response,
        test_whitespace_only,
        test_json_with_text_before,
        test_json_with_text_after,
        test_helper_functions,
        test_thinking_truncated,
        test_plan_truncated,
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            test()
            passed += 1
        except AssertionError as e:
            print(f"[FAIL] {test.__name__}: {e}")
            failed += 1
        except Exception as e:
            print(f"[FAIL] {test.__name__}: EXCEPTION: {e}")
            failed += 1
    
    print("=" * 50)
    print(f"Resultados: {passed} passed, {failed} failed")
    print("=" * 50)
    
    sys.exit(0 if failed == 0 else 1)
