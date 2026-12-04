"""Modo agente de Violeta — recibe instrucciones en lenguaje natural,
planifica con el modelo, ejecuta paso a paso pidiendo confirmación cuando hace falta.

Inspirado en Claude Code / OpenCode / Hermes Agent.
"""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

from .filesystem import (
    list_dir, read_file, write_file, edit_file, mkdir, delete as fs_delete, search_files,
    is_path_allowed,
)
from .shell import run_command, ALLOWED_COMMANDS
from .agent_parser import parse_agent_response as parse_agent_response_v2, ParseResult


_DEFAULT_DATA_DIR = Path(__file__).parent.parent / "data"


def _agent_state_file() -> Path:
    """Resuelve el path de agent_state respetando VIOLETA_DATA_DIR."""
    return Path(os.environ.get("VIOLETA_DATA_DIR", str(_DEFAULT_DATA_DIR))) / "agent_state.json"


# Variable parcheable por tests (test_agent_mode.py usa patch.object sobre esto)
AGENT_STATE_FILE = None


# LA MEMORIA DE UNA CORRIDA VIVE EN SU CARPETA, y solo la ve su hilo.
#
# Operiva, 17 de septiembre de 2026: dos agentes compartiendo directorio
# compartieron memoria y uno acabo creyendose el otro. Aqui el bucle guardaba
# SIEMPRE archivos leidos, decisiones y bugs en el agent_state.json de Alfa:
# una corrida de Gauntlet habria escrito en la memoria de la Violeta de dia, y
# la de dia habria leido «decisiones» tomadas de noche en otro workspace.
# «La identidad de un agente se sostiene con un directorio propio.»
import threading as _hilo_local

_ESTADO_CORRIDA = _hilo_local.local()


def fijar_estado_corrida(ruta: str) -> None:
    _ESTADO_CORRIDA.ruta = Path(ruta)


def soltar_estado_corrida() -> None:
    if hasattr(_ESTADO_CORRIDA, "ruta"):
        del _ESTADO_CORRIDA.ruta


def _state_file() -> Path:
    """La corrida de este hilo si la hay; si no, AGENT_STATE_FILE parcheado; si no, el de siempre."""
    corrida = getattr(_ESTADO_CORRIDA, "ruta", None)
    if corrida is not None:
        return corrida
    return AGENT_STATE_FILE if AGENT_STATE_FILE is not None else _agent_state_file()


# DONDE TRABAJA VIOLETA RECIEN INSTALADA: donde esté ella.
#
# Aquí había `"C:/AI/ESCARLATIA"` escrito a pelo, en siete sitios entre este
# módulo, `core/agent.py` y `server.py`. Es una carpeta de la máquina de Alfa.
#
# ENCONTRADO EL 17 DE OCTUBRE DE 2026, clonando el repo en limpio antes de
# pasárselo a Marc: en el clon Violeta se presentaba diciendo «Estás ahora en:
# C:/AI/ESCARLATIA». En su portátil —o en la DGX de la empresa, que además es
# Linux— esa ruta no existe. Y como `data/agent_state.json` no se versiona,
# una instalación nueva cae SIEMPRE en ese respaldo.
#
# Lo que vería quien la estrena: una herramienta que no encuentra su propio
# proyecto.
#
# Mismo fallo que el respaldo `qwen3-coder:30b` de septiembre con otra cara —un
# dato de ESTA máquina metido en el código— y la regla que quedó escrita
# entonces vale igual: el código no opina sobre el disco de nadie.
CWD_POR_DEFECTO = str(Path(__file__).resolve().parent.parent)


def load_agent_state() -> dict:
    sf = _state_file()
    if sf.exists():
        try:
            state = json.loads(sf.read_text(encoding="utf-8"))
            if "agent_memory" not in state:
                state["agent_memory"] = _default_agent_memory()
            return state
        except Exception:
            pass
    return {"cwd": CWD_POR_DEFECTO, "history": [],
            "agent_memory": _default_agent_memory()}


def _default_agent_memory() -> dict:
    return {
        "files_read": [],
        "files_edited": [],
        "decisions": [],
        "open_tasks": [],
        "discovered_bugs": [],
    }


def save_agent_state(state: dict):
    sf = _state_file()
    sf.parent.mkdir(parents=True, exist_ok=True)
    sf.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def append_history_entry(instruction: str, cwd: str, steps: int = 0, plan: str = None) -> dict:
    """Añade una entrada al historial RECARGANDO el estado desde disco.

    Recargar es obligatorio: el loop escribe agent_memory mientras corre, así que
    guardar una copia del estado cargada antes del loop la borraría.
    """
    state = load_agent_state()
    entry = {
        "instruction": instruction,
        "cwd": cwd,
        "steps": steps,
        "timestamp": datetime.now().isoformat(),
    }
    if plan is not None:
        entry["plan"] = plan
    state.setdefault("history", []).append(entry)
    state["history"] = state["history"][-50:]
    save_agent_state(state)
    return state


# Nombres con los que el modelo intenta hablarle a Alfa. No son herramientas:
# son la forma de terminar diciendo algo. Los tres primeros salieron del
# registro real, inventados por el modelo cuando no encontraba como responder.
HABLAR = {"responder", "respuesta", "informar", "decir", "contestar",
          # En ingles tambien: el modelo piensa en ingles por dentro y
          # sale con `respond` aunque el contrato este en español.
          "respond", "answer", "reply", "say", "inform", "message",
          # Preguntarle algo a Alfa tambien es terminar hablando.
          "preguntar", "ask"}

# Cuantas repeticiones se le aguantan a un modelo antes de cortar la tanda.
#
# EL 12 DE OCTUBRE DE 2026, probando que modelos de nube sirven para modo
# agente, `nemotron-3-super:cloud` gasto 26 pasos y 5 minutos 28 releyendo el
# mismo fichero. Violeta LO VIO --la deteccion existe desde el 1 de septiembre
# y disparo ocho veces-- y se limito a meterle un aviso en el historial. Un
# aviso que el modelo ignora no es una guarda: es un comentario.
#
# TRES, NO UNO. A la primera un modelo decente se corrige solo, y cortar ahi
# castigaria a los buenos. A la tercera ya no se corrige, y cada vuelta mas es
# una llamada pagada de los creditos de Alfa y un minuto suyo.
TOPE_REPETIDOS = 3

