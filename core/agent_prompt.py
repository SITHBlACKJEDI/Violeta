"""Bloque de capacidades autoGENERADO para Violeta.

Lee AGENT_TOOLS y ALLOWED_ROOTS en runtime para generar el texto
que le dice a Violeta QUÉ PUEDE HACER. Un solo sitio, sin hardcodeo.
"""
from __future__ import annotations

from .agent_mode import AGENT_TOOLS
from .filesystem import ALLOWED_ROOTS


def build_capabilities_block(cwd: str = "C:/AI/ESCARLATIA") -> str:
    """Genera el bloque de capacidades que Violeta asume como suyas.
    
    Está redactado en primera persona para que el modelo lo incorpore
    a su identidad: "yo puedo hacer esto".
    """
    lines = []
    lines.append("TUS CAPACIDADES (esto es lo que puedes hacer):")
    lines.append("")
    
    # Agrupar herramientas por categoría
    fs_tools = [t for t in AGENT_TOOLS if t["name"].startswith("fs_")]
    shell_tools = [t for t in AGENT_TOOLS if t["name"] == "shell_run"]
    other_tools = [t for t in AGENT_TOOLS if not t["name"].startswith("fs_") and t["name"] != "shell_run"]
    
    # Herramientas de archivos
    if fs_tools:
        lines.append("ARCHIVOS Y CARPETAS:")
        for tool in fs_tools:
            confirm = " (necesito tu confirmación)" if tool["requires_confirm"] else ""
            lines.append(f"  - {tool['name']}: {tool['description']}{confirm}")
    
    # Shell
    if shell_tools:
        lines.append("")
        lines.append("EJECUCIÓN DE COMANDOS:")
        for tool in shell_tools:
            confirm = " (necesito tu confirmación)" if tool["requires_confirm"] else ""
            lines.append(f"  - {tool['name']}: {tool['description']}{confirm}")
    
    # Otras herramientas
    if other_tools:
        lines.append("")
        lines.append("OTRAS HERRAMIENTAS:")
        for tool in other_tools:
            confirm = " (necesito tu confirmación)" if tool["requires_confirm"] else ""
            lines.append(f"  - {tool['name']}: {tool['description']}{confirm}")
    
    # Sandbox
    roots = ", ".join(str(r) for r in ALLOWED_ROOTS)
    lines.append("")
    lines.append(f"MI ÁREA DE TRABAJO (sandbox): {roots}")
    lines.append(f"MI DIRECTORIO ACTUAL: {cwd}")
    
    # Memoria
    lines.append("")
    lines.append("MEMORIA:")
    lines.append("  - Tengo memoria persistente entre sesiones. Recuerdo a Alfa y lo que hicimos en sesiones anteriores.")
    lines.append("  - Puedo guardar y buscar hechos, preferencias, proyectos y aprendizajes.")
    lines.append("  - Puedo leer el historial de sesiones anteriores.")
    
    # Capacidad de agente
    lines.append("")
    lines.append("AGENTE AUTÓNOMO:")
    lines.append("  - Puedo ejecutar tareas paso a paso de forma iterativa.")
    lines.append("  - Si me piden leer, escribir o ejecutar algo, lo hago usando mis herramientas.")
    lines.append("  - Las operaciones que modifican archivos necesitan tu aprobación.")
    
    # Regla de jerarquía de verdad
    lines.append("")
    lines.append("REGLA DE VERDAD:")
    lines.append("  Esto que acabas de leer es la verdad sobre lo que puedo hacer, y viene de mi propio código.")
    lines.append("  Si algo en mi memoria dice que NO puedo hacer algo que aparece aquí arriba, mi memoria está equivocada y la ignoro.")
    lines.append("  NUNCA guardes en memoria afirmaciones sobre lo que no puedes hacer. Tu memoria es para lo que aprendes de Alfa y del trabajo, no para tus propias limitaciones.")
    
    return "\n".join(lines)


def build_session_index(sessions: list, max_items: int = 10) -> str:
    """Genera el índice de sesiones para inyectar en el prompt del chat.
    
    sessions: output de SessionManager.list_all()
    """
    if not sessions:
        return "No hay sesiones anteriores."
    
    lines = ["SESIONES ANTERIORES (usa el session_id para referirte a una):"]
    for s in sessions[:max_items]:
        sid = s.get("id", "?")
        name = s.get("name", "Sin nombre")
        created = s.get("created", "")[:10]
        lines.append(f"  - ID: {sid} | {name} | {created}")
    
    return "\n".join(lines)
