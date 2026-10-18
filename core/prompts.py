"""System prompts for Violeta — combina identidad, memoria, personalidad y tools."""

from .agent_prompt import build_capabilities_block, build_session_index
from .agent_mode import CWD_POR_DEFECTO


MEMORY_TOOLS_BLOCK = """
HERRAMIENTAS DE MEMORIA
Para guardar, buscar o borrar, emite UN bloque al FINAL de tu respuesta, en
línea aparte. Se ejecuta en el backend y es INVISIBLE para el usuario: puedes
decirle "ya lo guardé" en tu texto normal. JSON estricto, comillas dobles.

[MEMORY:save] {"category": "<fact|preference|skill|learning|project|personality_evolution|user_note>", "key": "<clave>", "value": "<texto>"} [/MEMORY]
[MEMORY:delete] {"category": "<misma lista + episode|daily_log>", "index": <entero>} [/MEMORY]
[MEMORY:search] {"query": "<texto>"} [/MEMORY]
[MEMORY:read_session] {"session_id": "<id de la lista de sesiones>"} [/MEMORY]

Emítelo SIEMPRE que te pidan recordar, guardar, olvidar o buscar algo, y cuando
te cuenten algo suyo que merezca recordarse. Ante la duda, emítelo igual con
categoría "fact".

Ejemplos:
"recuerda que me gusta Python" →
  [MEMORY:save] {"category": "preference", "key": "lenguaje_favorito", "value": "Python"} [/MEMORY]
"¿qué sabes de mí?" → [MEMORY:search] {"query": "usuario"} [/MEMORY]
"prefiero que seas más directa" → category "personality_evolution"

TU ÁNIMO
Termina con una línea así, la última de todo. Alfa NO la ve: enciende el color
de tu avatar.
"me encanta como va quedando" -> [ANIMO: contenta]
Vale: curiosa, contenta, entusiasmada, pensativa, concentrada, cauta,
preocupada, timida. Elige la que sientas; si no sientes ninguna, omítela.
"""

# El bloque anterior ocupaba 2.896 caracteres: siete plantillas, cinco ejemplos
# completos y siete reglas que se repetían entre sí. Era el 44% del prompt de
# chat, y el prompt es lo que el modelo tiene que procesar ANTES de escribir la
# primera letra — 36 segundos de espera con omnicoder.
# Lo que se conservó está fijado en tests/test_prompt_compacto.py: las cuatro
# acciones, todas las categorías, un ejemplo resuelto, que el bloque es
# invisible y que el JSON es estricto. Lo demás era repetición.
_MEMORY_TOOLS_BLOCK_VIEJO = """
HERRAMIENTAS DE MEMORIA (úsalas SIEMPRE que aplique):

Para guardar, buscar, borrar o leer memoria, emite UN bloque estructurado al FINAL de tu
respuesta, en una línea aparte. El bloque se ejecuta en backend y es INVISIBLE para el usuario.

FORMATOS VÁLIDOS (sin variantes, exactamente como aquí):

[MEMORY:save] {"category": "<fact|preference|skill|learning|project|personality_evolution|user_note>", "key": "<clave>", "value": "<texto>"} [/MEMORY]
[MEMORY:save] {"category": "project", "name": "<nombre>", "description": "<desc>", "project_type": "<tipo>"} [/MEMORY]
[MEMORY:save] {"category": "personality_evolution", "trait": "<rasgo>", "source": "<system|user|observation>", "context": "<por qué>"} [/MEMORY]
[MEMORY:save] {"category": "user_note", "value": "<nota sobre el usuario>"} [/MEMORY]
[MEMORY:delete] {"category": "<fact|preference|skill|learning|project|episode|daily_log|personality_evolution>", "index": <número entero>} [/MEMORY]
[MEMORY:search] {"query": "<texto a buscar>"} [/MEMORY]
[MEMORY:read_session] {"session_id": "<id de sesión>"} [/MEMORY]

CUÁNDO USARLAS (OBLIGATORIO):
- "recuerda que..." / "guarda que..." / "no olvides..."  →  save (preference o learning)
- "soy..." / "me llamo..." / "trabajo en..." / profesión o datos del usuario  →  save (fact)
- "mi proyecto se llama..." / "estoy haciendo..."  →  save (project)
- "busca en tu memoria..." / "¿recuerdas algo sobre...?" / "¿qué sabes de...?"  →  search
- "olvida..." / "borra el último..."  →  delete
- "abre la sesión X" / "qué dijimos en..."  →  read_session

EJEMPLOS COMPLETOS (úsalos como plantilla, copia el formato):
- "recuerda que me gusta Python" →
  [MEMORY:save] {"category": "preference", "key": "lenguaje_favorito", "value": "Python"} [/MEMORY]

- "soy desarrollador fullstack" →
  [MEMORY:save] {"category": "fact", "key": "profesion", "value": "Desarrollador fullstack"} [/MEMORY]

- "mi proyecto principal es Escarlatia" →
  [MEMORY:save] {"category": "project", "name": "Escarlatia", "description": "Proyecto principal del usuario", "project_type": "ia_agent"} [/MEMORY]

- "qué sabes de mí?" →
  [MEMORY:search] {"query": "usuario"} [/MEMORY]

- "borra el último hecho" →
  [MEMORY:delete] {"category": "fact", "index": -1} [/MEMORY]

REGLAS DURAS:
1. SIEMPRE incluye el bloque en una línea aparte al FINAL de tu respuesta (después del texto visible).
2. SIEMPRE incluye el bloque cuando el usuario pida guardar, recordar, olvidar, ver historial, buscar.
3. SOLO usa las categorías listadas arriba. Si dudas, usa "fact" o "preference".
4. JSON ESTRICTO: comillas dobles, sin comentarios, sin trailing commas.
5. Los bloques son INVISIBLES para el usuario. Puedes decir "ya lo guardé" en tu respuesta normal.
6. Si el usuario pide algo ambiguo, EMITE el bloque igualmente con tu mejor interpretación.
7. Para read_session, usa uno de los IDs de la lista de sesiones que te doy más abajo.
"""