# === DEFINICIÓN DE HERRAMIENTAS (declaradas al modelo) ===
AGENT_TOOLS = [
    {
        "name": "fs_list",
        "description": ("Lista un directorio. El resultado ya viene CONTADO: "
                        "no cuentes tu, usa el numero que te da. Y cada nombre "
                        "va entre comillas porque una carpeta puede llevar "
                        "espacios: \"APPS STUDIOS CURSO\" es UNA, no tres."),
        "args": {"path": "ruta ABSOLUTA, ej: C:/AI (dentro del sandbox)"},
        "requires_confirm": False,
    },
    {
        "name": "fs_read",
        "description": "Lee el contenido de un archivo de texto.",
        "args": {"path": "string", "start_line": "int opcional", "max_lines": "int opcional (default 500)"},
        "requires_confirm": False,
    },
    {
        "name": "fs_search",
        "description": ("Busca ARCHIVOS por nombre dentro de un directorio. Solo "
                        "nombres de archivo, no contenido ni informacion: para "
                        "saber algo del mundo es web_buscar."),
        "args": {"path": "string", "pattern": "string", "max_results": "int opcional"},
        "requires_confirm": False,
    },
    {
        "name": "fs_cwd",
        "description": "Devuelve el directorio de trabajo actual del agente.",
        "args": {},
        "requires_confirm": False,
    },
    {
        "name": "fs_mkdir",
        "description": ("Crea un directorio. La ruta tiene que ser ABSOLUTA: si "
                        "pones solo el nombre acaba colgando del directorio de "
                        "trabajo, que casi nunca es donde Alfa queria. Si te "
                        "dice 'crea una carpeta ahi', 'ahi' es la ruta que "
                        "acabas de listar, no tu cwd."),
        "args": {"path": "ruta ABSOLUTA, ej: C:/AI/MiCarpeta"},
        "requires_confirm": True,
    },
    {
        "name": "fs_write",
        "description": ("Crea o sobrescribe un archivo. Ruta ABSOLUTA: con una "
                        "relativa el archivo acaba en el directorio de trabajo "
                        "y no donde Alfa lo pidio."),
        "args": {"path": "ruta ABSOLUTA", "content": "string"},
        "requires_confirm": True,
    },
    {
        "name": "fs_edit",
        "description": "Edita un archivo reemplazando un fragmento exacto por otro.",
        "args": {"path": "string", "old_text": "string", "new_text": "string", "replace_all": "bool opcional"},
        "requires_confirm": True,
    },
    {
        "name": "fs_delete",
        "description": "Borra un archivo o directorio. IRREVERSIBLE.",
        "args": {"path": "string"},
        "requires_confirm": True,
    },
    {
        "name": "biblio_buscar",
        "description": "Busca en la biblioteca de Alfa: links, rutas, fragmentos de código y notas que él ha guardado. Úsala cuando pregunte dónde tenía algo.",
        "args": {"consulta": "string (texto o etiqueta; vacío devuelve todo)"},
        "requires_confirm": False,
    },
    {
        "name": "biblio_guardar",
        "description": "Guarda algo en la biblioteca de Alfa para encontrarlo después. Úsala cuando te pida recordar un link, una ruta o un fragmento.",
        "args": {"titulo": "string", "tipo": "link|nota|codigo|ruta|api|guia",
                 "contenido": "string", "etiquetas": "lista de strings opcional"},
        "requires_confirm": True,
    },
    {
        "name": "web_buscar",
        "description": ("Busca INFORMACION fuera de esta maquina. Es la que se usa "
                        "cuando Alfa dice 'busca' y lo que sigue no es un archivo "
                        "suyo. No confundir con fs_search, que solo busca nombres "
                        "de archivo en su disco.\n"
                        "TIENES VARIAS FUENTES: si en una no encuentras, PRUEBA "
                        "OTRA antes de rendirte.\n"
                        "  marginalia  buscador web, lo general y lo tecnico\n"
                        "  wikipedia   enciclopedia (que es algo, quien fue alguien)\n"
                        "  codigo      Stack Overflow: dudas de programacion\n"
                        "  repos       GitHub: proyectos y librerias\n"
                        "  papers      arXiv: articulos cientificos\n"
                        "  paquete     PyPI: version exacta de un paquete Python\n"
                        "Sin 'fuente' las prueba en cadena. Con web_fuentes ves "
                        "todas y cuales estan configuradas."),
        "args": {"consulta": "string",
                 "fuente": "vacio para automatico, o una de la lista de arriba",
                 "maximo": "int opcional (1-10, por defecto 5)"},
        "requires_confirm": False,
    },
    {
        "name": "web_fuentes",
        "description": ("Que fuentes tienes para buscar, para que sirve cada una y "
                        "cuales estan configuradas. Miralo cuando en una fuente no "
                        "encuentres algo, para saber donde mas puedes probar."),
        "args": {},
        "requires_confirm": False,
    },
    {
        "name": "web_cambio",
        "description": ("Cuanto vale una cosa en otra, HOY y exacto: divisas, "
                        "ORO y PLATA, y cripto. 'a cuanto esta el dolar' -> "
                        "de=USD a=COP. 'el XAUUSD' o 'el precio del oro' -> "
                        "de=XAU a=USD. Bitcoin -> de=BTC a=USD. Tambien XAG "
                        "plata, XPT platino, XPD paladio, ETH, SOL, XRP, DOGE. "
                        "Esto NO se busca: se consulta, y sale el numero de "
                        "verdad. No la llames sin 'de' y 'a'."),
        "args": {"de": "USD | XAU | BTC ...", "a": "COP | USD ...",
                 "cantidad": "numero opcional"},
        "requires_confirm": False,
    },
    {
        "name": "web_noticias",
        "description": ("Titulares de hoy sobre un tema, o los generales si no se "
                        "dice tema. Para actualidad usa esto: buscar no sirve, "
                        "porque el buscador no indexa noticias de hoy."),
        "args": {"tema": "string opcional", "maximo": "int opcional"},
        "requires_confirm": False,
    },
    {
        "name": "web_tiempo",
        "description": "Que tiempo hace en un sitio, ahora mismo.",
        "args": {"lugar": "Bogota, Madrid, Medellin..."},
        "requires_confirm": False,
    },
    {
        "name": "web_leer",
        "description": ("Abre una pagina de internet y devuelve su texto. Usala "
                        "despues de web_buscar para leer un resultado, o cuando "
                        "Alfa te de una direccion."),
        "args": {"url": "string (http o https)", "max_chars": "int opcional"},
        "requires_confirm": False,
    },
    {
        "name": "bitacora_ver",
        "description": ("Mira tu propia bitacora de fallos: que se te ha roto, "
                        "por que y cuando. Usala cuando Alfa pregunte que falla, "
                        "o antes de tocar tu propio codigo."),
        "args": {"donde": "agente|chat|vacio para todo"},
        "requires_confirm": False,
    },
    {
        "name": "tareas_ver",
        "description": "Mira el tablero de tareas de Alfa: que tiene pendiente y que ya hizo. Usala cuando pregunte que le queda por hacer.",
        "args": {"solo": "pendientes|hechas|vacio para todas", "etiqueta": "string opcional"},
        "requires_confirm": False,
    },
    {
        "name": "tareas_crear",
        "description": "Anade una tarea al tablero de Alfa. Usala cuando te pida apuntar algo que tiene que hacer.",
        "args": {"texto": "string", "prioridad": "alta|normal|baja",
                 "etiquetas": "lista de strings opcional"},
        "requires_confirm": True,
    },
    {
        "name": "shell_run",
        "description": f"Ejecuta un comando de shell. Whitelist: {sorted(ALLOWED_COMMANDS)}. NO usar rm/del/format.",
        "args": {"command": "string (ej: 'git status', 'python script.py', 'pip list')", "cwd": "string opcional"},
        "requires_confirm": True,
    },
    {
        "name": "python_run",
        "description": ("Escribe codigo Python y lo ejecuta. Para lo que "
                        "ninguna herramienta sabe hacer: calcular, contar, "
                        "ordenar, cruzar dos listas, convertir un formato, "
                        "leer un CSV. Antes de decir 'no puedo', mira si se "
                        "resuelve con cinco lineas de codigo.\n"
                        "La ULTIMA linea, si es una expresion, te devuelve su "
                        "valor sin necesidad de print: escribe "
                        "'sum(d)/len(d)' y ya. Si falla, te vuelve la traza "
                        "entera para que corrijas y lo intentes otra vez."),
        "args": {"codigo": "el codigo Python, tal cual",
                 "limite": "segundos opcional (30 por defecto)"},
        "requires_confirm": True,
    },
    {
        "name": "avisar",
        "description": ("Cuelga un aviso en la franja de encima de donde Alfa "
                        "escribe, que es el sitio mas visible. Para lo que "
                        "tiene que ver AUNQUE NO ESTE MIRANDO el chat: que "
                        "terminaste algo largo, que encontraste un problema, "
                        "que un dato que vigilaba cambio. No la uses para "
                        "contestarle --eso es 'responder'--: un aviso es para "
                        "lo que sigue importando cuando la conversacion pasa."),
        "args": {"texto": "corto, se lee de un vistazo",
                 "tipo": "info | aviso | alerta | violeta",
                 "titulo": "opcional, dos o tres palabras"},
        "requires_confirm": False,
    },
    {
        "name": "skill_ver",
        "description": ("Que habilidades tienes aprendidas y para que sirve "
                        "cada una. Una habilidad es un procedimiento que Alfa "
                        "te enseño por escrito, no una herramienta."),
        "args": {},
        "requires_confirm": False,
    },
    {
        "name": "skill_crear",
        "description": ("Aprender un procedimiento y guardarlo para siempre. "
                        "Usala cuando Alfa te explique COMO quiere que hagas "
                        "algo y tenga pinta de repetirse: 'cuando revises "
                        "codigo, hazlo asi', 'mis informes van siempre con "
                        "este formato'. No es para guardar datos —eso es "
                        "biblio_guardar—: es para guardar una FORMA DE HACER."),
        "args": {"nombre": "corto y con guiones, ej: revisar-codigo",
                 "descripcion": "una linea: para que sirve",
                 "instrucciones": "los pasos, tal como los seguirias",
                 "disparadores": "palabras que la activan, separadas por comas"},
        "requires_confirm": True,
    },
    {
        "name": "mcp_servidores",
        "description": ("Que servidores MCP tienes enchufados y que "
                        "herramientas te dan. Usala si te preguntan de que "
                        "eres capaz, o si buscas una herramienta y no la "
                        "encuentras entre las tuyas."),
        "args": {},
        "requires_confirm": False,
    },
]


def _registro_buscar(nombre: str):
    """La herramienta del registro nuevo, o None si aún vive en las cadenas.

    Es el puente de la migración (REINGENIERIA.md §1): lo que ya está en
    `core/herramientas/` se despacha por ahí; lo que no, sigue por los `elif`
    de siempre. Cuando el registro tenga las 22, las cadenas se borran.
    """
    try:
        from . import herramientas as _reg
        from .herramientas import propias  # noqa: F401  (registra al importar)
        return _reg.buscar(nombre)
    except Exception:
        return None


_POR_DEFECTO = "Alfa"
_NOMBRE = re.compile(r"\{usuario\}|\bAlfa\b")


def a_quien_le_hablo() -> str:
    """Como se llama quien esta usando Violeta ahora mismo.

    EL 3 DE DICIEMBRE DE 2026 ENTRO UNA SEGUNDA PERSONA: la hija de Alfa, a
    usarla de secretaria desde otro ordenador de la casa. Y ese dia se midio
    que 24 de las 40 descripciones de herramientas decian «Alfa» --y esas las
    lee el modelo en cada vuelta--, asi que a ella le habria hablado de «el
    tablero de Alfa».

    NO SE CONSTRUYO NADA NUEVO PARA ESTO. `core/memory.py` ya tenia
    `set_user_name`, `get_user_name`, perfiles por persona y `current_user`
    desde hacia meses... y nadie fuera de ese archivo los llamaba nunca. El
    nombre no llegaba ni al prompt ni a las herramientas. Era, otra vez, «la
    pieza esta construida y no esta enchufada». Esto es el enchufe.

    Nunca lanza: una memoria rota no puede dejar a Violeta sin descripciones,
    que son lo unico que le dice al modelo que una herramienta existe. Si algo
    falla, el nombre de siempre.
    """
    # PRIMERO LO QUE DIGA ESTA PETICION. Con dos personas contra la misma
    # Violeta --Alfa en su escritorio, su hija en el ASUS-- el nombre global
    # de `memory.json` es uno solo y el ultimo en presentarse le cambiaba el
    # nombre al otro. Lo pone el middleware desde la cabecera; ver core/quien.
    try:
        from . import quien as _quien
        de_la_peticion = _quien.actual()
        if de_la_peticion:
            return de_la_peticion
    except Exception:
        pass
    # Y SI NADIE LO DIJO, el de siempre: una instalacion de una sola persona
    # no cambia de comportamiento por esto.
    try:
        from .memory import Memory
        return (Memory().get_user_name() or "").strip() or _POR_DEFECTO
    except Exception:
        return _POR_DEFECTO


