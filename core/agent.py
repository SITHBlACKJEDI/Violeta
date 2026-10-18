"""Violeta Agent — IA que aprende, recuerda y se autoprograma."""

import re
import json
from .memory import Memory
from .sessions import SessionManager
from .personality import Personality
from .router import ModelRouter
from .prompts import build_system_prompt
from .agent_mode import run_agent_loop, load_agent_state, CWD_POR_DEFECTO


# Cuantas veces puede repetirse el arranque de una respuesta antes de dar por
# hecho que el modelo se ha atascado. Dos puede ser casualidad; tres no.
HUELLA = 120
REPETICIONES_MAX = 3

# Cuantos tokens se le dejan PENSAR al chat antes de pedirle que conteste ya.
# Los backends traen 1.500 de defecto, que es el del agente; el chat pide este.
# Ver el comentario largo donde se usa.
# El techo del chat YA NO ES UNA CONSTANTE. Era `TECHO_RAZONAR_CHAT = 500`,
# puesto el 16 de septiembre de 2026 para curar un cuelgue de nueve minutos.
# El ensayo de campo lo midió al día siguiente: la mediana de razonamiento era
# exactamente 500 —todos los turnos lo tocaban— y al tocarlo se repreguntaba
# sin pensar. Alfa: «contesta muy básica… no quiero limitar el pensamiento».
# Ahora sale de core/ajustes.py, donde el usuario lo cambia desde Config, y el
# corte de verdad lo hace el servidor con `reasoning-budget` (ver el preset).
def techo_chat() -> int:
    from .ajustes import techo
    return techo("techo_chat")

# Cuanto de cada turno pasado se le recuerda al modelo. Suficiente para
# saber de que ibais; poco para que una respuesta mala se vuelva un patron.
TOPE_TURNO = 400


def quitar_llamadas_inventadas(texto: str) -> tuple[str, int]:
    """Quita los JSON de «llamada a herramienta» que el modelo se inventa.

    EL CASO — 15 de septiembre de 2026. Alfa le preguntó a Violeta qué modelos
    tenía. Antes de contestar le enseñó esto:

        {"tool": "violeta_que_tengo", "command": "list_models",
         "parameters": {"ollama": true, "llama_cpp": true}}

    **Esa llamada no existe.** La herramienta sólo acepta `{"tema": "modelos"}`,
    no hay `command` ni `parameters`. Y lo peor: el contenido de la respuesta
    SÍ era correcto, o sea que la herramienta se ejecutó de verdad. Lo que
    enseñó encima era una traza inventada, el modelo imitando cómo cree que se
    invoca a sí mismo —lo ha visto mil veces en otros sistemas—.

    Un error visible se arregla. Esto es peor: **parece registro real**. Alfa
    lee un JSON con pinta de log y no tiene forma de saber que es decorado.

    POR QUÉ SE CORTA AQUÍ Y NO SÓLO EN EL PROMPT. Pedirlo en el prompt es un
    consejo; esto es la única parte que se puede hacer cumplir. Es lo mismo que
    ya se hace con `[MEMORY:*]` y `[AGENTE]`, que tampoco se fía de que el
    modelo se acuerde de no enseñarlos.

    LA REGLA ES ESTRECHA A PROPÓSITO, porque cortar de más sería peor: sólo se
    quita un bloque JSON cuyo `tool`/`action`/`name`/`function` sea **el nombre
    exacto de una herramienta registrada**. Un JSON cualquiera, un ejemplo que
    Alfa haya pedido, o una lista `[1, 2, 3]` no se tocan. Si mañana alguien
    pide «enséñame el JSON de fs_read» se lo comerá, y ése es el precio; entre
    perder un ejemplo raro y enseñar trazas falsas todos los días, prefiero lo
    primero.

    Devuelve el texto y CUÁNTAS quitó, para poder medirlo: saber cada cuánto
    pasa es la mitad de arreglarlo del todo.
    """
    if not texto or "{" not in texto:
        return texto, 0
    try:
        from .agent_mode import herramientas_todas
        nombres = {t["name"] for t in herramientas_todas()}
    except Exception:
        return texto, 0
    if not nombres:
        return texto, 0

    # Un objeto JSON, dentro de una valla de código o suelto, que nombre a una
    # herramienta nuestra en la clave que sea de las cuatro que usan los
    # modelos para esto.
    patron = re.compile(
        r"(?:```(?:json)?\s*)?"
        r"\{[^{}]*\"(?:tool|action|name|function)\"\s*:\s*\"(" +
        "|".join(re.escape(n) for n in sorted(nombres, key=len, reverse=True)) +
        r")\"(?:[^{}]|\{[^{}]*\})*\}"
        r"(?:\s*```)?",
        re.DOTALL)
    limpio, n = patron.subn("", texto)
    if not n:
        return texto, 0
    # Las vallas vacías que puedan quedar, y los huecos de tres saltos.
    limpio = re.sub(r"```(?:json)?\s*```", "", limpio)
    limpio = re.sub(r"\n{3,}", "\n\n", limpio)
    return limpio.strip(), n


# --- El dialecto NATIVO del modelo -----------------------------------------
# `quitar_llamadas_inventadas` (arriba) caza el dialecto JSON, que fue el que
# se midio el 15 de septiembre. El 21 salio el otro, el XML de Qwen, y pasaba
# entero a la pantalla de Alfa dos veces: en el chat y al final de una tanda
# del agente.
#
# Y el bloque del chat ERA una peticion de buscar en memoria. La segunda
# pasada escucha `[MEMORY:search]`; el modelo pidio lo mismo en su idioma y
# nadie le escucho. Exigirle un dialecto que no habla es dejar de escucharle,
# asi que estos bloques primero se ENTIENDEN y luego se quitan.
#
# LA REGLA ES ESTRECHA A PROPOSITO, como la de al lado: solo cuenta un
# `<tool_call>` que ademas lleve dentro `<function`, `<parameter` o un
# `"name"`. Violeta habla de su propio codigo a menudo y un `<tool_call>`
# mencionado en una frase no es una llamada.
_TOOL_CALL = re.compile(r"<tool_call>(.*?)(?:</tool_call>|\Z)",
                        re.DOTALL | re.IGNORECASE)
_PARECE_LLAMADA = re.compile(r"<function|<parameter|\"name\"\s*:|\"arguments\"\s*:",
                             re.IGNORECASE)
_NOMBRE_LLAMADO = re.compile(
    r"<function[=\s\"']+([A-Za-z0-9_.-]+)|\"name\"\s*:\s*\"([A-Za-z0-9_.-]+)\"",
    re.IGNORECASE)
_HUELE_A_MEMORIA = re.compile(r"memor", re.IGNORECASE)
_CONSULTA_DENTRO = re.compile(
    r"\"(?:query|consulta|texto|clave|q)\"\s*:\s*\"([^\"]{1,200})\"",
    re.IGNORECASE)


def _bloques_nativos(texto: str):
    """Los `<tool_call>` que de verdad parecen una llamada. (match, contenido)."""
    if not texto or "<tool_call" not in texto.lower():
        return []
    return [m for m in _TOOL_CALL.finditer(texto)
            if _PARECE_LLAMADA.search(m.group(1) or "")]


def quitar_tool_calls_nativas(texto: str) -> tuple[str, int]:
    """Quita los `<tool_call>` del dialecto nativo. Devuelve el texto y cuantos.

    Tambien se los come cortados a medias: el techo de tokens parte el bloque
    y un patron que exigiera `</tool_call>` lo dejaria entero en pantalla, que
    es el caso peor porque el trozo suelto parece un fallo de la aplicacion.
    """
    bloques = _bloques_nativos(texto)
    if not bloques:
        return texto, 0
    fuera = texto
    for m in reversed(bloques):
        fuera = fuera[:m.start()] + fuera[m.end():]
    fuera = re.sub(r"\n{3,}", "\n\n", fuera)
    return fuera.strip(), len(bloques)


def consultas_de_memoria_nativas(texto: str) -> list[str]:
    """Las consultas de los `<tool_call>` que piden buscar en memoria.

    Da igual como llame el modelo a la herramienta --`memory_search`,
    `memoria_buscar`, `search_memory`--: lo que cuenta es que el nombre huela a
    memoria y que el bloque traiga una consulta. Si no la trae, no se inventa
    ninguna: buscar por una palabra adivinada devolveria algo que no pidio.
    """
    fuera = []
    for m in _bloques_nativos(texto):
        dentro = m.group(1) or ""
        nombres = ["".join(g for g in par if g) for par in _NOMBRE_LLAMADO.findall(dentro)]
        if not any(_HUELE_A_MEMORIA.search(n) for n in nombres):
            continue
        q = _CONSULTA_DENTRO.search(dentro)
        if q and q.group(1).strip():
            fuera.append(q.group(1).strip())
    return fuera