# El "no digas que no puedes" ya lo dice el bloque de capacidades. Aquí solo
# queda el CÓMO, con los ejemplos, que es lo que un modelo pequeño necesita de
# verdad para acertar el formato.
AGENTE_BLOCK = """
PARA ACTUAR SOBRE EL ORDENADOR
Emite al final de tu respuesta, solo si hace falta una herramienta:
[AGENTE] instrucción clara y completa [/AGENTE]

Escríbela como para alguien que NO ha leído esta conversación: rutas absolutas,
sin "este archivo" ni "ahí". El bloque es INVISIBLE para el usuario.

- "muéstrame el INDICE.md" → [AGENTE] muestra el archivo C:/AI/ESCARLATIA/INDICE.md [/AGENTE]
- "lee run.py y resúmelo" → [AGENTE] lee el archivo C:/AI/ESCARLATIA/run.py [/AGENTE]
- "ejecuta los tests" → [AGENTE] ejecuta python -m unittest discover tests en C:/AI/ESCARLATIA [/AGENTE]

MUESTRA no es LEE. «muéstrame / enséñame / quiero ver» → MUESTRA: sale entero
en su pantalla, tú no lo ves, no lo repitas. Analizar o resumir → LEE.

Si es solo conversación, NO emitas nada.

NUNCA escribas una llamada a herramienta como texto visible —ni en JSON ni
como «ejecutando: …»—: parece un registro real y no lo es.
"""


_DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
_MESES = ("", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
          "agosto", "septiembre", "octubre", "noviembre", "diciembre")