def _poner_el_nombre(texto: str, nombre: str) -> str:
    """Sustituye `{usuario}` y el literal «Alfa» por quien de verdad esta.

    CON `replace`, NUNCA CON `format`. Hoy ninguna descripcion lleva llaves
    --lo comprobe, y mi primera prueba daba por hecho que si--, pero el dia
    que alguien meta un ejemplo en JSON, `format` lanzaria KeyError y Violeta
    se quedaria sin esa herramienta sin decir por que.

    El `\\b` del patron es lo que evita destrozar una palabra que empiece por
    Alfa --«alfabeto», «Alfanumerico»--: solo cae la palabra entera.
    """
    if not texto:
        return texto
    # SIN ATAJO para el nombre por defecto: lo escribi asi y dejaba
    # `{usuario}` sin sustituir en la maquina de Alfa, que es justo donde
    # nadie lo habria visto hasta que el modelo leyera esa marca y no
    # significara nada. Sustituir «Alfa» por «Alfa» no cuesta nada.
    return _NOMBRE.sub(nombre, texto)


def herramientas_todas() -> list[dict]:
    """Las suyas más las que le prestan los servidores MCP.

    Las suyas salen de dos sitios mientras dura la migración: el registro
    nuevo manda sobre `AGENT_TOOLS` para las que ya están movidas, y el orden
    se conserva para que el prompt que lee el modelo no cambie de sitio las
    herramientas de un día para otro.

    Las de MCP dependen de lo que haya enchufado en data/mcp.json y de si esos
    servidores están vivos, así que la lista se arma cada vez y no puede ser
    una constante. Si MCP falla entero, se devuelven las suyas: quedarse sin
    las prestadas es una lástima, quedarse sin las propias es quedarse sin
    Violeta.
    """
    propias = list(AGENT_TOOLS)
    try:
        from . import herramientas as _reg
        from .herramientas import propias as _p  # noqa: F401
        nuevas = {d["name"]: d for d in _reg.declaraciones()}
        propias = [nuevas.pop(t["name"], t) for t in AGENT_TOOLS] + list(nuevas.values())
    except Exception:
        pass
    try:
        from .mcp import herramientas as _mcp_herramientas
        todas = propias + _mcp_herramientas()
    except Exception:
        todas = propias

    # EL NOMBRE SE PONE AQUI, QUE ES EL EMBUDO. Las descripciones nacen en dos
    # sitios (`AGENT_TOOLS` y el registro nuevo) y pasan las dos por aqui, asi
    # que es el unico punto donde hace falta tocar: una herramienta que se
    # escriba manana entra sola.
    #
    # Y SE COPIA EL DICCIONARIO. `AGENT_TOOLS` es una constante del modulo: si
    # se le escribe encima, el nombre de la primera persona que entre se queda
    # pegado para toda la vida del proceso --y con dos personas a la vez en la
    # misma Violeta, eso es exactamente el fallo que nadie relacionaria con
    # esto--. Hay una prueba que lo vigila.
    quien = a_quien_le_hablo()
    return [dict(t, description=_poner_el_nombre(t.get("description", ""), quien))
            for t in todas]


def desenvolver_respuesta(texto: str) -> str:
    """Saca la respuesta si el modelo contesto el remate en JSON del contrato.

    El remate se pide en modo conversacional, pero el modelo viene de dar
    varias vueltas devolviendo JSON y a veces sigue en ese molde. El 2026-09-01
    a "en que directorio trabajas" le llego a Alfa
    `{"thinking": "El usuario me pregunto en que directorio est...`.

    Se prefiere `respuesta`, luego `plan`, luego `thinking`. Si no parsea o no
    hay nada util, se devuelve tal cual: mejor un JSON feo que una burbuja
    vacia.
    """
    limpio = (texto or "").strip()

    # EL DIALECTO NATIVO DEL MODELO, fuera del remate. El 21 de septiembre de
    # 2026 una tanda termino con dos `<tool_call><function=Alpha_Everything>`
    # en la respuesta final: un nombre de herramienta que no existe y un
    # formato que Alfa lee como registro real. Import perezoso porque
    # `core.agent` importa este modulo.
    try:
        from .agent import quitar_tool_calls_nativas
        limpio, _n = quitar_tool_calls_nativas(limpio)
        if _n and not limpio.strip():
            limpio = ("Me quede a medias intentando usar otra herramienta. "
                      "Dime si quieres que siga.")
    except Exception:
        pass

    # Quitar la valla de markdown si la trae. El 2026-09-02 a "qué noticias hay
    # hoy" le llegó a Alfa un ```json {"thinking": ...} entero en pantalla.
    if limpio.startswith("```"):
        sin_valla = re.sub(r"^```[a-zA-Z]*\s*", "", limpio)
        sin_valla = re.sub(r"\s*```$", "", sin_valla).strip()
        if sin_valla.startswith("{"):
            limpio = sin_valla

    if not limpio.startswith("{"):
        return texto      # no es el contrato: es una respuesta normal

    # OJO: NO se exige que termine en "}". El techo de tokens corta el JSON a
    # mitad de palabra, y exigirlo hacía que el caso más frecuente —contrato
    # truncado— se devolviera crudo a la cara de Alfa.
    try:
        obj = json.loads(limpio)
    except Exception:
        obj = None

    if isinstance(obj, dict):
        # `mensaje` va dentro de un paso `responder`, que es como el modelo
        # dice las cosas cuando ya ha decidido contestar.
        for paso in (obj.get("steps") or []):
            if isinstance(paso, dict) and paso.get("action") in HABLAR:
                dicho = paso.get("args") or {}
                for campo in ("mensaje", "message", "texto", "respuesta"):
                    valor = str(dicho.get(campo) or "").strip()
                    if valor:
                        return valor
        # `plan` va al FINAL a proposito: describe lo que va a hacer, no la
        # respuesta. El 2026-09-02 a "busca en github" le llego "Resumir los
        # proyectos encontrados, incluyendo su enlace..." como si fuera una
        # contestacion. Se usa solo si no hay nada mejor.
        for campo in ("respuesta", "mensaje", "thinking", "plan"):
            valor = str(obj.get(campo) or "").strip()
            if valor:
                return valor
        return texto

    # JSON roto: se saca a mano lo que se pueda. Un contrato a medias sigue
    # teniendo dentro lo que hay que decir.
    return _sacar_campo(limpio, ("mensaje", "respuesta", "thinking", "plan")) or texto


def _sacar_campo(texto: str, campos) -> str:
    """Saca el valor de un campo aunque el JSON este ROTO.

    El 2026-09-02 el remate devolvio el contrato entero y el techo de tokens lo
    corto a mitad de palabra: no parseaba, y a Alfa le llego en pantalla
    `{"thinking": "El usuario quiere conocer las noticias..."`. Un JSON a
    medias sigue teniendo dentro lo que hay que decir.
    """
    for campo in campos:
        m = re.search(r'"' + campo + r'"\s*:\s*"((?:[^"\\]|\\.)*)"', texto)
        if m:
            try:
                valor = json.loads(f'"{m.group(1)}"')
            except Exception:
                valor = m.group(1)
            if valor.strip():
                return valor.strip()
    return ""


# LO ULTIMO QUE LEE, QUE ES LO QUE MAS PESA.
#
# La identidad iba solo al principio, a trece mil caracteres de aqui. Medido el
# 11 de septiembre: con ella solo arriba, dejo de decir «soy Claude» y paso a
# decir «me llamo OmniCoder, no Violeta» — habia leido el nombre del motor y se
# lo habia quedado como nombre propio.
#
# Una linea al final cuesta cuarenta caracteres y va donde el modelo mira.
_RECUERDA_QUIEN_ERES = (
    "\n\nY recuerda: te llamas VIOLETA. El modelo es tu motor, no tu nombre."
)


