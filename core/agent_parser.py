"""Parser robusto para respuestas del modelo en modo agente.

Convierte la respuesta textual del modelo en una estructura de agente válida.

Responsabilidades:
- Extraer JSON de respuestas que pueden contener markdown, texto libre, o JSON puro.
- Validar estructura básica del schema.
- Devolver resultado estructurado con parse_success, parsed_data, error, raw_content.
- NO valida seguridad de tools (eso corresponde al validator).
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, Optional, Tuple


# Estructura de resultado del parser
class ParseResult:
    """Resultado del parseo de una respuesta del modelo."""
    
    __slots__ = ('parse_success', 'parsed_data', 'error', 'raw_content', 'raw_used')
    
    def __init__(
        self,
        parse_success: bool,
        parsed_data: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None,
        raw_content: str = "",
        raw_used: bool = False,
    ):
        self.parse_success = parse_success
        self.parsed_data = parsed_data or {}
        self.error = error
        self.raw_content = raw_content
        self.raw_used = raw_used
    
    def to_dict(self) -> dict:
        return {
            "parse_success": self.parse_success,
            "parsed_data": self.parsed_data,
            "error": self.error,
            "raw_content": self.raw_content[:500] if self.raw_content else "",
            "raw_used": self.raw_used,
        }


def _sanitize_json_backslashes(text: str) -> str:
    r"""Sanea backslashes invalidos en strings JSON.
    
    El modelo a veces genera paths como C:\AI\test.py en lugar de C:\\AI\\test.py.
    Esta funcion escapa los backslashes simples dentro de strings JSON.
    
    Nota: Los paths deberian usar / en lugar de \. Esta funcion es un fallback
    para cuando el modelo no sigue esa convencion.
    """
    
    # Escapes validos en JSON (el segundo caracter)
    valid_escape_chars = set('ntrbf/"\\u')
    
    result = []
    i = 0
    in_string = False
    
    while i < len(text):
        char = text[i]
        
        # Detectar inicio/fin de string JSON (comillas dobles no escapadas)
        if char == '"' and (i == 0 or text[i-1] != '\\'):
            in_string = not in_string
            result.append(char)
            i += 1
            continue
        
        if in_string and char == '\\' and i + 1 < len(text):
            next_char = text[i + 1]
            
            if next_char == '\\':
                # Backslash ya escapado (\\), conservar tal cual
                result.append('\\')
                result.append('\\')
                i += 2
                continue
            elif next_char in valid_escape_chars:
                # Escape valido (como \n, \t, \"), conservar
                result.append(char)
                result.append(next_char)
                i += 2
                continue
            else:
                # Escape invalido (como \A, \I), convertir a \\
                result.append('\\')
                result.append('\\')
                result.append(next_char)
                i += 2
                continue
        
        result.append(char)
        i += 1
    
    return ''.join(result)


def parse_agent_response(content: str) -> ParseResult:
    """Extrae y valida el JSON de la respuesta del modelo.
    
    Estrategia:
    1. Intenta JSON puro
    2. Intenta JSON dentro de bloque markdown ```json ... ```
    3. Intenta JSON balanceado { ... }
    4. Si nada funciona, devuelve error estructurado
    
    Nunca ejecuta contenido ambiguo.
    """
    if not content or not content.strip():
        return ParseResult(
            parse_success=False,
            error="Respuesta vacía del modelo",
            raw_content=content or "",
        )
    
    text = content.strip()
    
    # 0) Sanear backslashes inválidos en paths de Windows
    text = _sanitize_json_backslashes(text)
    
    # 1) Intenta JSON puro (más estricto)
    result = _try_json_pure(text)
    if result is not None:
        return result
    
    # 2) Intenta JSON dentro de bloque markdown
    result = _try_json_in_markdown(text)
    if result is not None:
        return result
    
    # 3) Intenta JSON balanceado
    result = _try_json_balanced(text)
    if result is not None:
        return result
    
    # 4) Fallback: no se pudo parsear
    return ParseResult(
        parse_success=False,
        error="No se pudo extraer JSON válido de la respuesta",
        raw_content=text,
    )


def _try_json_pure(text: str) -> Optional[ParseResult]:
    """Intenta parsear el texto como JSON puro."""
    if not text.startswith("{"):
        return None
    
    try:
        obj = json.loads(text)
        validated, error = _validate_schema(obj)
        if validated is not None:
            return ParseResult(
                parse_success=True,
                parsed_data=validated,
                raw_content=text,
            )
        return ParseResult(
            parse_success=False,
            error=f"Schema inválido: {error}",
            raw_content=text,
        )
    except json.JSONDecodeError as e:
        return None


def _try_json_in_markdown(text: str) -> Optional[ParseResult]:
    """Intenta extraer JSON de bloques markdown ```json ... ```."""
    # Patrón para bloques markdown con json
    patterns = [
        r'```json\s*\n?\s*(\{.*?\})\s*\n?\s*```',
        r'```\s*\n?\s*(\{.*?\})\s*\n?\s*```',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.DOTALL)
        if match:
            try:
                obj = json.loads(match.group(1))
                validated, error = _validate_schema(obj)
                if validated is not None:
                    return ParseResult(
                        parse_success=True,
                        parsed_data=validated,
                        raw_content=text,
                    )
                # Schema failed - return specific error, not None
                return ParseResult(
                    parse_success=False,
                    error=f"JSON válido pero schema inválido: {error}",
                    raw_content=text,
                )
            except json.JSONDecodeError:
                continue
    
    return None


def _try_json_balanced(text: str) -> Optional[ParseResult]:
    """Busca JSON balanceado { ... } en el texto."""
    start = text.find("{")
    if start == -1:
        return None
    
    depth = 0
    in_string = False
    escape_next = False
    
    for i in range(start, len(text)):
        char = text[i]
        
        if escape_next:
            escape_next = False
            continue
        
        if char == "\\" and in_string:
            escape_next = True
            continue
        
        if char == '"' and not escape_next:
            in_string = not in_string
            continue
        
        if in_string:
            continue
        
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                candidate = text[start:i + 1]
                try:
                    obj = json.loads(candidate)
                    validated, error = _validate_schema(obj)
                    if validated is not None:
                        return ParseResult(
                            parse_success=True,
                            parsed_data=validated,
                            raw_content=text,
                        )
                except json.JSONDecodeError:
                    pass
                break
    
    return None


def _validate_schema(obj: Any) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    """Valida que el objeto tenga la estructura esperada del agente.
    
    Retorna (dict_validado, None) si es válido, o (None, error_msg) si no lo es.
    """
    if not isinstance(obj, dict):
        return None, "El objeto no es un diccionario"
    
    #thinking y plan son opcionales pero deben ser strings si existen
    thinking = str(obj.get("thinking", ""))[:2000]
    plan = str(obj.get("plan", ""))[:2000]
    # Lo que el modelo quiere DECIRLE al usuario, separado de lo que piensa.
    respuesta = str(obj.get("respuesta", ""))[:4000]
    
    # steps debe existir y ser lista
    steps = obj.get("steps")
    if steps is None:
        # Permitir sin steps (tarea completada implícita)
        steps = []
    elif not isinstance(steps, list):
        return None, "El campo 'steps' no es una lista"
    
    # Validar longitud: 0 o 1 step máximo
    if len(steps) > 1:
        return None, f"Devolviste {len(steps)} steps, devuelve exactamente 1"
    
    # Validar cada step
    for i, step in enumerate(steps):
        if not isinstance(step, dict):
            return None, f"Step {i} no es un diccionario"
        if not isinstance(step.get("action"), str):
            return None, f"Step {i} no tiene 'action' válido"
        if not step["action"].strip():
            return None, f"Step {i} tiene 'action' vacío"
        if not isinstance(step.get("args", {}), dict):
            return None, f"Step {i} tiene 'args' que no es diccionario"
        if not isinstance(step.get("reason", ""), str):
            return None, f"Step {i} tiene 'reason' que no es string"
        # Asegurar que args exista como dict
        if "args" not in step:
            step["args"] = {}
    
    return {
        "thinking": thinking,
        "plan": plan,
        "respuesta": respuesta,
        "steps": steps,
        "raw": False,
    }, None


def is_task_complete(parsed: Dict[str, Any]) -> bool:
    """Determina si la tarea está completa basándose en la respuesta parseada."""
    steps = parsed.get("steps", [])
    return len(steps) == 0


def get_step(parsed: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Obtiene el primer (y único) step del plan, si existe."""
    steps = parsed.get("steps", [])
    if not steps:
        return None
    return steps[0]


def get_thinking(parsed: Dict[str, Any]) -> str:
    """Obtiene el thinking del plan."""
    return parsed.get("thinking", "")


def get_plan(parsed: Dict[str, Any]) -> str:
    """Obtiene la descripción del plan."""
    return parsed.get("plan", "")