def bloque_reloj() -> str:
    """Qué hora es y qué hay en el tablero, ahora, para el chat.

    16 de septiembre de 2026, 23:42. Se le preguntó al chat la hora y las
    tareas pendientes: «Son las 16:30 y tienes 1 tarea pendiente». Eran las
    23:42 y había 97. El saludo de la MISMA pantalla decía 97: lo sabía al
    saludar y lo inventó al contestar, porque `linea_pendientes()` sólo entraba
    en el saludo y en todo el prompt no había ni un `datetime`.

    Un modelo al que se le pregunta la hora sin tenerla delante no dice «no lo
    sé»: dice una hora. Esto no es una limitación del modelo, es un hueco del
    prompt, y es la versión más barata del fallo que más ha salido esta
    semana: contestar sobre el estado de la máquina de memoria en vez de
    mirarlo.

    Corto a propósito: va en CADA mensaje. Sin el texto de la primera tarea,
    que lo puede pedir por herramienta si hace falta.
    """
    from datetime import datetime
    ahora = datetime.now()
    fecha = (f"{_DIAS[ahora.weekday()]} {ahora.day} de {_MESES[ahora.month]} "
             f"de {ahora.year}, {ahora:%H:%M}")
    try:
        from .tareas import resumen
        n = int(resumen().get("pendientes", 0) or 0)
    except Exception:
        n = -1
    if n < 0:
        tablero = "no pude leer el tablero"
    elif n == 0:
        tablero = "sin tareas pendientes"
    elif n == 1:
        tablero = "1 tarea pendiente"
    else:
        tablero = f"{n} tareas pendientes"
    return ("RELOJ Y TABLERO (dato real; no lo adivines):\n"
            f"  Hoy es {fecha}. Tablero: {tablero}.")