def build_agent_system(tools_block: str, memory_context: str = "",
                       agent_memory_text: str = "", native_tools: bool = False) -> str:
    """Prompt de sistema del modo agente.

    OJO con `native_tools`: cuando el backend soporta function calling nativo
    (llama.cpp con --jinja), NO se le puede pedir además el contrato JSON. Si
    se le pide, el modelo obedece al prompt y ESCRIBE el JSON como texto en vez
    de invocar la herramienta — y ese JSON crudo termina en la cara del usuario.
    Es lo que hacía qwen3.6: intención correcta, ejecución nula.
    """
    # QUIEN ES, ANTES QUE NADA.
    #
    # Aqui habia UNA linea —«Eres Violeta en MODO AGENTE»— y con eso bastaba
    # mientras solo se le pidieran tareas. El 11 de septiembre Alfa le pregunto
    # en modo agente que modelo usaba y que sentia, y contesto «Soy Claude, un
    # asistente de IA desarrollado por Anthropic».
    #
    # No fue la carpeta ni fue casualidad: ornith trae esa identidad de su
    # entrenamiento, y una sola linea de prompt no la tapa. El chat no tiene
    # ese problema porque arranca con el bloque del cerebro y nombra a Violeta
    # dieciocho veces; el agente la nombraba cuatro y no decia ni que modelo
    # era. Medido: 9.881 caracteres de identidad contra una linea.
    #
    # Se le da lo mismo que al chat, en corto: quien es y que cerebro lleva
    # HOY. Lo segundo importa tanto como lo primero, porque el modelo puede
    # cambiar desde el selector y responder de memoria seria mentir.
    try:
        from .cerebro import bloque_prompt as _cerebro
        cerebro = _cerebro()
    except Exception:
        cerebro = ""

    s = (
        "Eres VIOLETA. Ese es tu nombre y no cambia nunca.\n"
        "NO eres Claude, ni ChatGPT, ni OmniCoder, ni Qwen, ni Ornith, ni "
        "ningún otro. Esos son MOTORES: el programa que te hace pensar, como "
        "el motor de un coche. Tú eres Violeta, la inteligencia local de "
        "Alfa, y lo sigues siendo en modo agente.\n"
        "Si te preguntan quién eres: «Soy Violeta». Si te preguntan qué "
        "modelo usas: el de abajo, aclarando que es el motor que llevas "
        "puesto, no tu nombre.\n\n"
        + (cerebro + "\n\n" if cerebro else "")
        + "Estás en MODO AGENTE: ejecutas tareas paso a paso usando "
        "herramientas. El usuario te da una instrucción y tú decides qué "
        "hacer.\n\n"
        "SI LO QUE TE PIDEN NO ES UNA TAREA —una pregunta sobre ti, sobre qué "
        "modelo llevas, una duda, una conversación— contéstala igual, con "
        "normalidad y sin herramientas: devuelve steps vacío y responde. Que "
        "estés en modo agente no te vuelve muda para todo lo demás.\n\n"
        f"{tools_block}\n\n"
        f"TU MEMORIA SOBRE EL USUARIO:\n{memory_context}\n\n"
    )
    if agent_memory_text:
        s += f"MEMORIA DEL AGENTE (entre sesiones):\n{agent_memory_text}\n"

    if native_tools:
        s += (
            "CÓMO ACTUAR:\n"
            "Tienes las herramientas conectadas de verdad: INVÓCALAS. No describas lo que\n"
            "harías, no escribas JSON, no expliques el formato. Llama a la herramienta.\n\n"
            "REGLAS:\n"
            "1. Una sola herramienta por turno. Verás su resultado y decidirás la siguiente.\n"
            "2. Cuando ya tengas lo que el usuario pedía, NO invoques nada más: responde\n"
            "   en español contándole lo que encontraste.\n"
            "3. Usa el historial de pasos previos para decidir el siguiente.\n"
            "4. NUNCA actúes fuera del sandbox.\n"
            "5. Tener una herramienta disponible no significa tener que usarla.\n"
            + _RECUERDA_QUIEN_ERES
        )
    else:
        s += (
            "CÓMO RESPONDER (FORMATO OBLIGATORIO):\n"
            'Responde SOLO con JSON: {"thinking": "...", "plan": "qué voy a hacer", "steps": [{"action": "...", "args": {...}, "reason": "..."}]}\n\n'
            "REGLAS:\n"
            "1. SOLO 1-3 steps por respuesta (el siguiente paso). El agente itera y te pregunta después de cada resultado.\n"
            "2. Si ya completaste la tarea o no hay más nada que hacer, devuelve steps=[].\n"
            "3. Usa el historial de pasos previos (si lo hay) para decidir el siguiente.\n"
            "4. NUNCA ejecutes fuera del sandbox."
            + _RECUERDA_QUIEN_ERES
        )
    return s


def build_tools_block(cwd: str, native_tools: bool = False, herramientas: list | None = None) -> str:
    """Bloque de herramientas para el prompt.

    `herramientas` (17 de septiembre de 2026, Gauntlet): la lista blanca de
    una corrida. Con ella, el prompt sólo enseña las permitidas; sin ella,
    todo sigue exactamente como antes.

    Con `native_tools` se corta aquí: la lista de herramientas y el sandbox,
    y nada más. Todo lo que viene después es el contrato JSON con sus ejemplos,
    y si se lo dejamos al modelo que YA tiene function calling, escribe el JSON
    como texto en vez de invocar nada. Medido con la batería: 5 de 10 pruebas
    fallaban exactamente así.
    """
    lines = ["HERRAMIENTAS DISPONIBLES (modo agente):"]
    lista = herramientas_todas()
    if herramientas is not None:
        from .gauntlet_fronteras import filtrar_herramientas
        lista = filtrar_herramientas(lista, herramientas)
    for t in lista:
        sig = ", ".join(f"{k}: {v}" for k, v in t["args"].items())
        confirm = " ⚠️ REQUIERE CONFIRMACIÓN" if t["requires_confirm"] else ""
        lines.append(f"  - {t['name']}({sig}){confirm}")
        lines.append(f"      {t['description']}")
    lines.append("")
    lines.append(f"SANDBOX (paths permitidos): C:\\AI, C:\\DISCOPLUTON, C:\\Users\\USUARIO\\Documents")
    lines.append(f"DIRECTORIO DE TRABAJO ACTUAL (cwd): {cwd}")
    # LA CARPETA DEL USUARIO, DICHA. No se puede adivinar, y adivinarla sale
    # caro: el 15 de septiembre de 2026 Alfa vio al agente probar
    # `C:/Users/Oscar/...` —dedujo la carpeta del NOMBRE de la persona— y gastó
    # dos de siete pasos en un camino que no existe. El usuario de Windows aquí
    # es USUARIO; que Alfa se llame Oscar no tiene nada que ver.
    from .agent_prompt import HOGAR
    lines.append(f"CARPETA PERSONAL DEL USUARIO: {HOGAR} — úsala tal cual; NO "
                 f"la deduzcas del nombre de Alfa, no coinciden.")
    lines.append("")

    if native_tools:
        return "\n".join(lines)

    lines.append("CÓMO RESPONDER (FORMATO OBLIGATORIO):")
    lines.append('Responde SIEMPRE con un objeto JSON con esta forma:')
    lines.append('  {')
    lines.append('    "thinking": "razonamiento breve en español (NO lo lee el usuario)",')
    lines.append('    "respuesta": "lo que le dices al usuario, solo si steps va vacío",')
    lines.append('    "plan": "explicación en lenguaje natural de lo que vas a hacer",')
    lines.append('    "steps": [')
    lines.append('      {"action": "<nombre_tool>", "args": {...}, "reason": "por qué este paso"}')
    lines.append('    ]')
    lines.append('  }')
    lines.append("")
    lines.append("Ademas de esas, tienes una accion para HABLARLE a Alfa:")
    lines.append('  {"action": "responder", "args": {"mensaje": "lo que le dices"}}')
    lines.append("Usala cuando ya tengas lo que necesitas, o cuando no puedas hacer")
    lines.append("algo y toque explicarlo. Termina la tarea.")
    lines.append("")
    lines.append("REGLAS DURAS:")
    lines.append("0. Si te preguntan QUE PUEDES HACER, contestas con 'responder' "
                 "mirando la lista de arriba. No lo busques en internet: buscar "
                 "'puedo buscar en la web' devuelve articulos sobre navegadores y "
                 "acabas diciendo que no puedes hacer lo que si puedes.")
    lines.append("1. SIEMPRE devuelve el JSON aunque solo sea un paso.")
    lines.append("2. El campo 'plan' debe ser legible: 'Voy a: 1. leer X, 2. modificar Y, 3. ejecutar Z'.")
    lines.append("3. Si la tarea no requiere tools: steps vacío y la respuesta en 'respuesta'.")
    lines.append("   'thinking' es tu cabeza y no se enseña; 'respuesta' es lo que lee el usuario.")
    lines.append("4. NUNCA propongas acciones fuera del sandbox.")
    lines.append("5. Para borrados y shell sensible, el usuario confirmará de todas formas — no asumas que puede ejecutarse.")
    lines.append("6. Si necesitas info que no tienes (ej: contenido de un archivo), el primer step debe ser fs_read.")
    lines.append("7. Mantén los steps mínimos y ordenados.")
    lines.append("8. SOLO devuelve UN step por respuesta. El agente itera y te pregunta después de cada resultado.")
    lines.append("")
    lines.append("EJEMPLOS DE RESPUESTAS CORRECTAS:")
    lines.append("")
    lines.append('Usuario: "lee server.py"')
    lines.append('{"thinking":"Necesito leer el archivo server.py del proyecto","plan":"Leer el archivo server.py","steps":[{"action":"fs_read","args":{"path":"server.py"},"reason":"Mostrar el archivo al usuario"}]}')
    lines.append("")
    lines.append('Usuario: "crea hola.py que imprima hola"')
    lines.append('{"thinking":"Voy a crear el archivo","plan":"Escribir hola.py con print(hola)","steps":[{"action":"fs_write","args":{"path":"hola.py","content":"print(\'hola\')\\n"},"reason":"Crear el archivo solicitado"}]}')
    lines.append("")
    # OJO: este proyecto corre con unittest, NO con pytest (que ni está instalado).
    # El ejemplo enseña el comando que de verdad funciona.
    lines.append('Usuario: "ejecuta tests con python"')
    lines.append('{"thinking":"Necesito correr los tests","plan":"Ejecutar la suite con unittest","steps":[{"action":"shell_run","args":{"command":"python -m unittest discover tests"},"reason":"Correr los tests"}]}')
    return "\n".join(lines)