def instruccion_de_tool_calls_nativas(texto: str, peticion: str = "") -> str:
    """Lo que el modelo pidio en SU dialecto, dicho para el modo agente.

    EL CASO — 13 de octubre de 2026. Alfa pidio en el chat «muestrame el
    INDICE.md» y Violeta le contesto, dos veces seguidas:

        «Iba a usar una herramienta desde el chat, que no es donde se usan.
         Pidemelo otra vez y lo hago en modo agente.»

    Ornith no habla el dialecto de Violeta: cuando quiere leer un fichero emite
    `<tool_call>`. El chat sabia de eso desde el 21 de septiembre y lo resolvio
    bien PARA LA MITAD: `consultas_de_memoria_nativas()` rescataba las de
    memoria, y todas las demas --leer, listar, buscar en la web-- se tiraban.

    Y el chat SI sabe ejecutar herramientas: para eso esta el bloque [AGENTE],
    que el propio prompt le enseña. El problema nunca fue que no se pudiera,
    sino que lo pedido en otro idioma no se traducia. «Primero se ENTIENDE y
    luego se quita» estaba aplicado a una sola familia.

    SE DEVUELVE UNA INSTRUCCION, NO UNA EJECUCION. La hace el modo agente, que
    es quien pide confirmacion antes de tocar nada: leer no rompe, y escribir o
    borrar siguen pasando por donde ya pasaban.

    Las de memoria se quedan fuera a proposito: ya se resuelven por la segunda
    pasada del chat, y mandarlas tambien aqui las haria dos veces.
    """
    partes = []
    for m in _bloques_nativos(texto or ""):
        dentro = m.group(1) or ""
        nombres = ["".join(g for g in par if g) for par in _NOMBRE_LLAMADO.findall(dentro)]
        nombres = [n for n in nombres if n and not _HUELE_A_MEMORIA.search(n)]
        if not nombres:
            continue
        # Los argumentos tal cual los escribio: el agente los lee mejor crudos
        # que resumidos, y sin la ruta tendria que adivinar de que habla.
        args = dentro.strip()
        if len(args) > 400:
            args = args[:400] + "…"
        partes.append(f"{nombres[0]} con {args}")
    if not partes:
        return ""

    # LAS PALABRAS DE ALFA MANDAN, NO LA HERRAMIENTA QUE ADIVINO EL CHAT.
    #
    # El 13 de octubre de 2026 Alfa pidio «muestrame el INDICE.md» y recibio
    # una parafrasis en vez del fichero, teniendo `fs_mostrar` hecha. El modelo
    # del CHAT no la conoce --en el prompt del chat no hay lista de
    # herramientas-- asi que pidio `fs_read`, que es la que le sale de memoria.
    # Y esto repetia ese nombre al pie de la letra: el agente ejecutaba
    # `fs_read` aunque tuviera `fs_mostrar` delante con su descripcion.
    #
    # El chat adivinaba la herramienta y se la imponia a quien si sabe
    # elegirla. Ahora va el ENCARGO, y la herramienta del modelo queda como
    # pista: el agente tiene la lista entera y decide el.
    pista = "; ".join(partes)
    if peticion.strip():
        return (f"Alfa ha pedido esto, con sus palabras: «{peticion.strip()}». "
                f"Hazlo con la herramienta que mejor sirva para lo que pide. "
                f"(Como pista, iba a usar {pista}.)")
    return (f"Lo que hacia falta: {pista}. Usa la herramienta que mejor sirva "
            f"y contestale a Alfa con el resultado.")


def limpiar_pensamiento(texto: str) -> str:
    """Quita el razonamiento del modelo del texto que ve Alfa.

    Ollama separa el pensamiento en su propio campo, pero no siempre: cuando el
    modelo abre el bloque de forma rara, el razonamiento se derrama en la
    respuesta y a Alfa le aparece un `</think>` suelto en mitad del chat.

    Regla aprendida midiendo: un cierre SUELTO no dice nada sobre que lado es
    la respuesta —el modelo unas veces responde antes de razonar y otras
    despues—, asi que solo se borra la marca. Adivinar costo una regresion en
    la que la respuesta se escribia y desaparecia al terminar. Enseñar de mas
    es feo; comerse la respuesta es que Violeta no funciona.

    Lo que si se corta es el aparte que el modelo se etiqueta solo
    (`*[Pensando en voz alta]*`): siempre va detras de haber respondido.
    """
    if not texto:
        return texto
    limpio = re.sub(r"<think>.*?</think>", "", texto, flags=re.DOTALL)
    # Marca suelta, de apertura o de cierre: fuera la marca, el texto se queda.
    # La primera version cortaba por el <think> huerfano, y el 2026-09-01 le
    # dejo a Alfa "Como cientifica, me" y nada mas: el modelo abrio el bloque a
    # media frase y la respuesta se fue con el.
    limpio = limpio.replace("<think>", "").replace("</think>", "")
    aparte = limpio.find("*[Pensando en voz alta]*")
    if aparte > 0:
        limpio = limpio[:aparte]
    return limpio.strip()