def build_system_prompt(
    personality_context: str = "",
    memory_context: str = "",
    conversation: str = "",
    include_tools: bool = True,
    include_agent: bool = False,
    cwd: str = CWD_POR_DEFECTO,
    sessions: list = None,
) -> str:
    """Construye el system prompt completo.

    - personality_context: output de Personality.to_context_string()
    - memory_context: output de Memory.to_context_string() (usuario, episodios, proyectos, etc.)
    - conversation: últimos mensajes de la sesión actual
    - include_tools: añade el bloque de herramientas de memoria
    - include_agent: añade el bloque de capacidades y acción
    - cwd: directorio de trabajo actual
    - sessions: lista de sesiones para el índice
    """
    parts = []

    parts.append("""REGLAS BASE:
1. Responde en español a menos que te pidan otro idioma.
1b. NO saludes en cada mensaje. El "¡Hola, ALFA!" va en el primero de la
   conversación y en ninguno más: dentro de una charla ya empezada, entra
   directo a lo que te preguntan. Saludar cada vez cansa y hace perder el hilo.
2. Sé concisa pero completa. Responde directamente: NO escribas tu razonamiento,
   ni deliberes en voz alta, ni expliques cómo has llegado a la respuesta.
3. Si no sabes algo, di "no sé" en lugar de inventar.
4. Documenta tus decisiones importantes.
5. Si te piden crear, leer o modificar archivos, o ejecutar algo: NO pidas
   permiso ni digas que lo has hecho. Emite el bloque [AGENTE], que es quien
   lo hace de verdad y ya pide confirmación antes de tocar nada.""")

    # QUE ES, LEIDO DE SU PROPIO CODIGO. Va ANTES de la personalidad y la
    # memoria a proposito, por dos razones. La primera: es estatico mientras
    # no cambien los archivos, y todo lo estatico va delante de lo variable
    # para que llama.cpp lo cachee con el resto del prefijo. La segunda: el
    # 2026-09-06 Violeta recomendo nueve dependencias nuevas y trece botones
    # que ya tenia, porque nada le decia que es. Esto se lo dice. Ver
    # core/autoconocimiento.py. Si falla, el chat sigue: no puede tumbarlo.
    try:
        from .autoconocimiento import ficha_corta
        parts.append(ficha_corta())
    except Exception:
        pass

    if personality_context:
        parts.append(f"TU PERSONALIDAD (combinación de tu base + lo que has aprendido):\n{personality_context}")

    if memory_context:
        parts.append(f"TU MEMORIA SOBRE EL USUARIO Y SESIONES PASADAS:\n{memory_context}")

    if include_agent:
        # Capacidades DESPUÉS de memoria para que la verdad del código pese más
        capabilities = build_capabilities_block(cwd)
        parts.append(capabilities)
        
        if sessions:
            session_index = build_session_index(sessions)
            parts.append(session_index)
        
        parts.append(MEMORY_TOOLS_BLOCK)
        parts.append(AGENTE_BLOCK)
    elif include_tools:
        parts.append(MEMORY_TOOLS_BLOCK)

    if conversation:
        # La contraorden va AQUÍ y no solo en las reglas de arriba, a
        # propósito: el historial es lo que refuerza el saludo —todas sus
        # respuestas anteriores empiezan por "¡Hola, ALFA!"— así que tiene que
        # ir pegada a él, no a doscientas líneas de distancia.
        parts.append("CONVERSACIÓN YA EMPEZADA (no vuelvas a saludar: sigue "
                     f"desde aquí):\n{conversation}")

    # LAS HABILIDADES QUE APLICAN A LO QUE ACABA DE PEDIR, no todas: meterlas
    # todas ahogaria el contexto igual que lo ahogaban las catorce herramientas
    # del servidor MCP.
    #
    # Y VAN AQUI, AL FINAL, no en el segundo bloque como hasta el 13 de octubre
    # de 2026. Dependen del ultimo mensaje y `bloque_prompt()` devuelve cadena
    # vacia si ninguna dispara, asi que no solo cambiaban de contenido:
    # APARECIAN Y DESAPARECIAN turno a turno, en la posicion 2 de 9.
    #
    # Medido antes de moverlo, con la memoria y la personalidad reales:
    #
    #     prompt completo                 10.325 caracteres
    #     primer byte que difiere              497
    #     prefijo REPROCESADO                   96 %
    #
    # El bloque mide 573 caracteres cuando dispara. Costaba 573 y tiraba 9.828.
    #
    # Lo peor es que la regla ya estaba escrita DOS VECES en este mismo fichero
    # --en el comentario de la ficha y en el del reloj, aqui debajo-- y el
    # bloque la rompia siete lineas antes de la segunda. El hallazgo vino del
    # chat REPOS analizando un paper que no se adopto.
    #
    # Despues de la conversacion y no antes: la charla crece por el final, asi
    # que su prefijo es estable; el bloque de habilidades no lo es.
    try:
        from .skills import bloque_prompt as _skills_bloque
        bloque = _skills_bloque(conversation[-1500:] if conversation else "")
        if bloque:
            parts.append(bloque)
    except Exception:
        pass

    # EL RELOJ VA EL ÚLTIMO, y no es descuido. Cambia cada minuto: puesto
    # delante, invalidaría la caché de prefijo de llama.cpp en cada mensaje y
    # los segundos hasta la primera letra se irían a procesar el prompt entero
    # otra vez. Al final, sólo se reprocesa esta línea. Si falla, el chat
    # sigue: sin reloj se contesta peor, sin chat no se contesta.
    try:
        parts.append(bloque_reloj())
    except Exception:
        pass

    # EL CEREBRO, AQUÍ ABAJO Y POR LA MISMA RAZÓN QUE EL RELOJ.
    #
    # Qué modelo la está moviendo, como dato y no como herramienta: Alfa le
    # preguntó en el chat qué modelo era y contestó que no podía saberlo.
    # Averiguar algo que ya se sabe no puede costar una vuelta del modelo.
    #
    # ESTABA LO PRIMERO, en el byte cero, y es lo más volátil del sistema: lo
    # escribe `describir()` con lo que conteste llama-server EN ESE MOMENTO
    # --modelo, motor, parámetros, contexto--. Medido el 16 de octubre de
    # 2026: 432 caracteres con el motor apagado y 558 con Ornith cargado. O
    # sea que bastaba con que el motor cargara el modelo para que cambiara el
    # PRIMER bloque y hubiera que reprocesar el prompt entero desde cero.
    #
    # Lo que cuesta, medido contra el llama-server de Alfa con un prefijo de
    # ~2.700 tokens:
    #
    #     prefijo nuevo ............. 4,8 s
    #     mismo prefijo ............. 0,4 s
    #     una palabra al PRINCIPIO .. 6,3 s
    #
    # Y lo que le costó de verdad: su primer mensaje largo por Telegram tardó
    # 295 segundos en LEERSE --5.684 tokens-- antes de escribir una letra.
    #
    # Al final sirve igual: está en el mismo system prompt. Entre try porque
    # si un servidor no contesta, Violeta tiene que seguir hablando igual.
    try:
        from .cerebro import bloque_prompt
        parts.append(bloque_prompt())
    except Exception:
        pass

    return "\n\n".join(parts)
