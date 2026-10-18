"""Bloque de capacidades autoGENERADO para Violeta.

Lee AGENT_TOOLS y las carpetas del usuario en runtime para generar el texto
que le dice a Violeta QUÉ PUEDE HACER. Un solo sitio, sin hardcodeo.
"""
from __future__ import annotations

from .agent_mode import herramientas_todas, CWD_POR_DEFECTO
from .filesystem import raices


# La carpeta personal de verdad, preguntada al sistema y no deducida de nada.
# Vive aquí y la usa el bloque del AGENTE (core/agent_mode.build_tools_block);
# en el del chat no pinta nada —el chat no toca archivos— y ahí sólo costaría
# tokens en cada mensaje. Se calcula una vez: no cambia mientras el proceso viva.
HOGAR = str(__import__("pathlib").Path.home())


def build_capabilities_block(cwd: str = CWD_POR_DEFECTO) -> str:
    """Genera el bloque de capacidades que Violeta asume como suyas.
    
    Está redactado en primera persona para que el modelo lo incorpore
    a su identidad: "yo puedo hacer esto".
    """
    # En el chat NO hacen falta las firmas de los argumentos: solo saber que la
    # capacidad existe, para no negarla. Los detalles los recibe el loop del
    # agente por separado, en build_tools_block. Meterlos aquí era duplicar
    # medio contrato en el prompt que se procesa ANTES de escribir la primera
    # letra, y eso son segundos de espera en cada mensaje.
    todas = herramientas_todas()
    con_permiso = [t["name"] for t in todas if t["requires_confirm"]]
    libres = [t["name"] for t in todas if not t["requires_confirm"]]
    raices_txt = ", ".join(str(r) for r in raices())

    return "\n".join([
        "TUS CAPACIDADES (esto es la verdad sobre ti, sale de tu propio código):",
        "",
        f"  Sin pedir permiso: {', '.join(libres)}",
        f"  Pidiendo permiso a Alfa: {', '.join(con_permiso)}",
        "",
        f"  Trabajas dentro de: {raices_txt}",
        f"  Estás ahora en: {cwd}",
        "",
        "  Tienes memoria persistente entre sesiones: recuerdas a Alfa, vuestros",
        "  proyectos y lo que hicisteis antes. Puedes leer sesiones anteriores.",
        "",
        "  Si te piden leer, escribir, buscar o ejecutar algo, NO digas que no",
        "  puedes: tienes cómo hacerlo (ver el bloque [AGENTE] más abajo).",
        "",
        "  Si tu memoria dice que NO puedes algo que aparece aquí arriba, tu",
        "  memoria está equivocada: ignórala. Y nunca guardes en memoria tus",
        "  propias limitaciones.",
    ])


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