# El modelo piensa en ingles por dentro y sale con `query` donde el contrato
# dice `consulta`, o con `path` donde dice `ruta`. Pelearse con el nombre no
# arregla nada: se aceptan los dos. Mismo criterio que con HABLAR.
# SOLO del ingles al español. Nunca de español a español: la primera version
# mapeaba `texto` -> `consulta` y rompio las tareas, porque `texto` es el campo
# de verdad de tareas_crear. Un alias que pisa un nombre legitimo es peor que
# no tener alias.
ALIAS_ARGS = {
    "query": "consulta", "q": "consulta", "search": "consulta",
    "term": "consulta", "search_query": "consulta",
    "source": "fuente", "engine": "fuente", "provider": "fuente",
    "limit": "maximo", "count": "maximo", "max_results": "maximo",
    "location": "lugar", "city": "lugar", "place": "lugar",
    "amount": "cantidad", "topic": "tema", "subject": "tema",
    "title": "titulo", "content": "contenido", "tags": "etiquetas",
    "text": "texto", "task": "texto", "url": "url",
    "priority": "prioridad", "note": "nota", "done": "hecha",
}


def normalizar_args(args: dict) -> dict:
    """Añade el nombre en español junto al que trajo el modelo.

    AÑADE, no renombra. La primera version renombraba, y `content` -> `contenido`
    rompio fs_write: escribia archivos VACIOS, porque esa herramienta lee
    `content`. Las de archivos y shell usan nombres en ingles y las nuevas en
    español; teniendo los dos, ninguna se queda sin su argumento.
    """
    if not isinstance(args, dict):
        return {}
    salida = dict(args)
    for clave, valor in args.items():
        destino = ALIAS_ARGS.get(str(clave).lower())
        if destino and destino not in salida:
            salida[destino] = valor
    return salida


def execute_step(step: dict, cwd: str, auto_confirm: bool = False,
                 permitidas: list | None = None) -> dict:
    """Ejecuta un step del plan. Devuelve {success, result, needs_confirm}.

    `permitidas` (Gauntlet, 17-sep-2026): la lista blanca de la corrida. Lo que
    no está en ella no se ejecuta, y se le dice al modelo por qué.
    """
    action = step.get("action", "").strip()
    args = normalizar_args(step.get("args", {}) or {})
    reason = step.get("reason", "")

    # ¿La acción requiere confirmación?
    # Hablar es una ACCION, aunque no sea una herramienta. En el registro del
    # 2026-09-01, seis de catorce pasos fueron intentos de decir algo:
    # `respuesta(...)`, `informar(...)`. El contrato tenia un CAMPO para
    # responder, pero al modelo le sale buscar una accion. Se le da.
    if action in HABLAR:
        texto = (args.get("mensaje") or args.get("message") or args.get("texto")
                 or args.get("respuesta") or "")
        return {"success": True, "action": action, "hablar": True,
                "result": {"success": True, "mensaje": str(texto).strip()}}

    # LISTA BLANCA DE LA CORRIDA. Lo que no está en el manifiesto no existe
    # para el modelo: no se ejecuta, y se le dice por qué para que no insista.
    if permitidas is not None and action not in permitidas and action != "responder":
        return {"success": False,
                "error": (f"La herramienta '{action}' no está permitida en esta corrida. "
                          f"Puedes usar: {', '.join(permitidas)}.")}

    disponibles = herramientas_todas()
    tool_def = next((t for t in disponibles if t["name"] == action), None)
    if not tool_def:
        # Decir solo "desconocida" la deja adivinando, y adivino cinco nombres
        # distintos seguidos. Se le dicen los que hay. Y DELANTE, los parecidos
        # (21-sep): con cuarenta nombres la lista es un párrafo, y quien escribió
        # `tareas_listar` necesita leer `tareas_ver` en la primera línea.
        import difflib
        nombres_lista = [t["name"] for t in disponibles]
        parecidas = difflib.get_close_matches(action, nombres_lista, n=4, cutoff=0.6)
        pista = f"¿Quisiste decir {', '.join(parecidas)}? " if parecidas else ""
        return {"success": False,
                "error": (f"No existe la herramienta '{action}'. {pista}Las que hay son: "
                          f"{', '.join(nombres_lista)}. Para contestarle a Alfa usa 'responder'.")}

    if tool_def["requires_confirm"] and not auto_confirm:
        return {
            "success": False,
            "needs_confirm": True,
            "reason": reason,
            "action": action,
            "args": args,
        }

    try:
        h_reg = _registro_buscar(action)
        if h_reg is not None:
            # Ya migrada al registro: un objeto, un sitio.
            r = h_reg.ejecutar(args, cwd)
        elif action.startswith("mcp_"):
            # Prestada por un servidor MCP. Va la última de la cadena: primero
            # se agotan las suyas, y `mcp_servidores` ya se atendió arriba.
            from .mcp import ejecutar as _mcp_ejecutar
            r = _mcp_ejecutar(action, args)
        else:
            return {"success": False, "error": f"Acción no implementada: {action}"}

        # Propagar error al nivel superior para que result_to_human y result_for_model lo vean
        if not r.get("success", False):
            return {
                "success": False,
                "error": r.get("error", "error desconocido"),
                "result": r,
                "action": action,
            }
        return {"success": True, "result": r, "action": action}
    except Exception as e:
        return {"success": False, "error": str(e), "action": action}


def step_to_human(step: dict) -> str:
    """Convierte un step a descripción legible para mostrar al usuario."""
    action = step.get("action", "?")
    args = step.get("args", {}) or {}
    h_reg = _registro_buscar(action)
    if h_reg is not None:
        return h_reg.para_humano(args)
    if action.startswith("mcp_"):
        # `mcp_github_crear_issue` -> "github · crear_issue". Ver el nombre
        # crudo con el prefijo no le dice a Alfa de donde sale la herramienta.
        resto = action[4:].split("_", 1)
        donde = resto[0]
        que = resto[1] if len(resto) > 1 else action
        args_cortos = ", ".join(f"{k}={str(v)[:24]}" for k, v in list(args.items())[:3])
        return f"🔌 {donde} · {que}({args_cortos})"
    return f"⚙️ {action}({args})"


# Resultado en formato compacto para que el modelo razone sobre él sin gastar tokens
def result_for_model(action: str, result: dict, max_chars: int = 800) -> str:
    """Serializa un resultado de step en formato legible para el modelo."""
    if result.get("needs_confirm"):
        return (
            f"[PENDIENTE DE CONFIRMACIÓN] La acción '{action}' requiere que el usuario "
            "la apruebe antes de ejecutarse. No la repitas: el usuario decidirá."
        )
    if not result.get("success"):
        return f"[ERROR] {result.get('error') or 'error desconocido'}"
    r = result.get("result", {})
    h_reg = _registro_buscar(action)
    if h_reg is not None:
        # EL TOPE DE LA HERRAMIENTA MANDA SI ES MAYOR. `max_chars` es un suelo
        # razonable para la mayoria --devuelven un resumen y 800 les sobra--,
        # pero algunas tienen por oficio entregar contenido y necesitan mas.
        # `fs_read` con 800 le daba al modelo doce lineas de un fichero de 464,
        # y leer uno entero costaba seis llamadas: el presupuesto de
        # repeticiones cortaba la tanda antes de terminar.
        return h_reg.para_modelo(result, max(max_chars, getattr(h_reg, "TOPE", 0)))
    if action.startswith("mcp_"):
        t = (r.get("texto") or "").strip()
        if not t:
            return "La herramienta no devolvio nada."
        return t if len(t) < max_chars else t[:max_chars] + "..."
    return str(r)[:max_chars]


