"""GBNF grammar generator for Violeta agent mode.

Generates a grammar that constrains the model output to valid agent JSON.
The grammar is built dynamically from AGENT_TOOLS — if a tool is added,
the grammar admits it automatically.

Usage:
    from .agent_grammar import generate_agent_grammar
    grammar = generate_agent_grammar()
"""

import json


def _escape_gbnf_string(s: str) -> str:
    """Escape a string for use inside GBNF quoted terminals."""
    return s.replace("\\", "\\\\").replace('"', '\\"')


def generate_agent_grammar(tool_names: list = None) -> str:
    """Generate a GBNF grammar that constrains output to valid agent JSON.

    The grammar enforces:
    - Top-level object with "thinking", "plan", "steps"
    - steps is either [] or exactly 1 step
    - step.action is one of the actual AGENT_TOOLS names
    - step.args is an object
    - step.reason is a string

    Args:
        tool_names: List of valid tool names. If None, imports from agent_mode.
    """
    if tool_names is None:
        from .agent_mode import herramientas_todas
        tool_names = [t["name"] for t in herramientas_todas()]

    # Build the action alternation: "fs_list" | "fs_read" | ...
    action_alts = " | ".join(f'"{_escape_gbnf_string(name)}"' for name in tool_names)

    grammar = f"""root ::= "{{" ws "\\"thinking\\"" ws ":" ws string ws "," ws "\\"plan\\"" ws ":" ws string ws "," ws "\\"steps\\"" ws ":" ws steps ws "}}"
steps ::= "[]" | "[" ws step ws "]"
step ::= "{{" ws "\\"action\\"" ws ":" ws action ws "," ws "\\"args\\"" ws ":" ws object ws "," ws "\\"reason\\"" ws ":" ws string ws "}}"
action ::= {action_alts}
string ::= "\\"" chars "\\""
chars ::= char* 
char ::= [^"\\\\\\x00-\\x1f] | "\\\\" ["\\\\\\"bfnrt] | "\\\\" "u" hex hex hex hex
hex ::= [0-9a-fA-F]
object ::= "{{" ws "}}" | "{{" ws kvpair ws "}}"
kvpair ::= "\\"\\" key "\\"\\"" ws ":" ws value
key ::= [a-zA-Z_][a-zA-Z0-9_]*
value ::= string | number | "true" | "false" | "null" | object | array
array ::= "[" ws "]" | "[" ws value (ws "," ws value)* ws "]"
number ::= "-"? ("0" | [1-9] [0-9]*) ("." [0-9]+)? ([eE] [+-]? [0-9]+)?
ws ::= [ \\t\\n\\r]*"""

    return grammar


def get_tool_names() -> list:
    """Return the list of valid tool names from AGENT_TOOLS."""
    from .agent_mode import herramientas_todas
    return [t["name"] for t in herramientas_todas()]


if __name__ == "__main__":
    print(generate_agent_grammar())