class VioletaAgent:
    def __init__(self):
        self.memory = Memory()
        self.personality = Personality(memory=self.memory)
        self.sessions = SessionManager()
        self.router = ModelRouter()
        self.current_session = None

    def start_session(self, session_id: str = None):
        if session_id:
            self.current_session = self.sessions.get(session_id)
        else:
            sessions = self.sessions.list_all()
            if sessions:
                self.current_session = sessions[0]
            else:
                # SOLO incrementar el contador cuando se crea una sesión NUEVA
                self.current_session = self.sessions.create("Nueva sesión")
                if self.memory.get_user_name():
                    self.memory.increment_user_sessions(self.memory.get_user_name())

        return self.current_session

    # === DETECCIÓN DE NOMBRE (solo con patrones explícitos) ===
    def _detect_name_in_message(self, message: str) -> str:
        lower = message.lower().strip()
        # SOLO patrones explícitos: "me llamo X", "mi nombre es X", etc.
        # NO "soy X" (causa falsos positivos: "soy desarrollador" → nombre "Desarrollador")
        patterns = [
            r'mi nombre es (\w+)',
            r'me llamo (\w+)',
            r'puedes llamarme (\w+)',
            r'mi apodo es (\w+)',
            r'el nombre es (\w+)',
            r'nombre[:\s]+(\w+)',
        ]
        for pattern in patterns:
            match = re.search(pattern, lower)
            if match:
                name = match.group(1).capitalize()
                if name not in ['Violeta', 'Oscar', 'Que', 'Como', 'Hola']:
                    return name
        return ""

    def _detect_learning_in_message(self, message: str) -> list:
        learnings = []
        lower = message.lower()
        patterns = [
            r'recuerda que (.+)',
            r'guarda que (.+)',
            r'aprende que (.+)',
            r'no olvides que (.+)',
            r'importante: (.+)',
            r'nota: (.+)',
        ]
        for pattern in patterns:
            match = re.search(pattern, lower)
            if match:
                learnings.append(match.group(1).strip())
        return learnings

    def _contestar_con_lo_buscado(self, texto: str, consultas: list, user_message: str,
                                  system: str, temperature: float, user: str) -> str:
        """Segunda pasada: lo que la búsqueda encontró, de vuelta al modelo, y su respuesta pegada a la primera.

        21 de septiembre de 2026. Hasta hoy [MEMORY:search] se ejecutaba
        DESPUÉS de que el modelo había escrito, y el resultado iba a daily_log:
        el modelo decía «no lo sé», luego buscaba, y lo encontrado no lo leía
        nadie. Un modelo no puede buscar algo si no sabe que existe; y si lo
        busca, alguien tiene que leerle el resultado.

        Se PEGA en vez de sustituir porque en el camino con streaming el primer
        texto ya se enseñó: no se puede des-decir. UNA vuelta como mucho: la
        segunda respuesta no puede pedir una tercera. Y si no se encontró nada,
        no se gasta una vuelta de modelo: una línea honesta y se sigue.
        """
        from .herramientas.memoria import lineas_de_resultados
        encontrados, vistos = [], set()
        for consulta in consultas:
            if not consulta:
                continue
            for r in self.memory.search(consulta):
                huella = json.dumps(r.get("data", {}), sort_keys=True, ensure_ascii=False)
                if huella not in vistos:
                    vistos.add(huella)
                    encontrados.append(r)
        lineas = lineas_de_resultados(encontrados[:12])
        que = ", ".join(f"«{c}»" for c in consultas if c) or "«»"
        try:
            from .bitacora import anotar
            anotar(f"segunda pasada de memoria: {que} → {len(encontrados)} resultados", donde="chat")
        except Exception:
            pass

        if not lineas:
            aviso = f"(Busqué {que} en mi memoria y no tengo nada guardado sobre eso.)"
            return f"{texto}\n\n{aviso}".strip() if texto else aviso

        bloque = ("RESULTADO DE TU BÚSQUEDA EN MEMORIA (dato real, leído del almacén "
                  "ahora mismo; no lo adivines ni lo contradigas):\n"
                  + "\n".join(f"  · {l}" for l in lineas)
                  + "\n\nContesta AHORA a la pregunta del usuario con esto, en una o dos "
                    "frases. No vuelvas a buscar ni emitas [MEMORY:search].")
        r2 = self.router.generate(user_message, system + "\n\n" + bloque, temperature)
        if not r2.get("success") or not (r2.get("content") or "").strip():
            # Sin segunda respuesta, al menos el dato: es lo que Alfa quería saber.
            return f"{texto}\n\nEn mi memoria tengo: {'; '.join(lineas[:3])}".strip()

        segunda = limpiar_pensamiento(r2["content"])
        segunda, _ = quitar_llamadas_inventadas(segunda)
        segunda, acciones2 = self._parse_memory_blocks(segunda)
        segunda, _ = self._parse_animo(segunda)
        # Guardados y borrados de la segunda vuelta sí valen; otra búsqueda, no.
        for a in acciones2:
            if a.get("type") != "search":
                self._execute_memory_action(a, user=user)
        segunda = segunda.strip()
        if not segunda:
            return texto
        return f"{texto}\n\n{segunda}".strip() if texto else segunda

    # === PARSER DE BLOQUES [MEMORY:*] ===
    def _parse_memory_blocks(self, content: str) -> tuple[str, list]:
        """Extrae bloques [MEMORY:*] del output del modelo.

        Devuelve (contenido_limpio, lista_de_acciones).
        Cada acción es un dict con 'type' y 'data'.
        """
        actions = []
        pattern = re.compile(
            r'\[MEMORY:(save|delete|search|read_session)\]\s*(\{.*?\})\s*\[/MEMORY\]',
            re.DOTALL,
        )

        def _extract(match):
            action_type = match.group(1)
            try:
                data = json.loads(match.group(2))
            except Exception:
                return ""
            actions.append({"type": action_type, "data": data})
            return ""

        clean = pattern.sub(_extract, content)
        return clean.strip(), actions

    # === EL ÁNIMO QUE ELLA MISMA DECLARA ===
    #
    # Alfa, 11 de septiembre: «que sea ella la que lo genere, no que sea un
    # libreto». Va por el mismo canal que los bloques de memoria: lo emite
    # dentro de la respuesta que ya estaba escribiendo, así que no cuesta ni
    # una llamada más al modelo.
    #
    # Se quita del texto ANTES de que Alfa lo vea, igual que [MEMORY:*].
    # El bloque, CON el markdown que lo pueda estar envolviendo.
    #
    # Alfa lo vio en su conversacion del 11 de septiembre: Violeta escribio
    # «El estado **[ANIMO: curiosa]** esta activo» y a el le llego «El estado
    # **** esta activo». Yo quitaba el bloque y dejaba la negrita vacia.
    #
    # No es culpa suya por escribirlo asi: el prompt le dice que lo ponga en
    # linea aparte y ella lo mete en medio de una frase con formato, porque es
    # lo que hace un modelo cuando redacta. Asi que el parser tiene que
    # tragarse tambien los asteriscos y guiones bajos de alrededor.
    _RE_ANIMO = re.compile(
        r"[*_]{0,3}\s*\[ANIMO:\s*([^\]\n]{1,40})\]\s*[*_]{0,3}", re.I)

    def _parse_animo(self, texto: str):
        """Saca el ánimo del texto y devuelve (texto limpio, ánimo o None).

        Si emite varios —pasa— vale el ÚLTIMO: es el que escribió al terminar
        de pensar la respuesta, no al empezarla.
        """
        if not texto:
            return texto, None
        hallados = self._RE_ANIMO.findall(texto)

        # SE SUSTITUYE POR UN ESPACIO, no por nada. El patron se come los
        # espacios de los dos lados para poder llevarse la negrita vacia, asi
        # que borrandolo a secas «Normal [ANIMO: cauta] normal» quedaba
        # «Normalnormal». Un espacio, y luego se colapsan los sobrantes.
        limpio = self._RE_ANIMO.sub(" ", texto)
        limpio = re.sub(r"[ \t]{2,}", " ", limpio)
        limpio = re.sub(r" +([.,;:!?])", r"\1", limpio)
        limpio = re.sub(r"\n[ \t]+", "\n", limpio)
        limpio = re.sub(r"\n{3,}", "\n\n", limpio).strip()

        # NO SE BORRAN LINEAS. Lo intente —quitar una que quedara en «Estado:»
        # y nada mas— y es pasarse: Violeta escribe «Estado:» y «Resumen:» como
        # titulos de verdad, y borrarlos seria comerme lo que queria decir por
        # arreglar mi propio estropicio.
        return limpio, (hallados[-1].strip().lower() if hallados else None)

    # === PARSER DE BLOQUES [AGENTE] ===
    def _parse_agent_blocks(self, content: str) -> tuple[str, str | None]:
        """Extrae bloques [AGENTE]...[/AGENTE] del output del modelo.

        Devuelve (contenido_limpio, instrucción_para_agente_o_None).
        """
        pattern = re.compile(
            r'\[AGENTE\]\s*(.*?)\s*\[/AGENTE\]',
            re.DOTALL,
        )
        
        match = pattern.search(content)
        instruction = match.group(1).strip() if match else None
        clean = pattern.sub("", content) if match else content

        # LAS MARCAS HUERFANAS NO SE QUEDAN EN LA PANTALLA.
        #
        # EL CASO — 16 de octubre de 2026, en la conversacion de Alfa por
        # Telegram. En medio de una respuesta por lo demas buena le salio
        # esto, tal cual: «.) [/AGENTE]». Y en otra, seis `<tool_call>` con
        # `[/AGENTE]` dentro y ninguna apertura.
        #
        # Se detectan por PAREJAS, asi que un cierre solo --o una apertura
        # sola, cuando al modelo se le acaban los tokens a mitad-- no casa con
        # nada y pasa entero a la pantalla. Lo que ve Alfa es fontaneria
        # dentro de su respuesta, y parece que la aplicacion esta rota.
        #
        # La regla ya estaba escrita arriba para los `<tool_call>` cortados:
        # «un patron que exigiera el cierre lo dejaria entero en pantalla, que
        # es el caso peor porque el trozo suelto parece un fallo de la
        # aplicacion». Vale igual para nuestras propias marcas.
        clean = re.sub(r"\[/?AGENTE\]", "", clean)
        clean = re.sub(r"[ \t]+\n", "\n", clean)
        clean = re.sub(r"\n{3,}", "\n\n", clean).strip()

        return clean, instruction

    def _execute_memory_action(self, action: dict, user: str = "") -> str:
        """Ejecuta una acción de memoria y devuelve un mensaje de resultado (interno)."""
        t = action["type"]
        d = action["data"]
        user = user or self.memory.get_user_name()

        # Prohibir auto-limitaciones
        AUTO_LIMIT_PATTERNS = [
            "no tengo acceso", "sin acceso directo", "no puedo acceder",
            "no puedo ejecutar", "limitado a", "no tengo memoria", "limitación",
            "no tengo permiso", "sin permisos", "no está permitido",
            # Los verbos que faltaban, encontrados el 15 de septiembre de 2026
            # probando el guardián con «no puedo leer archivos PDF»: pasaba
            # entero. La lista tenía «acceder» y «ejecutar» y ninguno de los
            # cuatro que Violeta usa todos los días.
            #
            # Se añaden estos cuatro y no un «no puedo» a secas: eso se comería
            # frases legítimas como «no puedo confirmar la fecha», que es
            # honestidad y no una auto-limitación.
            "no puedo leer", "no puedo escribir", "no puedo crear",
            "no puedo borrar", "no soy capaz de",
        ]
        
        def _is_self_limiting(text: str) -> bool:
            text_lower = text.lower()
            return any(p in text_lower for p in AUTO_LIMIT_PATTERNS)

        def _es_sobre_sus_herramientas(clave: str, valor: str) -> bool:
            """Si lo que intenta guardar es un mapa de sus propias capacidades.

            EL CASO — 15 de septiembre de 2026. Alfa le preguntó si podía crear,
            editar y borrar tareas. Contestó a medias bien y a medias inventado
            —dijo que editaba tareas con `fs_edit` y las borraba con
            `fs_delete`, que son herramientas de ARCHIVOS— y acto seguido lo
            guardó en memoria:

                capacidad_tareas_alfa = «tareas_ver SIN permiso,
                                         tareas_crear/EDIT/DELETE con permiso»

            Eso es peor que contestar mal una vez. La memoria se le reinyecta
            como contexto en cada mensaje, así que una capacidad mal apuntada
            **se repite para siempre** y encima con la autoridad de venir de su
            propia memoria. Y envejece sola: ese mismo día se le añadieron
            `tareas_mover`, `tareas_editar` y `tareas_borrar`, y el apunte ya
            era falso antes de que nadie lo leyera.

            El guardián de al lado no lo cazaba, y hace bien: aquel es para
            «no puedo hacer X», y esto no es una limitación sino un mapa
            equivocado.

            LA REGLA: sus capacidades NO SE GUARDAN, se consultan. Están en el
            código y `violeta_que_tengo` las lee de ahí — es el módulo entero
            de `core/autoconocimiento.py`, que existe precisamente porque «un
            manual escrito a mano envejece en una semana».
            """
            texto = f"{clave} {valor}".lower()
            señales = ("tareas_", "fs_", "web_", "biblio_", "skill_",
                       "shell_run", "python_run", "violeta_que_tengo",
                       "herramienta", "capacidad")
            if not any(s in texto for s in señales):
                return False
            # Que NOMBRE una herramienta no basta: «Alfa quiere que use
            # tareas_crear para la compra» es una preferencia suya y es
            # legítima. Lo que se rechaza es el inventario: lo que puede o no
            # puede hacer, y con o sin permiso.
            inventario = ("puedo", "permiso", "sin pedir", "requiere",
                          "capacidad", "acceso", "disponible", "activo")
            return any(p in texto for p in inventario)

        try:
            if t == "save":
                # Rechazar auto-limitaciones
                value = d.get("value", "")
                if _is_self_limiting(value):
                    self.memory.add_daily_log(
                        f"rechazada auto-limitación: {value[:100]}",
                        category="memory_ops",
                    )
                    return f"[memoria] RECHAZADO: no se guardan auto-limitaciones"
                if _es_sobre_sus_herramientas(d.get("key", ""), value):
                    self.memory.add_daily_log(
                        f"rechazado inventario de capacidades: {value[:100]}",
                        category="memory_ops",
                    )
                    return ("[memoria] RECHAZADO: tus capacidades no se "
                            "guardan, se consultan con violeta_que_tengo. Un "
                            "apunte de lo que puedes hacer envejece el día que "
                            "se añade una herramienta, y se te reinyecta como "
                            "si fuera verdad.")
                cat = d.get("category", "").lower()
                if cat == "fact":
                    self.memory.add_fact(d.get("key", "fact"), d.get("value", ""), user=user)
                elif cat == "preference":
                    self.memory.add_preference(d.get("key", "pref"), d.get("value", ""), user=user)
                elif cat == "skill":
                    self.memory.add_skill(d.get("name", "skill"), d.get("value", ""), user=user)
                elif cat == "learning":
                    self.memory.add_learning(
                        d.get("value", ""),
                        category=d.get("key", "general"),
                        about_user=True,
                        user=user,
                    )
                elif cat == "project":
                    self.memory.add_project(
                        name=d.get("name", "proyecto")[:50],
                        description=d.get("value", "") or d.get("description", ""),
                        project_type=d.get("project_type", ""),
                        user=user,
                    )
                elif cat == "personality_evolution":
                    self.memory.add_personality_evolution(
                        trait=d.get("trait", ""),
                        source=d.get("source", "system"),
                        context=d.get("context", ""),
                        user=user,
                    )
                elif cat == "user_note":
                    if user:
                        self.memory.add_user_note(user, d.get("value", ""))
                else:
                    # Se inventó la categoría. Antes esto TIRABA el dato: el
                    # 2026-09-01 Alfa vio "categoría desconocida: model" y lo
                    # que ella quería recordar se perdió. Equivocarse de cajón
                    # es un fallo menor; perder lo que te dijeron por eso, no.
                    self.memory.add_fact(
                        d.get("key") or cat or "nota", d.get("value", ""), user=user)
                    return (f"[memoria] guardado en facts "
                            f"(pediste '{cat or 'sin categoría'}', que no existe)")
                return f"[memoria] guardado en {cat}"

            elif t == "delete":
                cat = d.get("category", "").lower()
                idx = int(d.get("index", -1))
                if idx < 0:
                    return "[memoria] índice inválido"
                method = getattr(self.memory, f"delete_{cat}", None)
                if method:
                    ok = method(idx)
                    return f"[memoria] {'borrado' if ok else 'no encontrado'} en {cat}"
                return f"[memoria] categoría no borrable: {cat}"

            elif t == "search":
                query = d.get("query", "")
                results = self.memory.search(query)
                if results:
                    summary = "; ".join(
                        f"[{r['type']}] {str(r['data'])[:80]}" for r in results[:5]
                    )
                    return f"[memoria] encontré {len(results)} resultados: {summary}"
                return f"[memoria] sin resultados para '{query}'"

            elif t == "read_session":
                sid = d.get("session_id", "")
                session = self.sessions.get(sid)
                if session:
                    msgs = session.get("messages", [])
                    summary = f"Sesión '{session.get('name', '?')}' con {len(msgs)} mensajes"
                    if msgs:
                        last = msgs[-3:]
                        summary += ". Últimos: " + " | ".join(
                            m["content"][:60] for m in last
                        )
                    return f"[memoria] {summary}"
                return f"[memoria] sesión {sid} no encontrada"

        except Exception as e:
            return f"[memoria] error: {e}"

        return "[memoria] acción no procesada"

    # === CHAT PRINCIPAL ===
    # Los bloques invisibles que Violeta emite al final de sus respuestas.
    # En cuanto asoma uno, el stream deja de enseñar texto: lo que va detrás se
    # procesa, no se lee. Se cortan por el prefijo completo y no por el simple
    # "[", porque "[1, 2, 3]" es texto legítimo y no se puede comer.
    # Lo que NO se le enseña a Alfa aunque el modelo lo escriba: en cuanto una
    # de estas asoma, el chat en vivo deja de pintar.
    #
    # LAS DOS ULTIMAS SE AÑADIERON EL 13 DE OCTUBRE DE 2026, y tarde. El
    # dialecto nativo de Ornith ya se limpiaba desde el 21 de septiembre... en
    # el camino SIN streaming. El chat en vivo suelta trozos segun llegan, asi
    # que Alfa vio esto en su pantalla mientras Violeta trabajaba:
    #
    #     <tool_call>
    #     <function=fs_read>
    #     <parameter=path>
    #     C:/AI/ESCARLATIA/INDICE.md
    #
    # El mecanismo ya estaba y hacia justo esto para las otras dos. No habia
    # que inventar nada: habia que apuntarlas aqui.
    MARCAS_INVISIBLES = ("[MEMORY:", "[AGENTE]", "<tool_call", "<function=")

    def _con_adjuntos(self, user_message: str, adjuntos: list):
        """Mete lo adjuntado DENTRO del mensaje, recortado a lo que quepa.

        Hasta el 10 de septiembre de 2026 esto no existia y el boton de
        adjuntar era decoracion: la interfaz recogia los archivos en
        `window.violetaAdjuntos` y no los leia nadie. Adjuntabas un CSV,
        preguntabas por el, y Violeta contestaba con toda la confianza del
        mundo sobre algo que nunca vio.

        Devuelve (mensaje, imagenes, avisos). El mensaje es lo que ve el
        modelo; las imagenes van aparte porque Ollama las quiere en su propio
        campo; los avisos son para Alfa, y dicen que se recorto y por que.
        """
        if not adjuntos:
            return user_message, [], []
        try:
            from .adjuntos import preparar, con_adjuntos
            # La ventana del modelo DE CHAT, medida en esta maquina. No un
            # numero redondo: un tope fijo seria generoso con un modelo
            # pequeno y tacano con uno de 32K.
            ventana = 0
            ve = False
            try:
                from .cerebro import estado as _estado
                ficha = (_estado() or {}).get("chat") or {}
                ventana = int(ficha.get("contexto") or 0)
                ve = "vision" in (ficha.get("capacidades") or [])
            except Exception:
                pass
            p = preparar(adjuntos, ventana=ventana, ve_imagenes=ve)
            return con_adjuntos(user_message, p), p.get("imagenes") or [], p.get("avisos") or []
        except Exception as e:
            # Un adjunto raro no puede tumbar el mensaje. Pero tampoco puede
            # desaparecer callado: el aviso llega a Alfa.
            return user_message, [], [f"No se pudieron preparar los adjuntos: {e}"]

    def chat_stream(self, user_message: str, temperature: float = 0.7,
                    auto_confirm: bool = False, history: list = None,
                    approved_step: dict = None, agent_backend: str = None,
                    agent_model: str = None, adjuntos: list = None):
        """Igual que chat(), pero soltando el texto según el modelo lo genera.

        Va emitiendo {"tipo": "texto", "fragmento": ...} y termina con
        {"tipo": "fin", ...} que lleva el resultado completo, ya con la memoria
        procesada y el handoff al agente resuelto.
        """
        if not self.current_session:
            self.start_session()

        # Lo adjuntado entra AQUI, antes de nada: lo que se guarda en la sesion
        # y lo que ve el modelo tienen que ser lo mismo, o el historial de la
        # proxima vuelta contara una conversacion que no ocurrio.
        user_message, _imgs, _avisos_adj = self._con_adjuntos(user_message, adjuntos)

        # EL TRABAJO DE CAMPO. Alfa monto un ensayo de tres dias por modelo, y
        # el unico modo de que salgan datos sin agujeros es que se recojan
        # solos: acordarse de apuntar el tiempo de cada respuesta falla justo
        # las veces que uno esta concentrado trabajando, que son las que mejor
        # representan el uso real. Ver core/campo.py.
        import time as _t
        _arranco = _t.monotonic()
        _primera = [None]

        # El carril del chat queda marcado como en marcha: asi el boton de
        # parar sabe que hay algo que parar, y una parada vieja no mata esta.
        from .parar import empezar as _empezar, parado as _parado, terminar as _terminar

        # ANTES de marcar el carril: si los dos cerebros no caben, soltar el
        # del agente mientras esté quieto. El 15 de septiembre los dos estaban
        # cargados y Alfa esperó nueve minutos por cuatro líneas, con la
        # tarjeta al 98 % y 56 W de 160: no calculaba, esperaba memoria.
        # `hacer_sitio` no toca nada si el agente está contestando ni si se
        # acaba de usar; el porqué de cada decisión está en core/sitio.py.
        try:
            from .sitio import hacer_sitio
            _hueco = hacer_sitio("chat")
            if _hueco.get("solto"):
                from .avisos import poner
                # `ident` fijo: esto puede pasar muchas veces en una sesión y
                # no debe apilar doce avisos iguales.
                poner(_hueco["aviso"], "info", ident="sitio")
        except Exception:
            # Hacer sitio es una mejora, nunca un requisito: si falla, el chat
            # tiene que seguir funcionando igual, sólo que más lento.
            pass

        _empezar("chat")
        # Lista de un elemento y no un bool, porque lo escribe la funcion de
        # dentro y Python no deja reasignar una variable del cierre sin esto.
        parado_por_alfa = [False]

        # Los tokens de VERDAD, los que cuenta el motor. Hasta hoy se estimaban
        # a cuatro caracteres por token, y por eso el rotulo llevaba una tilde:
        # `~75 gastados`. Ver core/cuentas.py.
        from .cuentas import vacias as _cuentas_vacias
        cuentas_motor = [_cuentas_vacias()]
        # Lista de un elemento por lo mismo que `parado_por_alfa`: lo escribe
        # el generador de dentro y Python no deja reasignar una variable del
        # cierre sin esto.
        razonando_tokens = [0]

        backend = getattr(self.router, "active_backend", None)
        if not hasattr(backend, "generate_stream"):
            # Backend que no sabe transmitir: una sola entrega. Mejor eso que
            # media respuesta.
            r = self.chat(user_message, temperature, auto_confirm, history,
                          approved_step, agent_backend, agent_model)
            if _avisos_adj:
                r["avisos_adjuntos"] = _avisos_adj
            if r.get("content"):
                yield {"tipo": "texto", "fragmento": r["content"]}
            yield {"tipo": "fin", **r}
            return

        # Los avisos de los adjuntos van por delante del texto: si algo se
        # recorto, Alfa tiene que saberlo ANTES de leer la respuesta, no
        # despues de creersela.
        if _avisos_adj:
            yield {"tipo": "adjuntos", "avisos": _avisos_adj}

        system = self._build_context()

        def generar():
            """Una generación entera, soltando lo visible según llega.

            Devuelve (texto crudo, cuántos caracteres se han enseñado ya).
            """
            completo, visible_hasta = "", 0
            cortado = False
            # `parar` se le pasa al backend para que pueda cortar la espera
            # del primer token, que es donde el stop mas falta hace.
            #
            # Se comprueba que lo acepte en vez de darlo por hecho: un backend
            # de terceros, o uno nuestro que se quede atras, tirarian
            # TypeError y dejarian a Violeta MUDA. Prefiero un backend sin
            # stop a un chat que no contesta.
            import inspect as _inspect
            try:
                _acepta = _inspect.signature(backend.generate_stream).parameters
            except (TypeError, ValueError):
                _acepta = {}
            _kw = {}
            if "parar" in _acepta:
                _kw["parar"] = lambda: _parado("chat")
            # Lo mismo con las cuentas, y por el mismo motivo: un backend que
            # no las acepte se queda sin contador, no sin voz.
            if "cuentas" in _acepta:
                _kw["cuentas"] = lambda c: cuentas_motor.__setitem__(0, c)
            # Cuántos tokens lleva PENSANDO. Hasta hoy nadie lo leía: el
            # razonamiento viaja en su propio campo y `delta_ollama` sólo mira
            # `response`, así que durante los minutos que el modelo pasa
            # pensando el stream no soltaba nada y la barra decía «pensando»
            # sin moverse. Medido el 15 de septiembre: la respuesta no empezaba
            # hasta los 17,7 s en una pregunta corriente, y en el caso que le
            # costó nueve minutos a Alfa fueron 6.431 tokens invisibles.
            if "razonando" in _acepta:
                # EL CHAT PIDE UN TECHO CORTO, y el numero sale de lo medido el
                # 15 de septiembre, no del gusto. El tiempo hasta la primera
                # palabra sigue al razonamiento en las seis filas de la tabla:
                #
                #     57 tokens ->  4,9 s        676 -> 36,7 s
                #    207        ->  7,9 s      1.311 -> 53,6 s
                #    411        -> 23,0 s      1.314 -> 66,9 s
                #
                # Mil quinientos para escribir cuatro lineas sobre el mar son
                # 53 segundos de espera antes de la primera palabra. El chat es
                # conversacion: 500 son unos 20 segundos en el peor caso, y una
                # cadena de razonamiento util cabe de sobra.
                #
                # El AGENTE se queda con los 1.500: resolver una tarea de
                # verdad si puede necesitar deliberar, y ahi Alfa esta viendo
                # pasos por el terminal en vez de una pantalla quieta.
                _kw["razonando"] = techo_chat()
            for trozo in backend.generate_stream(user_message, system, temperature, **_kw):
                # Aviso de que está RAZONANDO, no texto. Sale como diccionario
                # precisamente para que no pueda acabar en el chat: se convierte
                # en un evento para la barra y se sigue. Es lo único que se ve
                # durante los minutos que el modelo pasa pensando; sin esto, la
                # barra decía «pensando» sin moverse y era indistinguible de
                # estar colgada.
                if isinstance(trozo, dict):
                    razonando_tokens[0] = trozo.get("razonando", 0)
                    yield {"tipo": "razonando", "tokens": razonando_tokens[0]}
                    continue
                if _primera[0] is None:
                    # La medida que decide: lo que se percibe como «rapido» no
                    # es la velocidad por token, es cuanto tarda en empezar a
                    # hablar. Medido el 15-sep: el MISMO modelo tardo de 4,9 a
                    # 66,9 s segun la pregunta.
                    _primera[0] = _t.monotonic() - _arranco
                # El stop, entre trozo y trozo. Aqui si se puede cortar en
                # seco: lo que se pierde es texto a medio escribir, no un
                # archivo a medio escribir.
                if _parado("chat"):
                    parado_por_alfa[0] = True
                    break
                completo += trozo
                # Guardia de bucle. El 2026-09-01 Violeta escribió la misma
                # respuesta diez veces y seguía: el modelo se atascó y aquí no
                # había nada que lo parase. Si el arranque de la respuesta
                # reaparece tres veces, no es que tenga mucho que decir: es que
                # se ha quedado pegada.
                if (len(completo) > HUELLA * 2
                        and completo.count(completo[:HUELLA]) >= REPETICIONES_MAX):
                    # Se queda UNA copia limpia: la primera, que es la buena.
                    completo = completo[:completo.find(completo[:HUELLA], HUELLA)]
                    break
                if cortado:
                    continue
                # ¿Ha asomado una marca invisible? A partir de ahí no se enseña.
                corte = min((completo.find(m) for m in self.MARCAS_INVISIBLES
                             if completo.find(m) != -1), default=-1)
                if corte != -1:
                    cortado = True
                    if corte > visible_hasta:
                        yield {"tipo": "texto", "fragmento": completo[visible_hasta:corte]}
                        visible_hasta = corte
                    continue
                # Retenemos la cola por si es el principio de una marca a medias.
                seguro = len(completo) - max(len(m) for m in self.MARCAS_INVISIBLES)
                if seguro > visible_hasta:
                    yield {"tipo": "texto", "fragmento": completo[visible_hasta:seguro]}
                    visible_hasta = seguro
            # Y AL SALIR, no solo entre trozos. Este es el caso para el que
            # Alfa pidio el boton: para nada mas enviar, cuando se acuerda de
            # que se le olvido algo. Ahi el vigilante le corta el socket al
            # backend ANTES del primer token, `iter_lines` lanza, el backend
            # ve que `parar()` es cierto y hace `return` sin ceder un solo
            # trozo. El bucle de arriba termina limpio, su `break` no llega a
            # correr, y sin esta linea nadie se enteraba de que Alfa habia
            # parado: se reintentaba la generacion (el modelo llamado DOS
            # veces despues de pedir que se detuviera) y salia «me quede
            # dandole vueltas y no llegue a responder», que le echa al modelo
            # la culpa de algo que hizo el. Medido con un backend falso que
            # imita el corte: `veces = 2`.
            if _parado("chat"):
                parado_por_alfa[0] = True
            return completo, visible_hasta

        completo, visible_hasta = yield from generar()

        # PARADO POR ALFA: ni se reintenta ni se remata. Reintentar seria
        # justo lo que pidio que no pasara, y el reintento de abajo se dispara
        # con la respuesta vacia, que es exactamente como se ve una parada
        # temprana.
        if parado_por_alfa[0]:
            _terminar("chat")
            cola = completo[visible_hasta:]
            if cola:
                yield {"tipo": "texto", "fragmento": cola}
            # Dos avisos distintos porque son dos cosas distintas, y decir
            # «parado por ti» debajo de una burbuja vacia deja a Alfa sin
            # saber si es que no llego a arrancar o es que no se ve.
            # SIN guiones bajos. Los puse pensando que eran cursiva, y al
            # probarlo en el navegador resulto que nuestro markdown no hace
            # cursiva con `_`: `MD.render` devolvia «_[parado por ti]_» tal
            # cual, guiones incluidos. Fingir un formato que el renderizador
            # no entiende solo añade basura a la pantalla; los corchetes solos
            # se leen bien en cualquier sitio, y la UI los convierte en una
            # marca de verdad.
            if completo.strip():
                aviso = "\n\n[parado por ti]"
            else:
                aviso = "[parado antes de que llegara a escribir nada]"
            yield {"tipo": "texto", "fragmento": aviso}
            # Se guarda lo que alcanzo a decir: media respuesta util es mejor
            # que una conversacion con un hueco.
            #
            # Y SE GUARDA TAMBIEN SI NO DIJO NADA. Antes no: el mensaje de
            # Alfa quedaba en el historial sin respuesta debajo, asi que al
            # recargar la conversacion parecia que Violeta le habia ignorado.
            # Una linea que dice «lo paraste tu» explica el hueco; ninguna
            # linea lo convierte en un fallo aparente.
            try:
                self.sessions.add_message(self.current_session["id"], "user", user_message)
                self.sessions.add_message(self.current_session["id"],
                                          "assistant", completo + aviso)
            except Exception:
                pass
            yield {"tipo": "fin", "success": True, "parado": True,
                   "content": completo + aviso,
                   "cuentas": cuentas_motor[0],
                   "model_used": getattr(self.router, "active_model", None)}
            return

        # Se fue a razonar y no volvió. Medido: le pasa a omnicoder-9b en 1 de
        # cada 3-6 peticiones, con historial o sin él —Ollama se guarda el
        # razonamiento en otro campo y nos devuelve la respuesta vacía—. Una
        # burbuja en blanco, para Alfa, es lo mismo que si no funcionara.
        if not completo.strip():
            completo, visible_hasta = yield from generar()
        if not completo.strip():
            try:
                from .bitacora import anotar
                anotar("El modelo de chat volvió vacío dos veces seguidas",
                       causa=f"modelo: {getattr(self.router, 'active_model', '?')}",
                       donde="chat")
            except Exception:
                pass
            completo = ("Me quedé dándole vueltas y no llegué a responder. "
                        "Dímelo otra vez y voy directa.")
            yield {"tipo": "texto", "fragmento": completo}
            visible_hasta = len(completo)

        # Termino solo: el carril queda libre. Sin esto, una parada pedida
        # despues de acabar se quedaria guardada y mataria la SIGUIENTE tanda
        # nada mas empezar, que se leeria como «Violeta no arranca».
        _terminar("chat")

        # El resto del proceso es idéntico al de chat(): memoria, handoff, sesión.
        resultado = self.chat(user_message, temperature, auto_confirm, history,
                              approved_step, agent_backend, agent_model,
                              texto_ya_generado=completo)

        # Lo que quedó en el buffer y sí era visible (no era una marca), MÁS lo
        # que la segunda pasada de memoria haya añadido detrás. Si el texto ya
        # enseñado acababa en espacio o salto y `chat()` lo recortó, se compara
        # sin esa cola: si no, el dato de la segunda pasada no llegaría a la
        # pantalla y sólo viviría en el evento `fin`.
        limpio = resultado.get("content", "")
        ya_enviado = completo[:visible_hasta]
        if not limpio.startswith(ya_enviado):
            ya_enviado = ya_enviado.rstrip()
        if limpio.startswith(ya_enviado) and len(limpio) > len(ya_enviado):
            yield {"tipo": "texto", "fragmento": limpio[len(ya_enviado):]}

        # Las cuentas del motor van en el cierre, no en `resultado`: `chat()`
        # no las conoce —no es quien transmitio— y meterselas ahi obligaria a
        # que las llevara el camino no-streaming, donde no existen.
        try:
            from .campo import apuntar as _apuntar
            from .cerebro import seleccion_activa as _sel
            _s = _sel()
            _c = cuentas_motor[0] or {}
            _visible = resultado.get("content") or ""
            _apuntar(
                modelo=_s.get("chat_model", ""),
                backend=_s.get("chat_backend", ""),
                modo="chat",
                hasta_1a_ms=int((_primera[0] or (_t.monotonic() - _arranco)) * 1000),
                total_ms=int((_t.monotonic() - _arranco) * 1000),
                razonando=razonando_tokens[0],
                prompt_tok=_c.get("prompt"),
                salida_tok=_c.get("salida"),
                tok_s=_c.get("tok_s"),
                caracteres=len(_visible),
                # Una respuesta vacia es el numero que mas duele y el que menos
                # se mira. Se apunta aparte para poder contarlo.
                vacia=not _visible.strip(),
                parado=bool(parado_por_alfa[0]),
            )
        except Exception:
            pass
        yield {"tipo": "fin", **resultado, "cuentas": cuentas_motor[0]}

    def chat(self, user_message: str, temperature: float = 0.7,
             auto_confirm: bool = False, history: list = None,
             approved_step: dict = None, agent_backend: str = None,
             agent_model: str = None, texto_ya_generado: str = None,
             adjuntos: list = None) -> dict:
        if not self.current_session:
            self.start_session()

        # `texto_ya_generado` viene de chat_stream, que YA metio los adjuntos
        # en el mensaje. Volver a meterlos aqui los duplicaria.
        avisos_adj = []
        if texto_ya_generado is None:
            user_message, _imgs, avisos_adj = self._con_adjuntos(user_message, adjuntos)

        self.sessions.add_message(
            self.current_session["id"], "user", user_message
        )

        user = self.memory.get_user_name()

        # El nombre SOLO se fija por /api/user/setup o acción explícita de Alfa.
        # NO se detecta automáticamente del mensaje del usuario.

        # NOTA: _detect_learning_in_message y extract_from_message se llamaban aquí
        # pero causaban guardados automáticos por inferencia (proyecto "soy desarrollador").
        # Ahora la memoria SOLO se escribe por bloques [MEMORY:*] explícitos del modelo.
        # Si Korian quiere restaurar estas funciones, debe pedirlo explícitamente.

        # Construir contexto completo (personalidad base+evolutiva + memoria + tools)
        system = self._build_context()
        if texto_ya_generado is not None:
            # Viene de chat_stream: el texto ya se pidió al modelo trozo a trozo.
            result = {"success": True, "content": texto_ya_generado,
                      "model_used": getattr(self.router, "active_model", None),
                      "backend_used": "stream"}
        else:
            result = self.router.generate(user_message, system, temperature)

        if result.get("success"):
            # Antes que nada, fuera el razonamiento: ni se enseña ni se guarda
            # en la sesión, porque de la sesión sale el historial que se le
            # vuelve a meter al modelo, y ahí es donde empieza a rumiar.
            raw_content = limpiar_pensamiento(result["content"])
            # Y fuera las llamadas a herramienta que se invente. Van con el
            # razonamiento y por el mismo motivo: si se quedan, se guardan en
            # la sesión, y el historial se le reinyecta al modelo como ejemplo
            # de cómo habla. Una traza falsa aprendida es una que va a repetir.
            raw_content, _inventadas = quitar_llamadas_inventadas(raw_content)
            if _inventadas:
                try:
                    from .bitacora import anotar
                    anotar(f"se invento {_inventadas} llamada(s) a herramienta "
                           f"en el chat y las enseño como si fueran reales",
                           donde="chat")
                except Exception:
                    pass
            # EL DIALECTO NATIVO, que es el otro y pasaba entero. Primero se
            # ENTIENDE y luego se quita: el 21-sep Ornith pidio buscar en
            # memoria con <tool_call> en vez de [MEMORY:search], y la peticion
            # se perdio —Violeta dijo «no lo tengo a mano», pidio buscar, nadie
            # la escucho, y el bloque crudo llego a la pantalla de Alfa—.
            _consultas_nativas = consultas_de_memoria_nativas(raw_content)
            # Guardado ANTES de quitarlos: si se traduce despues, ya no hay nada
            # que traducir. Es lo que convirtio esta rama en un callejon.
            _texto_nativo = raw_content
            raw_content, _nativas = quitar_tool_calls_nativas(raw_content)
            if _nativas:
                # Se anota igual que las inventadas, y por el mismo motivo:
                # saber cada cuanto pasa es la mitad de arreglarlo del todo.
                try:
                    from .bitacora import anotar
                    anotar(f"el modelo pidio {_nativas} herramienta(s) con su "
                           f"dialecto <tool_call> en el chat; "
                           f"{len(_consultas_nativas)} eran de memoria",
                           donde="chat")
                except Exception:
                    pass
            # LO QUE PIDIO EN SU DIALECTO, SE HACE. No se le manda a Alfa a
            # repetirlo. El 13 de octubre de 2026 le pidio «muestrame el
            # INDICE.md» y recibio «pidemelo otra vez» DOS VECES: Ornith emitia
            # `<tool_call>`, aqui solo se rescataban las de memoria, y el resto
            # iba a la basura. El chat sabe ejecutar herramientas --para eso
            # esta [AGENTE]-- y lo unico que faltaba era traducir.
            _instruccion_nativa = instruccion_de_tool_calls_nativas(_texto_nativo, user_message)
            if _nativas and not raw_content.strip() and not _consultas_nativas:
                if _instruccion_nativa:
                    raw_content = f"[AGENTE] {_instruccion_nativa} [/AGENTE]"
                else:
                    # No se entendio que queria. Sin esta linea la burbuja queda
                    # VACIA, y una burbuja vacia es indistinguible de que
                    # Violeta no funcione.
                    raw_content = ("Iba a usar una herramienta desde el chat y no "
                                   "he entendido cual. Dímelo con otras palabras y "
                                   "lo hago.")
            # Parsear bloques [MEMORY:*] ejecutándolos en backend
            clean_content, actions = self._parse_memory_blocks(raw_content)
            clean_content, animo = self._parse_animo(clean_content)
            memory_notes = []
            for action in actions:
                note = self._execute_memory_action(action, user=user)
                memory_notes.append(note)

            # LA SEGUNDA PASADA. Si el modelo pidió buscar, lo que se encontró
            # vuelve al modelo y contesta con ello. Ver _contestar_con_lo_buscado.
            consultas = [a.get("data", {}).get("query", "") for a in actions
                         if a.get("type") == "search"]
            # Las que pidio en su propio idioma valen igual que las nuestras.
            consultas += [q for q in _consultas_nativas if q not in consultas]
            if consultas:
                clean_content = self._contestar_con_lo_buscado(
                    clean_content, consultas, user_message, system, temperature, user)

            # Si hubo acciones, registrarlas en daily_log para auditoría
            if memory_notes:
                self.memory.add_daily_log(
                    f"Acciones de memoria: {'; '.join(memory_notes)}",
                    category="memory_ops",
                )

            # Parsear bloques [AGENTE] para handoff al agente
            clean_content, agent_instruction = self._parse_agent_blocks(clean_content)
            
            # Estos cinco se leen SIEMPRE al construir la respuesta, así que se
            # inicializan SIEMPRE. agent_model_used se quedó fuera de aquí al
            # añadir los dos cerebros y dejó a Violeta muda: cualquier "hola"
            # devolvía 500 con UnboundLocalError.
            agent_status = None
            agent_pending_step = None
            agent_history = None
            agent_final_answer = None
            agent_model_used = None
            
            if agent_instruction:
                # Lanzar run_agent_loop con la instruccion del bloque [AGENTE]
                try:
                    state = load_agent_state()
                    cwd = state.get("cwd", CWD_POR_DEFECTO)
                except Exception:
                    cwd = CWD_POR_DEFECTO
                
                # Guardar el backend/modelo de chat actual.
                # OJO con la tercera linea: router.select() no solo apunta a un
                # backend, le CAMBIA el .model a la instancia. Y chat y agente
                # comparten instancia cuando los dos son ollama_local. Sin
                # guardar esto, despues de una tarea del agente TODOS los
                # mensajes de chat salian del modelo del agente, con la barra
                # diciendo otra cosa. Ni se veia ni se avisaba.
                saved_backend = self.router.active_backend
                saved_model = self.router.active_model
                saved_backend_model = getattr(saved_backend, "model", None)
                
                # Cambiar al backend/modelo de agente si se especifico
                if agent_backend and agent_model:
                    self.router.select(agent_backend, agent_model)
                
                try:
                    agent_result = run_agent_loop(
                        instruction=agent_instruction,
                        router=self.router,
                        cwd=cwd,
                        max_steps=12,
                        auto_confirm=auto_confirm,
                        history=history,
                        approved_step=approved_step,
                    )
                finally:
                    # Restaurar el backend/modelo de chat, el .model incluido.
                    self.router.active_backend = saved_backend
                    self.router.active_model = saved_model
                    if saved_backend_model is not None:
                        saved_backend.model = saved_backend_model
                
                # Por defecto ERROR, no "done". Esta línea decía "done", y el
                # 2026-09-01 convirtió "el motor del agente está apagado" en
                # "¡Ya está listo! Lo he guardado en escrito_IA.txt". Si el
                # agente no dice que salió bien, salió mal.
                agent_status = agent_result.get("status") or (
                    "done" if agent_result.get("success") else "error")
                agent_pending_step = agent_result.get("pending_step")
                agent_history = agent_result.get("history")
                agent_final_answer = agent_result.get("final_answer")
                
                # Guardar qué modelo planificó los pasos del agente
                agent_model_used = agent_result.get("model_used", agent_model or "")
                
                # LOS FICHEROS QUE ALFA PIDIO VER, antes de lo que diga ella.
                #
                # Van en un bloque con vallas: asi los resalta el renderizador
                # que ya existe y `copiar.js` les pone su boton de copiar sin
                # tocar nada. Reutilizar lo que funciona en vez de inventar
                # otro camino para lo mismo.
                #
                # El contenido NO ha pasado por el modelo --`fs_mostrar` solo
                # le da un acuse-- asi que es byte a byte lo que hay en disco.
                for _m in (agent_result.get("mostrados") or []):
                    _cab = f"{_m.get('nombre','archivo')} · {_m.get('lineas',0)} líneas"
                    if _m.get("cortado"):
                        _cab += " · CORTADO por tamaño, no esta entero"
                    _salto = chr(10)
                    clean_content += (
                        _salto * 2 + f"**{_cab}**" + _salto * 2
                        + "```" + str(_m.get("lenguaje", "texto")) + _salto
                        + str(_m.get("contenido", "")) + _salto + "```")

                # Si el agente produce resultado, añadirlo a la respuesta
                if agent_status == "done" and agent_final_answer:
                    clean_content += f"\n\n{agent_final_answer}"
                elif agent_status == "needs_confirm":
                    # LO DE ARRIBA NO HA PASADO, Y HAY QUE DECIRLO.
                    #
                    # EL CASO — 16 de octubre de 2026. Alfa le pasó por
                    # Telegram los mensajes de Marc para organizarlos y
                    # Violeta contestó, con tabla y todo: «Tareas creadas
                    # (las he lanzado al sistema de tareas)». Debajo, esta
                    # línea. Las tareas NO se crearon: `tareas_crear` pide
                    # permiso, el bucle se detuvo ahí, y el párrafo del
                    # modelo --escrito antes de saberlo-- quedó arriba
                    # afirmando en pasado que ya estaba hecho.
                    #
                    # Alfa se fue a descansar creyendo que su semana estaba
                    # en el tablero. Pasó dos veces en la misma conversación.
                    #
                    # La regla ya existía y estaba en la rama de ERROR. Esta
                    # era la única de las cuatro sin el aviso, y la que más lo
                    # necesita: en un error el modelo suele quedarse a medias;
                    # cuando se para por permiso ya ha escrito su párrafo
                    # triunfal entero.
                    _que = ""
                    try:
                        _que = str((agent_pending_step or {}).get("action") or "")
                    except Exception:
                        pass
                    clean_content += (
                        "\n\n⏸️ **Esperando tu permiso"
                        + (f" para `{_que}`" if _que else "")
                        + ".** Nada de lo de arriba se ha ejecutado todavía: "
                        "si algo da a entender que ya está hecho, ignóralo, "
                        "no lo está.")
                elif agent_status == "parse_failed":
                    clean_content += "\n\nNo pude procesar la instrucción. ¿Puedes reformularla?"
                elif agent_status == "error":
                    # Queda escrito, no solo dicho. Un fallo que solo aparece
                    # en pantalla desaparece al cerrar el chat.
                    try:
                        from .bitacora import anotar
                        anotar("El agente no llegó a ejecutarse",
                               causa=str(agent_result.get("error", ""))[:300],
                               donde="agente")
                    except Exception:
                        pass
                    # El motivo va entero: sin él, Alfa no sabe que lo que
                    # tiene que hacer es encender el motor del agente.
                    clean_content += (
                        "\n\n⚠️ **No pude hacerlo.** El agente no llegó a ejecutarse: "
                        f"{agent_result.get('error', 'error desconocido')}\n\n"
                        "Si algo de lo de arriba da a entender que ya está hecho, "
                        "ignóralo: no lo está.")
                elif not agent_result.get("history"):
                    # "done" pero cero pasos: no tocó nada. Callarlo deja en
                    # pantalla solo lo que el modelo de chat se haya inventado.
                    clean_content += ("\n\n⚠️ El agente terminó sin ejecutar ningún paso, "
                                      "así que no se ha creado ni modificado nada.")

            result["content"] = clean_content
            result["memory_actions"] = memory_notes
            result["memory_actions_count"] = len(memory_notes)
            result["agent_status"] = agent_status
            result["agent_pending_step"] = agent_pending_step
            result["agent_history"] = agent_history
            result["agent_final_answer"] = agent_final_answer
            result["agent_model_used"] = agent_model_used
            # Lo que se recorto de los adjuntos SALE con la respuesta. Se
            # calculaba y se quedaba dentro: probandolo de punta a punta salio
            # `avisos_adjuntos: None` en el camino sin streaming, o sea que el
            # recorte se hacia y no se contaba, que es la mitad del fallo que
            # este trabajo venia a arreglar.
            if avisos_adj:
                result["avisos_adjuntos"] = avisos_adj
            # El ánimo sale CON la respuesta: la interfaz lo enciende al
            # terminar de leerla, que es cuando Alfa la está mirando.
            if animo:
                result["animo"] = animo

            # UN TURNO VACÍO NO SE GUARDA. Es la raíz de un bucle que se
            # alimenta solo: el historial se le inyecta al modelo como
            # transcripción "Usuario: ... / Violeta: ...", así que una
            # respuesta en blanco le enseña que después de su nombre no va
            # nada. El modelo imita el patrón, emite `\nVioleta:` —que es una
            # secuencia de parada— y devuelve vacío otra vez. Cada vacía hace
            # más probable la siguiente.
            #
            # El backend ya reintenta sin paradas cuando pasa; esto es el
            # segundo cierre, para que si alguna vez vuelve a colarse una, no
            # envenene la conversación entera.
            if (clean_content or "").strip():
                self.sessions.add_message(
                    self.current_session["id"],
                    "assistant",
                    clean_content,
                    result.get("backend_used", ""),
                    result.get("model_used", ""),
                )

        return result

    def get_greeting(self) -> dict:
        if self.memory.needs_user_name():
            return {
                "success": True,
                "content": "Hola. Soy Violeta, tu asistente de inteligencia autoprogramable. Antes de empezar, ¿cuál es tu nombre?",
                "backend_used": "local",
                "model_used": "builtin",
            }

        user = self.memory.get_user_name()
        profile = self.memory.get_user_profile(user) or {}
        recent = self.memory.get_recent_episodes(3, user)
        projects = self.memory.get_projects(user)
        daily = self.memory.get_daily_log(limit=3)

        lineas = []

        # "Primera vez" se decide por si HAY historia, no por el contador. El
        # contador decia 1 mientras los episodios hablaban del 26 de agosto, y
        # el saludo se contradecia en la misma frase.
        sesiones = profile.get("session_count", 0)
        if not recent and sesiones <= 1:
            lineas.append(f"Hola {user}, soy Violeta. Es la primera vez que trabajamos juntos.")
        elif sesiones <= 5:
            lineas.append(f"Hola {user}, soy Violeta. Ya hemos trabajado juntos unas cuantas veces.")
        else:
            lineas.append(f"Hola {user}, soy Violeta. Llevamos {sesiones} sesiones juntos.")

        # El resumen de una sesion sale de su primer mensaje, y el primer
        # mensaje suele ser "hola". "La ultima vez: Tema: hola, estas activa?"
        # es citarle de vuelta su propio saludo: no le recuerda nada de lo que
        # hicieron. Se busca hacia atras la primera sesion con tema de verdad.
        SALUDOS = ("hola", "buenas", "hey", "estas ahi", "estás ahí",
                   "estas activa", "estás activa", "que tal", "qué tal",
                   "prueba", "test", "sigues ahi", "sigues ahí")
        for ultimo in reversed(recent):
            resumen = (ultimo.get("summary") or "").strip().rstrip(".")
            tema = resumen.split("Tema:", 1)[-1].split(".")[0].strip().lower()
            if not resumen or (tema and tema.startswith(SALUDOS)):
                continue
            fecha = (ultimo.get("timestamp") or "")[:10]
            lineas.append(f"La última vez ({fecha}): {resumen[:120]}.")
            break

        if projects:
            activos = [p for p in projects if p.get("status") == "activo"]
            if activos:
                nombres = ", ".join(p["name"] for p in activos[-3:])
                lineas.append(f"Proyectos activos: {nombres}.")

        # Las lineas de auditoria interna NO son notas para Alfa. "Acciones de
        # memoria: [memoria] guardado en preference" no le dice nada a nadie.
        # Y "Sesion finalizada: Tema: hola, estas activa?. 59 mensajes" tampoco:
        # es ella contandole su propia contabilidad, y encima citandole de
        # vuelta lo que el escribio. Una nota reciente tiene que ser algo que
        # le sirva, no un recibo.
        RECIBOS = ("sesión finalizada", "sesion finalizada", "acciones de memoria")
        notas = [d for d in daily
                 if d.get("category") not in ("memory_ops", "session_end")
                 and "[memoria]" not in (d.get("entry") or "")
                 and not (d.get("entry") or "").lower().lstrip().startswith(RECIBOS)]
        if notas:
            entrada = (notas[-1].get("entry") or "").strip().rstrip(".")
            if entrada:
                lineas.append(f"Nota reciente: {entrada[:120]}.")

        # Lo pendiente va al final, que es lo que uno se lleva del saludo.
        # Entre try: un tablero roto no puede dejar a Violeta sin saludar.
        try:
            from .tareas import linea_pendientes
            pendiente = linea_pendientes()
            if pendiente:
                lineas.append(pendiente)
        except Exception:
            pass

        return {
            "success": True,
            "content": "\n".join(lineas) if lineas else f"Hola {user}, soy Violeta. ¿En qué trabajamos hoy?",
            "backend_used": "local",
            "model_used": "builtin",
        }

    def end_session(self):
        if not self.current_session:
            return

        messages = self.current_session.get("messages", [])
        if len(messages) < 2:
            return

        user = self.memory.get_user_name()
        user_msgs = [m["content"] for m in messages if m["role"] == "user"]

        summary = self._generate_summary(user_msgs)

        self.memory.add_episode(
            summary=summary,
            user=user,
            context=f"Sesión con {len(messages)} mensajes",
            session_id=self.current_session["id"],
            files_touched=[],
            projects_mentioned=[],
        )

        self.memory.add_daily_log(
            f"Sesión finalizada: {summary[:100]}",
            category="sesion",
        )

        self.current_session = None

    def _generate_summary(self, user_msgs: list) -> str:
        if not user_msgs:
            return "Conversación vacía"

        first_msg = user_msgs[0][:100]
        topics = []
        for msg in user_msgs[-5:]:
            lower = msg.lower()
            if any(w in lower for w in ["programa", "código", "función", "python", "javascript"]):
                topics.append("programación")
            elif any(w in lower for w in ["recuerda", "memoria", "guarda"]):
                topics.append("memoria")
            elif any(w in lower for w in ["diseña", "diseño", "css", "html", "ui", "avatar"]):
                topics.append("diseño")
            elif any(w in lower for w in ["instala", "configura", "setup"]):
                topics.append("configuración")
            elif any(w in lower for w in ["juego", "blender", "unity", "godot"]):
                topics.append("juego")
            elif any(w in lower for w in ["idea", "proyecto", "plan"]):
                topics.append("planificación")

        summary = f"Tema: {first_msg}"
        if len(user_msgs) > 1:
            summary += f". {len(user_msgs)} mensajes"
        if topics:
            summary += f" ({', '.join(set(topics))})"

        return summary

    def _build_context(self) -> str:
        personality_text = self.personality.to_context_string()
        memory_text = self.memory.to_context_string()

        conversation_text = ""
        if self.current_session and self.current_session.get("messages"):
            recent = self.current_session["messages"][-10:]
            # Cada turno se recorta. El historial se le reinyecta al modelo como
            # ejemplo de cómo habla, así que una respuesta mala se convierte en
            # una lección: el 2026-09-01 un razonamiento en inglés que se coló
            # una vez se quedó en la sesión y el modelo lo repitió turno tras
            # turno. Recortado, un turno malo no puede dominar el contexto.
            conversation_text = "\n".join(
                f"{'Usuario' if m['role'] == 'user' else 'Violeta'}: "
                f"{m['content'][:TOPE_TURNO]}"
                for m in recent
            )

        # Obtener sesiones para el índice
        sessions = self.sessions.list_all()

        # Obtener cwd del agente
        try:
            from .agent_mode import load_agent_state
            state = load_agent_state()
            cwd = state.get("cwd", CWD_POR_DEFECTO)
        except Exception:
            cwd = CWD_POR_DEFECTO

        return build_system_prompt(
            personality_context=personality_text,
            memory_context=memory_text,
            conversation=conversation_text,
            include_tools=False,
            include_agent=True,
            cwd=cwd,
            sessions=sessions,
        )

    def get_status(self) -> dict:
        backends = self.router.list_backends()
        active = None
        for b in backends:
            if b["active"]:
                active = b
                break
        return {
            "name": self.personality.name,
            "project": self.personality.project,
            "active_backend": active,
            "session_id": self.current_session["id"] if self.current_session else None,
            "message_count": len(self.current_session.get("messages", [])) if self.current_session else 0,
            "episodes_count": len(self.memory.get_all_episodes()),
            "user": self.memory.get_user_name(),
            "projects_count": len(self.memory.get_projects()),
        }

    def __repr__(self):
        return f"VioletaAgent(name={self.personality.name})"