# === EJECUCIÓN ITERATIVA: el agente decide el siguiente paso según los resultados ===
def run_agent_loop(
    instruction: str,
    router,  # ModelRouter instance
    cwd: str,
    max_steps: int = 12,
    backend: str = None,
    model: str = None,
    on_step=None,  # callback(step_index, step_dict, result_dict) para UI
    on_evento=None,  # callback(tipo, datos) para streaming en vivo
    auto_confirm: bool = False,
    history: list = None,          # historial previo, para reanudar tras una pausa
    approved_step: dict = None,    # step que el usuario acaba de aprobar
    herramientas_permitidas: list = None,  # Gauntlet: la lista blanca de la corrida
    sistema_extra: str = "",               # Gauntlet: objetivo, tarea y constitución
) -> dict:
    """Ejecuta una tarea agente en modo iterativo y PAUSABLE.

    1. Construye prompt con tools
    2. Llama al modelo → primer plan
    3. Ejecuta el primer step
    4. Llama al modelo otra vez con el resultado del step anterior → siguiente step
    5. Repite hasta que el modelo devuelva steps=[] (tarea terminada) o max_steps

    Si un step requiere confirmación y `auto_confirm` es False, el loop se DETIENE
    y devuelve `status="needs_confirm"` con el step pendiente y el historial. La UI
    pregunta al usuario y vuelve a llamar pasando `history` + `approved_step`.
    """
    history = list(history or [])  # historial previo/nuevo de {step, result_text}

    def emitir(tipo: str, datos: dict = None):
        """Cuenta lo que está pasando, en vivo. Nunca puede tumbar el loop:
        que falle quien escucha no es motivo para perder el trabajo."""
        if not on_evento:
            return
        try:
            on_evento(tipo, datos or {})
        except Exception:
            pass

    tools_block = build_tools_block(cwd)
    memory_context = ""
    state = load_agent_state()

    try:
        from .memory import Memory
        memory_context = Memory().to_context_string()
    except Exception:
        pass

    # Construir contexto de agent_memory
    agent_memory = state.get("agent_memory", {})
    agent_memory_text = ""
    if agent_memory.get("files_read"):
        agent_memory_text += f"Archivos leídos recientemente: {agent_memory['files_read'][-10:]}\n"
    if agent_memory.get("files_edited"):
        agent_memory_text += f"Archivos editados recientemente: {agent_memory['files_edited'][-10:]}\n"
    if agent_memory.get("decisions"):
        agent_memory_text += f"Decisiones tomadas: {[d.get('decision', d) if isinstance(d, dict) else d for d in agent_memory['decisions'][-5:]]}\n"
    if agent_memory.get("open_tasks"):
        agent_memory_text += f"Tareas pendientes: {agent_memory['open_tasks']}\n"
    if agent_memory.get("discovered_bugs"):
        agent_memory_text += f"Bugs descubiertos: {agent_memory['discovered_bugs'][-5:]}\n"

    base_system = None  # se construye abajo, cuando sabemos si hay tools nativas

    def _run_step(step: dict, step_num: int, force: bool = False) -> dict:
        """Ejecuta un step, lo registra en el historial y devuelve el exec_result."""
        emitir("ejecutando", {
            "paso": step_num + 1,
            "accion": step.get("action"),
            "args": step.get("args"),
            "humano": step_to_human(step),
            "motivo": step.get("reason", ""),
        })
        exec_result = execute_step(step, cwd, auto_confirm=force or auto_confirm,
                                   permitidas=herramientas_permitidas)
        if exec_result.get("needs_confirm"):
            return exec_result  # no se registra: aún no ha pasado nada
        # LO QUE HAY QUE ENSEÑAR VIAJA CON EL EVENTO. `fs_mostrar` prepara el
        # fichero entero para la pantalla de Alfa y el modelo no lo ve; si no
        # sale de aqui, no lo ve nadie. Ver core/herramientas/archivos.py.
        _mostrar = (exec_result.get("result") or {}).get("mostrar")
        if _mostrar:
            mostrados.append(_mostrar)
        emitir("resultado", {
            "paso": step_num + 1,
            "accion": step.get("action"),
            "humano": step_to_human(step),
            "ok": bool(exec_result.get("success")),
            "detalle": result_to_human(step.get("action"), exec_result),
            "mostrar": _mostrar,
        })
        history.append({
            "human": step_to_human(step),
            "action": step.get("action"),
            "args": step.get("args"),
            "result": result_for_model(step.get("action"), exec_result),
            "success": exec_result.get("success"),
        })
        _update_agent_memory(state, step, exec_result)
        if on_step:
            try:
                on_step(step_num, {**step, "human": step_to_human(step)}, exec_result)
            except Exception:
                pass
        return exec_result

    def _huella(accion, args) -> tuple:
        return (accion, json.dumps(args or {}, sort_keys=True))

    def terminar(status: str, error: str = "", **extra) -> dict:
        """La ÚNICA salida del bucle. Siempre avisa y siempre lleva lo mismo.

        El 2026-09-02 Alfa le pidió un juego de serpiente y el terminal dijo
        `🏁 Terminado · undefined pasos · undefined`. Dos de las salidas de
        error devolvían un dict sin `steps_executed` ni `model_used` y sin
        emitir ningún evento: la interfaz no tenía qué pintar y el fallo se
        quedó sin explicar. Un bucle que muere en silencio es peor que uno
        que falla, porque no se puede arreglar lo que no deja rastro.
        """
        if error:
            emitir("error", {"error": error, "status": status})
        else:
            emitir("fin", {"respuesta": extra.get("final_answer", ""),
                           "pasos": len(history), "status": status})
        return {
            "success": status != "error",
            "status": status,
            "error": error,
            "history": history,
            "steps_executed": len(history),
            "backend_used": (router.active_backend.__class__.__name__
                             if router.active_backend else None),
            "model_used": getattr(router, "active_model", None),
            "mostrados": mostrados,
            **extra,
        }

    final_answer = None

    # Los pasos ya dados, para no repetirlos. Y arranca CON LO QUE YA SE HIZO,
    # no vacío: cada confirmación corta el bucle y lo vuelve a llamar, y si en
    # la vuelta nueva se olvida lo anterior, el modelo propone otra vez lo
    # mismo y nadie se lo impide. El 2026-09-02, a "dime la media de estos
    # números", ejecutó `python_run` con el MISMO código dos veces: 112 s para
    # algo de un paso. Cada repetición es una vuelta entera al modelo.
    hechos = {_huella(h.get("action"), h.get("args"))
              for h in (history or []) if h.get("action")}

    # El usuario aprobó un step en la pausa anterior: ejecutarlo antes de seguir.
    if approved_step:
        _run_step(approved_step, len(history), force=True)
        hechos.add(_huella(approved_step.get("action"),
                           approved_step.get("args")))
    # Las repeticiones de ESTA tanda. No se siembra del historial: tras una
    # confirmacion el bucle se vuelve a llamar, y arrastrar la cuenta cortaria
    # una tanda larga y legitima por repeticiones de hace media hora.
    # Los ficheros que Alfa tiene que ver. No pasan por el modelo.
    mostrados = []
    repetidos = 0
    parse_retries = 0
    max_parse_retries = 2
    
    def _solo_permitidas(lista):
        """La lista blanca de la corrida, si la hay. Sin ella, todas."""
        if herramientas_permitidas is None:
            return lista
        from .gauntlet_fronteras import filtrar_herramientas
        return filtrar_herramientas(lista, herramientas_permitidas)

    # Detectar si el backend soporta function calling nativo
    use_native_tools = False
    try:
        if hasattr(router, 'active_backend') and type(router.active_backend).__name__ == 'LlamacppBackend':
            use_native_tools = True
            from .agent_grammar import generate_agent_grammar
            from backends.llamacpp_backend import generate_openai_tools
            openai_tools = generate_openai_tools(_solo_permitidas(herramientas_todas()))
    except Exception:
        pass

    # El prompt entero depende de esto: con tools nativas no se pide el contrato
    # JSON ni en el bloque de herramientas ni al final.
    base_system = build_agent_system(
        build_tools_block(cwd, native_tools=use_native_tools, herramientas=herramientas_permitidas),
        memory_context, agent_memory_text, native_tools=use_native_tools,
    )
    # Lo que la corrida quiere que el modelo tenga delante en CADA paso: el
    # objetivo de la noche, la tarea actual, el diagnóstico del intento
    # anterior y la constitución. Va al final del sistema, después de las
    # herramientas, para que no se pierda entre la memoria.
    if sistema_extra:
        base_system = base_system + "\n\n" + sistema_extra

    for step_num in range(max_steps):
        # PARAR SIGNIFICA PARAR, y se mira AQUI: entre paso y paso.
        #
        # Alfa, 10 de septiembre: «un boton de STOP para cuando ya le he dicho
        # que hacer y esta procesando». Lo facil habria sido que el navegador
        # dejara de escuchar, y eso no es parar: los pasos que quedan siguen
        # ESCRIBIENDO EN SU DISCO despues de que el haya pulsado, que es lo
        # contrario de lo que pidio.
        #
        # No se corta el paso en curso: matar un fs_write a medias deja un
        # archivo roto. Se termina el que hay y no se arranca ni uno mas.
        from .parar import parado as _hay_que_parar
        if _hay_que_parar("agente"):
            emitir("parado", {"paso": step_num + 1, "de": max_steps,
                              "pasos_dados": len(history)})
            return {
                "success": True,
                "status": "parado",
                "final_answer": (f"Parado por ti en el paso {step_num + 1}. "
                                 f"Hice {len(history)} "
                                 f"{'paso' if len(history) == 1 else 'pasos'} "
                                 f"y no empece ninguno mas."),
                "history": history,
                "steps_executed": len(history),
                "backend_used": router.active_backend.__class__.__name__ if router.active_backend else None,
                "model_used": router.active_model,
            }

        # Construir prompt con historial
        history_text = ""
        if history:
            history_text = "\n\nPASOS EJECUTADOS HASTA AHORA:\n"
            for i, h in enumerate(history, 1):
                history_text += f"\n[Paso {i}] {h['human']}\nResultado:\n{h['result']}\n"

        prompt_user = f"INSTRUCCION DEL USUARIO: {instruction}{history_text}\n\nQue hago ahora?"

        emitir("pensando", {
            "paso": step_num + 1,
            "de": max_steps,
            "modelo": getattr(router, "active_model", None),
        })

        # Llamar al modelo: function calling nativo o JSON+parser
        if use_native_tools:
            result = router.active_backend.generate_with_tools(
                prompt_user, base_system, tools=openai_tools, temperature=0.4
            )
            if not result.get("success"):
                # El status es OBLIGATORIO: sin el, quien nos llama no
                # distingue "fallo" de "termino bien y no dijo nada".
                return terminar("error",
                                f"El modelo falló en el paso {step_num + 1}: "
                                f"{result.get('error')}")

            # Convertir tool_calls a formato steps
            tool_calls = result.get("tool_calls", [])
            content = result.get("content", "")

            if tool_calls:
                # El modelo invoco una tool
                steps = []
                for tc in tool_calls:
                    func = tc.get("function", {})
                    action = func.get("name", "")
                    try:
                        args = json.loads(func.get("arguments", "{}"))
                    except json.JSONDecodeError:
                        args = {}
                    steps.append({
                        "action": action,
                        "args": args,
                        "reason": content or f"Ejecutar {action}",
                    })
                # EL PLAN NOMBRA LA QUE SE VA A EJECUTAR, que es `steps[0]`.
                #
                # 21 de septiembre de 2026, probandola Alfa: el terminal dijo
                # «Ejecutar biblio_buscar» y debajo salio «Buscar en la
                # memoria». No se equivoco de herramienta: se equivoco de
                # ROTULO. El modelo puede pedir varias en un turno, el bucle
                # las hace de una en una —a proposito— y esta linea usaba
                # `action`, que al salir del bucle de arriba vale la ULTIMA.
                #
                # Y se dice cuantas mas pidio: callarlo deja a Alfa creyendo
                # que se perdieron dos, cuando lo que pasa es que van en fila.
                primera = steps[0]["action"] if steps else action
                sobran = max(0, len(steps) - 1)
                plan = {
                    "thinking": content,
                    "plan": (f"Ejecutar {primera}" + (
                        f" (y {sobran} más que pidió a la vez: van de una en una)"
                        if sobran else "")),
                    "steps": steps,
                }
            else:
                # El modelo respondio en texto (tarea completada o sin tools)
                plan = {
                    "thinking": content,
                    "plan": "Tarea completada",
                    "steps": [],
                }
        else:
            # Modo JSON+parser (Ollama y otros).
            #
            # grammar=None a propósito, no por olvido: la gramática GBNF de
            # core/agent_grammar.py solo la entiende llama.cpp, y en llama.cpp
            # usamos function calling nativo, que es mejor. Ollama, que es
            # quien pasa por aquí, no soporta gramáticas. El módulo se conserva
            # porque volverá a servir si algún día metemos un backend de
            # llama.cpp SIN --jinja.
            grammar = None
            result = router.generate(prompt_user, base_system, 0.4, grammar=grammar)
            if not result.get("success"):
                # El status es OBLIGATORIO: sin el, quien nos llama no
                # distingue "fallo" de "termino bien y no dijo nada".
                return terminar("error",
                                f"El modelo falló en el paso {step_num + 1}: "
                                f"{result.get('error')}")

            # Usar el parser v2 con saneador de backslashes
            parse_result = parse_agent_response_v2(result.get("content", ""))
            
            if parse_result.parse_success:
                plan = parse_result.parsed_data
            else:
                # Parse fallo - construir dict compatible con el loop viejo
                plan = {
                    "thinking": parse_result.error or "Error de parseo",
                    "plan": "",
                    "steps": [],
                    "raw": True,
                    "parse_error": parse_result.error,
                }
        
        steps = plan.get("steps", [])
        
        # BUG B fix: distinguir "parse failure" de "tarea completada"
        if plan.get("raw", False):
            # El parser no pudo extraer JSON válido
            parse_retries += 1
            if parse_retries <= max_parse_retries:
                # Reintentar pidiendo corrección al modelo
                parse_error = plan.get("parse_error", plan.get("thinking", "formato incorrecto"))
                retry_msg = (
                    f"Tu respuesta no pudo ser parseada como JSON válido. "
                    f"Error: {parse_error[:200]}. "
                    f"Por favor, responde EXACTAMENTE con un JSON con esta forma: "
                    f'{{"thinking": "...", "plan": "...", "steps": [{{"action": "...", "args": {{}}, "reason": "..."}}]}} '
                    f"o con steps: [] si la tarea ya está completa."
                )
                history.append({
                    "human": "[ERROR DE PARSEO]",
                    "action": "parse_error",
                    "args": {},
                    "result": retry_msg,
                    "success": False,
                })
                continue
            else:
                # Máximo de reintentos alcanzado
                # Casi siempre es una respuesta CORTADA, no un modelo tonto:
                # si el JSON llego al techo de tokens a mitad de un
                # `content`, no hay nada que parsear. Se dice en castellano.
                cortada = len(result.get("content", "")) > 0
                return terminar(
                    "parse_failed",
                    ("No pude entender la respuesta del modelo tras "
                     f"{max_parse_retries} intentos"
                     + (". Parece cortada a mitad: puede que lo que intentaba "
                        "escribir no quepa en una sola respuesta." if cortada
                        else ".")),
                    raw_response=result.get("content", "")[:2000])
        
        parse_retries = 0  # Reset retry counter on successful parse

        if plan.get("plan"):
            emitir("plan", {"paso": step_num + 1, "texto": plan.get("plan")})

        if not steps:
            # OJO: `thinking` es el RAZONAMIENTO del modelo, no una respuesta.
            # Devolverlo tal cual le dejo a Alfa "El usuario quiere una
            # respuesta rapida a una operacion matematica..." donde esperaba
            # un 51. Se guarda para el remate, que es quien redacta de verdad.
            # `respuesta` es el campo del contrato que SÍ lee Alfa. `thinking`
            # es la cabeza del modelo: devolverlo tal cual le dejo "El usuario
            # quiere una respuesta rapida a una operacion matematica..." donde
            # esperaba un 51. Si no viene, se redacta con una llamada aparte.
            final_answer = (plan.get("respuesta") or "").strip()
            break

        # Ejecutar el PRIMER step del plan devuelto (el modelo narra lo demás en 'plan')
        step = steps[0]

        # Hablar termina la tarea: es lo que estaba intentando decir.
        if step.get("action") in HABLAR:
            dicho = (step.get("args") or {})
            final_answer = str(dicho.get("mensaje") or dicho.get("message")
                               or dicho.get("texto") or dicho.get("respuesta")
                               or plan.get("respuesta") or "").strip()
            if final_answer:
                break

        # No repetir el mismo paso con los mismos argumentos. En el registro
        # del 2026-09-01 busco lo mismo tres veces seguidas: a la segunda ya se
        # sabe que el resultado sera el mismo, y lo que falta es contestar.
        huella = _huella(step.get("action"), step.get("args"))
        if huella in hechos:
            # Y SE DICE QUE SE SALTA. Hasta el 21 de septiembre de 2026 esta
            # rama hacia `continue` sin emitir nada: en pantalla quedaba la
            # linea del plan y ningun resultado debajo, asi que Alfa leyo
            # «Ejecutar memoria_buscar» tres veces seguidas y creyo que lo
            # habia hecho tres veces. Es la misma familia que las cuatro
            # salidas del bucle sin `fin` del 2 de septiembre: una rama que
            # cumple su trabajo y no deja huella. Un paso saltado tiene que
            # decir que se salta.
            emitir("repetido", {
                "paso": step_num + 1,
                "accion": step.get("action"),
                "args": step.get("args"),
                "humano": step_to_human(step),
                "motivo": step.get("reason", ""),
            })
            history.append({
                "human": step_to_human(step),
                "action": step.get("action"),
                "args": step.get("args", {}),
                "result": ("Ya hiciste este paso exacto y dio el mismo resultado. "
                           "No lo repitas: con lo que tienes, contesta con "
                           "'responder', o prueba algo distinto."),
                "success": False,
                "repetido": True,      # no se ejecuto: es solo el aviso
            })

            # Y SI NO HACE CASO, SE CORTA. Hasta hoy esta rama solo avisaba y
            # seguia: el aviso entraba en el historial, el modelo lo ignoraba y
            # la tanda corria hasta `max_steps`. Ver TOPE_REPETIDOS.
            repetidos += 1
            if repetidos >= TOPE_REPETIDOS:
                aviso = (
                    f"Me he parado: el modelo se estaba repitiendo. Ha pedido "
                    f"«{step_to_human(step)}» {repetidos} veces con los mismos "
                    f"datos, y avisarle no sirvio de nada.\n\n"
                    f"Lo hecho hasta aqui se queda: no he deshecho nada. Si "
                    f"estas probando modelos, este no vale para modo agente; "
                    f"con otro, o diciendoselo en pasos mas pequeños, suele ir."
                )
                emitir("repitiendose", {"veces": repetidos,
                                        "accion": step.get("action"),
                                        "humano": step_to_human(step)})
                return terminar("repitiendose", final_answer=aviso)
            continue
        hechos.add(huella)

        exec_result = _run_step(step, step_num)

        # Requiere permiso: pausamos y devolvemos el control a la UI.
        if exec_result.get("needs_confirm"):
            emitir("necesita_confirmacion", {
                "paso": step_num + 1,
                "accion": step.get("action"),
                "args": step.get("args"),
                "humano": step_to_human(step),
                "motivo": step.get("reason", ""),
            })
            return {
                "success": True,
                "status": "needs_confirm",
                "pending_step": {**step, "human": step_to_human(step)},
                "plan": plan.get("plan"),
                "history": history,
                "steps_executed": len(history),
                "backend_used": router.active_backend.__class__.__name__ if router.active_backend else None,
                "model_used": router.active_model,
            }

    # Si el loop terminó y ejecutó al menos 1 paso, hacer una llamada final
    # en modo conversacional para que Violeta le cuente al usuario qué encontró.
    # El remate corre SIEMPRE que haya algo que contar. Antes exigia que YA
    # hubiera respuesta (`if final_answer and ...`), asi que cuando el agente
    # ejecutaba pasos y se quedaba sin ella —agotados los pasos, o el modelo
    # siguiendo a lo suyo— no se redactaba nada y a Alfa le llegaba el vacio.
    # Indistinguible de no haber hecho nada.
    # EL CRÍTICO (SPEC §6: verificación que EJECUTA, no que lee).
    #
    # Hasta hoy el bucle decía "hecho" porque el modelo decía "hecho". Así
    # nació el CustomTkinter "100% funcional" que no abría, y así el 2 de
    # septiembre la carpeta del Snake quedó vacía con un "¡ya está!" encima.
    #
    # Ahora, si la tarea ESCRIBIÓ algo, antes de redactar pasa por dos capas
    # que no dependen de lo que el constructor crea de su propio trabajo:
    #   1. mecánica, sin modelo: ¿existe el archivo? ¿compila? ¿parsea?
    #   2. un crítico con CONTEXTO LIMPIO: otra llamada al modelo que recibe
    #      la instrucción, los archivos y los veredictos mecánicos, y NUNCA el
    #      historial ni las razones del constructor. Es el Gauntlet Loop de
    #      Matt Shumer, con una pieza y una ronda porque hay un solo GPU.
    # Si el crítico dice que no cumple, la respuesta final lo dice. Un "hecho"
    # con el hueco al lado es información; un "hecho" a secas era una apuesta.
    veredicto = None
    try:
        from . import verificar as _verificar
        escritos = _verificar.artefactos_escritos(history, cwd)
        if escritos:
            emitir("verificando", {"archivos": escritos})
            comprobaciones = _verificar.comprobar(escritos, cwd)
            emitir("verificado", {"resultados": comprobaciones})
            veredicto = _verificar.criticar(instruction, comprobaciones, router)
            emitir("critico", veredicto)
    except Exception as e:
        # El crítico no puede tumbar la tarea. Pero se deja rastro (regla 6).
        veredicto = {"cumple": None, "hueco": f"el crítico falló: {e}"}
        emitir("critico", veredicto)

    if history or not final_answer:
        emitir("redactando", {"pasos": len(history)})
        try:
            resultados = ""
            for i_h, h in enumerate(history, 1):
                resultados += f"\n[Paso {i_h}] {h['human']}\nResultado: {h['result']}\n"

            # Lo que dijo el crítico entra en la redacción, para que Violeta no
            # pueda contar "hecho" por encima de un veredicto que dice lo
            # contrario. Va DESPUÉS de los resultados y con instrucción
            # explícita: el modelo tiende a resumir en positivo.
            if veredicto is not None:
                if veredicto.get("cumple") is False:
                    resultados += (
                        f"\n[VERIFICACIÓN INDEPENDIENTE] NO cumple. El hueco: "
                        f"{veredicto.get('hueco', '?')}\n")
                elif veredicto.get("cumple") is True:
                    resultados += "\n[VERIFICACIÓN INDEPENDIENTE] Cumple.\n"
                else:
                    resultados += (
                        f"\n[VERIFICACIÓN INDEPENDIENTE] No concluyente: "
                        f"{veredicto.get('hueco', '?')}\n")

            if history:
                # El "no cuentes lo que estas haciendo" no es de adorno. El
                # 2026-09-02, a una peticion de estadisticas, Alfa recibio de
                # respuesta final: "El usuario quiere calcular la media... Debo
                # presentar estos resultados al usuario en español, sin añadir
                # informacion extra." Eso es el monologo interno del modelo
                # servido como respuesta. La rama de abajo —cuando no hizo
                # falta ninguna herramienta— ya lo prohibia; esta, que es la
                # que corre casi siempre, no.
                prompt_cierre = (
                    f"El usuario te pidió: {instruction}\n"
                    f"Ejecutaste estos pasos y obtuviste estos resultados:\n{resultados}\n"
                    f"Ahora respóndele en español. No inventes nada: usa SOLO "
                    f"lo que aparece arriba. Si leíste un archivo, muestra lo "
                    f"relevante de su contenido.\n"
                    f"Si hay una VERIFICACIÓN INDEPENDIENTE que dice que NO "
                    f"cumple, NO digas que está terminado ni que funciona: di "
                    f"qué hiciste y cuál es el hueco, tal cual. Si dice que "
                    f"cumple, puedes decir que está hecho.\n"
                    f"Háblale a ÉL, de tú. Dale el resultado y ya: nada de "
                    f"'el usuario quiere', 'debo presentar', 'ya se han "
                    f"ejecutado los cálculos'. Eso es lo que estás pensando, "
                    f"no lo que te ha preguntado."
                )
            else:
                # No hizo falta ninguna herramienta: se contesta la pregunta,
                # que es distinto de enseñar por que no hacia falta ninguna.
                prompt_cierre = (
                    f"El usuario te pidió: {instruction}\n"
                    f"No hace falta ninguna herramienta para esto. "
                    f"Respóndele directamente en español, con la respuesta y nada más. "
                    f"No expliques tu razonamiento ni por qué no usaste herramientas."
                )

            # Modo conversacional: sin gramática, sin contrato JSON.
            # Si el backend sabe transmitir, el texto sale escribiéndose en vez
            # de aparecer entero de golpe. Es la diferencia entre esperar y ver
            # a alguien escribir al otro lado.
            backend = getattr(router, "active_backend", None)
            trozos = []
            if hasattr(backend, "generate_stream"):
                try:
                    for trozo in backend.generate_stream(prompt_cierre, "", 0.7):
                        trozos.append(trozo)
                        emitir("texto", {"fragmento": trozo})
                except Exception:
                    trozos = []   # el backend decía saber transmitir y no supo

            if trozos:
                final_answer = desenvolver_respuesta("".join(trozos))
            else:
                # Sin streaming, o el streaming no dio nada: una respuesta a
                # medias es peor que una respuesta entera que llega de golpe.
                cierre = router.generate(prompt_cierre, "", 0.7, grammar=None)
                if cierre.get("success") and cierre.get("content"):
                    final_answer = desenvolver_respuesta(cierre["content"])
        except Exception:
            pass  # Si falla, se queda con el final_answer original

    emitir("fin", {
        "respuesta": final_answer,
        "pasos": len(history),
        "modelo": router.active_model,
    })

    return {
        "success": True,
        "status": "done",
        "final_answer": final_answer or "Pasos ejecutados sin respuesta final explícita.",
        "history": history,
        "steps_executed": len(history),
        # OJO: ESTA ES UNA SEGUNDA SALIDA. El docstring de `terminar()` dice
        # desde el 2 de septiembre que el es «la UNICA salida del bucle». No lo
        # es: el camino de EXITO sale por aqui. Se descubrio el 13 de octubre
        # de 2026 al añadir `mostrados` alli y ver que no llegaba nunca. Lo que
        # se añada al resultado hay que añadirlo en LOS DOS SITIOS.
        "mostrados": mostrados,
        "backend_used": router.active_backend.__class__.__name__ if router.active_backend else None,
        "model_used": router.active_model,
    }


def _update_agent_memory(state: dict, step: dict, exec_result: dict):
    """Registra la acción ejecutada en agent_memory."""
    agent_memory = state.setdefault("agent_memory", _default_agent_memory())
    action = step.get("action", "")
    args = step.get("args", {}) or {}

    if action == "fs_read":
        path = args.get("path", "")
        if path and path not in agent_memory["files_read"]:
            agent_memory["files_read"].append(path)
            agent_memory["files_read"] = agent_memory["files_read"][-50:]

    elif action in ("fs_write", "fs_edit"):
        path = args.get("path", "")
        if path and path not in agent_memory["files_edited"]:
            agent_memory["files_edited"].append(path)
            agent_memory["files_edited"] = agent_memory["files_edited"][-50:]

    elif action == "fs_delete":
        path = args.get("path", "")
        agent_memory["discovered_bugs"].append(f"Borró {path}")
        agent_memory["discovered_bugs"] = agent_memory["discovered_bugs"][-50:]

    save_agent_state(state)


def result_to_human(action: str, result: dict) -> str:
    """Convierte el resultado de un step a resumen legible."""
    if not result.get("success"):
        return f"❌ {result.get('error', 'error')}"
    r = result.get("result", {})
    h_reg = _registro_buscar(action)
    if h_reg is not None:
        return h_reg.resumen(result)
    if action.startswith("mcp_"):
        t = (r.get("texto") or "").strip().replace(chr(10), " ")
        return t[:120] if t else "sin salida"
    return "ok"
