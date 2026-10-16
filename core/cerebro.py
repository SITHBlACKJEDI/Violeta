"""Qué cerebro lleva Violeta puesto ahora mismo.

Alfa le preguntó en el chat qué modelo era y no supo contestar. Es de las cosas
que más delatan a una aplicación: la que está corriendo el modelo debería ser
la primera en saber cuál es.

Y no es solo cortesía. De aquí salen cuatro cosas que hacen falta:

    QUIÉN ES        para que pueda contestarlo, y para que note si cambias
                    de modelo a mitad de una sesión de tres horas
    CUÁNTO CABE     el contexto real del modelo, que es el denominador del
                    contador de tokens
    QUÉ SABE HACER  ver imágenes, razonar, usar herramientas — para enseñar
                    solo los interruptores que ese modelo tiene de verdad.
                    Un ojo apagado en un modelo sin visión es una promesa
                    falsa
    SI CABE         cuánta memoria ocupa, para avisar antes de que dos
                    modelos se peleen por la RAM

DE DÓNDE SALE. Se le pregunta a quien lo está sirviendo, nunca se adivina por
el nombre:

    Ollama      /api/show da context_length y `capabilities`, que es una lista
                explícita: ['completion', 'vision', 'tools', 'thinking']
    llama.cpp   /props da n_ctx y la ruta del .gguf que tiene cargado

Un nombre de archivo no dice si un modelo ve imágenes. El servidor sí.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import requests

ESPERA = 6

# Cuanto vale una respuesta antes de volver a preguntar. El prompt se arma en
# CADA mensaje, y sin esto la suite de tests paso de 9 a 68 segundos: cada
# construccion salia a la red dos veces. Diez segundos es de sobra para que
# Alfa cambie de modelo en el selector y lo note al mensaje siguiente.
VIGENCIA = 10.0
_ULTIMA: tuple[float, dict] | None = None

# Lo que se guarda entre preguntas. Preguntarle a Ollama por cada mensaje es
# una ida y vuelta que no aporta: un modelo no cambia de capacidades solo.
_CACHE: dict[str, dict] = {}

# 127.0.0.1 Y NUNCA "localhost". Medido el 2026-09-06 en esta maquina:
#
#     GET http://localhost:8080/v1/models    2.014 ms
#     GET http://127.0.0.1:8080/v1/models        2 ms
#
# Mil veces mas caro, en cada peticion. Windows resuelve "localhost" a ::1
# primero, el servidor solo escucha en IPv4, y el intento fallido agota su
# plazo antes de reintentar. Un turno de chat hacia cuatro peticiones a
# servidores locales: ocho segundos regalados.
#
# Esto ya estaba aprendido y escrito en core/red.py y unas lineas mas abajo
# en este mismo archivo, y aun asi las URLs decian localhost. Por eso hay una
# prueba que lo vigila: tests/test_localhost.py
OLLAMA = "http://127.0.0.1:11434"
LLAMACPP = "http://127.0.0.1:8080"


def _puerto_abierto(host: str, puerto: int, espera: float = 0.12) -> bool:
    """¿Hay algo escuchando ahí? Es una pregunta de socket, no de HTTP.

    Preguntarlo con `requests.get` costaba CUATRO SEGUNDOS cuando el servidor
    estaba apagado: la librería reintenta y da vueltas antes de rendirse. Y
    esto se pregunta en cada construcción del prompt, varias veces por
    mensaje. El 2026-09-03, con llama-server parado, Alfa esperaba 40 segundos
    por una respuesta que el modelo generaba en 12: los otros 28 eran esto.

    Un socket a un puerto cerrado en localhost falla en milisegundos.

    El tiempo de espera es 0,12 s y no mas: Windows no rechaza la conexion a
    un puerto cerrado, se queda callado, asi que la sonda SIEMPRE agota el
    plazo cuando el servidor esta apagado. Con 0,35 s eso eran 350 ms por
    sonda, varias por mensaje. En localhost, lo que va a contestar contesta en
    un milisegundo.
    """
    import socket
    try:
        with socket.create_connection((host, puerto), timeout=espera):
            return True
    except Exception:
        return False


# 127.0.0.1 y no "localhost": el nombre obliga a resolverlo, y en Windows eso
# prueba primero ::1 (IPv6), espera, y luego IPv4. Medido: 700 ms por sonda
# solo en eso. Con la IP son 2 ms.
def _llamacpp_vivo() -> bool:
    return _puerto_abierto("127.0.0.1", 8080)


def _ollama_vivo() -> bool:
    return _puerto_abierto("127.0.0.1", 11434)


def _modelos_vivos() -> list:
    """Lo que llama-server dice servir AHORA MISMO. Vacio si no contesta.

    Apartado en su propia funcion para poder probar a quien decide el arranque
    sin fingir una respuesta HTTP: fingir el transporte prueba el transporte,
    no la decision.
    """
    try:
        r = requests.get(f"{LLAMACPP}/v1/models", timeout=2)
        return [m["id"] for m in (r.json().get("data") or [])]
    except Exception:
        return []

# Contexto por defecto cuando el servidor no lo dice. Conservador a propósito:
# pasarse de largo corta la respuesta a mitad; quedarse corto solo desaprovecha.
CONTEXTO_SUPUESTO = 8192


def _de_ollama(modelo: str) -> dict:
    if not _ollama_vivo():
        raise ConnectionError("Ollama no esta escuchando en el 11434")
    r = requests.post(f"{OLLAMA}/api/show", json={"model": modelo}, timeout=ESPERA)
    d = r.json()
    info = d.get("model_info") or {}
    # La clave del contexto lleva el nombre de la familia delante
    # ('qwen35.context_length'), asi que se busca por el sufijo.
    contexto = next((v for k, v in info.items()
                     if k.endswith("context_length") and isinstance(v, int)), 0)
    det = d.get("details") or {}
    # LO QUE DECLARA EL MODELO NO ES LO QUE SE LE SIRVE.
    #
    # qwen3.5 declara 262.144 y Violeta lo pintaba en el contador. `ollama ps`
    # decia CONTEXT 4096. El contador enseñaba un denominador que nadie estaba
    # dando: la barra iba al 2% con la ventana ya llena y el prompt ya cortado.
    # El numero honesto es el que se PIDE, y quien lo decide es core/ficha.py.
    from core.ficha import ventana
    servido = ventana(modelo, declarada=contexto)
    return {
        "modelo": modelo,
        "servidor": "Ollama",
        "contexto": servido,
        "contexto_declarado": contexto or 0,
        "contexto_agente": ventana(modelo, declarada=contexto, agente=True),
        "contexto_seguro": bool(contexto),
        "capacidades": list(d.get("capabilities") or []),
        "tamano": det.get("parameter_size", ""),
        "familia": det.get("family", ""),
        "cuantizacion": det.get("quantization_level", ""),
    }


def _de_llamacpp(modelo: str) -> dict:
    """Ficha de llama.cpp. Lo publica TODO, solo que repartido.

    La primera version dio capacidades vacias porque busque una lista al
    estilo de Ollama y no la hay. Esta todo, en tres sitios distintos:

        modalities          {'vision': False, 'video': False, 'audio': False}
        chat_template_caps  supports_tools, supports_preserve_reasoning...
        /v1/models meta     n_ctx_train, n_params, size

    Nunca se adivina por el nombre del archivo: un .gguf no dice si ve
    imagenes, y el servidor si.
    """
    if not _llamacpp_vivo():
        raise ConnectionError("llama-server no esta escuchando en el 8080")

    # PRIMERO `/v1/models`, que es gratis y dice si el modelo esta CARGADO.
    #
    # 16 de septiembre de 2026, 23:54: se reinicio Violeta y a los cuatro
    # segundos, sin ningun chat, el router levanto un hijo cargando 20 GB.
    # Reproducido a las 23:59 con UNA llamada a /api/cerebro: 9,9 s y el
    # modelo cargado. La causa era la peticion de abajo —`/props?model=X`—
    # porque en modo router, para contestar por un modelo, el router tiene
    # que levantar al hijo que lo tiene. Un sondeo de la interfaz pagaba los
    # 20 GB que por diseño (server.py) se pagan en el PRIMER MENSAJE.
    #
    # Asi que si el router dice `unloaded`, no se le pregunta nada por ese
    # modelo: la ficha sale del preset y del meta, y se marca provisional
    # para que `describir` no la cachee. Un servidor clasico no trae `status`
    # y se le pregunta como siempre.
    maximo = 0
    tamano = ""
    cargado = None            # None = no se sabe (servidor clasico)
    try:
        m = requests.get(f"{LLAMACPP}/v1/models", timeout=ESPERA).json()
        entradas = m.get("data") or [{}]
        mio = next((e for e in entradas if e.get("id") == modelo), entradas[0])
        meta = mio.get("meta") or {}
        maximo = meta.get("n_ctx_train") or 0
        params = meta.get("n_params") or 0
        if params:
            tamano = f"{params / 1e9:.0f}B"
        estado_m = (mio.get("status") or {}).get("value")
        if estado_m:
            cargado = estado_m == "loaded"
    except Exception:
        pass

    if cargado is False:
        from core.motores import contexto_declarado
        contexto = contexto_declarado(modelo)
        return {
            "modelo": modelo,
            "servidor": "llama.cpp",
            "contexto": contexto or CONTEXTO_SUPUESTO,
            "contexto_seguro": bool(contexto),
            "contexto_maximo": maximo,
            # Sin preguntarle al hijo no se sabe si ve imagenes o usa
            # herramientas. Se dice que no se sabe; no se dice que no.
            "capacidades": [],
            "tamano": tamano,
            "familia": "",
            "archivo": "",
            "dormido": False,
            "cargado": False,
            "provisional": True,
        }

    # `?model=` ES OBLIGATORIO EN MODO ROUTER.
    #
    # Sin el parametro, el router contesta con SUS datos, no con los del
    # modelo: n_ctx null, model_path "none", ninguna capacidad. La ficha
    # decia entonces 8.192 tokens de ventana —el valor supuesto— y una sola
    # capacidad, "completion", asi que la interfaz escondia los interruptores
    # de herramientas y razonamiento de un modelo que hace las dos cosas.
    #
    # Con el nombre delante contesta el hijo que tiene el modelo: 32.768 de
    # ventana y supports_tools true. El servidor clasico ignora el parametro
    # que no conoce, asi que esto vale para los dos.
    d = requests.get(f"{LLAMACPP}/props", params={"model": modelo},
                     timeout=ESPERA).json()
    ajustes = d.get("default_generation_settings") or {}
    contexto = ajustes.get("n_ctx") or d.get("n_ctx") or 0
    if not contexto:
        # EL ROUTER NO CONTESTA `/props`. Devuelve n_ctx: null, model_path:
        # "none" y total_slots: null, porque el que sabe eso es el proceso
        # HIJO que tiene el modelo, no el que reparte.
        #
        # Sin esta linea la ficha caia en CONTEXTO_SUPUESTO y el contador
        # decia 8.192 cuando el preset declara 32.768. Visto el 2026-09-06 en
        # la interfaz, a los diez minutos de dejar el router por defecto.
        #
        # El numero de verdad esta en data/llamacpp_presets.ini, que es quien
        # arranca a ese hijo.
        from core.motores import contexto_declarado
        contexto = contexto_declarado(modelo)
    ruta = d.get("model_path") or ""

    capacidades = ["completion"]
    caps = d.get("chat_template_caps") or {}
    if caps.get("supports_tools") or caps.get("supports_tool_calls"):
        capacidades.append("tools")
    if caps.get("supports_preserve_reasoning") or caps.get("supports_reasoning_effort"):
        capacidades.append("thinking")
    if (d.get("modalities") or {}).get("vision"):
        capacidades.append("vision")

    # `maximo` y `tamano` ya vienen del `/v1/models` de arriba: el maximo del
    # modelo frente a lo que este arranque esta sirviendo. Alfa lanza
    # llama-server con -c, y saber que tiene 32K puestos de los 262K que
    # aguanta es justo lo que necesita para decidir si relanzarlo.
    return {
        "modelo": modelo or d.get("model_alias") or Path(ruta).stem,
        "servidor": "llama.cpp",
        "contexto": contexto or CONTEXTO_SUPUESTO,
        "contexto_seguro": bool(contexto),
        "contexto_maximo": maximo,
        "capacidades": capacidades,
        "tamano": tamano,
        "familia": "",
        "archivo": Path(ruta).name if ruta else "",
        "dormido": bool(d.get("is_sleeping")),
    }


def describir(backend: str, modelo: str, refrescar: bool = False) -> dict:
    """Ficha del modelo. Vacía y con `error` si su servidor no contesta."""
    clave = f"{backend}::{modelo}"
    if not refrescar and clave in _CACHE:
        return dict(_CACHE[clave])
    ficha = {"modelo": modelo, "servidor": backend, "contexto": CONTEXTO_SUPUESTO,
             "contexto_seguro": False, "capacidades": [], "error": ""}
    if backend == "llamacpp":
        # llama.cpp fija el contexto AL ARRANCAR (`-c`), no por peticion. Con
        # el motor apagado no hay a quien preguntarle, pero el numero esta
        # escrito en data/motores.json: leerlo es mejor que suponer 8.192.
        from core.motores import contexto_declarado
        if (c := contexto_declarado(modelo)):
            ficha["contexto"] = c
    try:
        if backend == "llamacpp":
            ficha = _de_llamacpp(modelo)
        elif backend and backend.startswith("ollama"):
            ficha = _de_ollama(modelo)
    except Exception as e:
        ficha["error"] = f"{type(e).__name__}: {e}"[:120]
        ficha["vivo"] = False
        return ficha          # un fallo NO se cachea: puede estar arrancando
    ficha["vivo"] = True
    ficha["backend"] = backend
    # Una ficha PROVISIONAL —modelo sin cargar, sin preguntarle al hijo— no
    # se cachea: la siguiente consulta, ya con el modelo cargado por un
    # mensaje de verdad, tiene que traer las capacidades. Si se guardara, la
    # interfaz esconderia los interruptores hasta reiniciar Violeta.
    if not ficha.get("provisional"):
        _CACHE[clave] = dict(ficha)
    return ficha


def _mayor_de_ollama() -> str:
    """El modelo local mas grande. Solo se usa como ultimo recurso."""
    try:
        d = requests.get(f"{OLLAMA}/api/tags", timeout=3).json()
        locales = [m for m in d.get("models", [])
                   if not m["name"].endswith("-cloud")]
        return max(locales, key=lambda m: m.get("size", 0))["name"] if locales else ""
    except Exception:
        return ""


def _ruta_seleccion() -> Path:
    base = os.environ.get("VIOLETA_DATA_DIR")
    return (Path(base) if base else Path(__file__).parent.parent / "data") / "model_selections.json"


def par_valido(backend: str, modelo: str) -> bool:
    """Que ese modelo exista de verdad en ese backend.

    En disco habia `agent_backend: llamacpp` con `agent_model:
    qwen3-coder:30b`, que es un modelo de Ollama. Ese par no existe en ninguna
    parte, y no falla al guardarse: falla la primera vez que Alfa le pide algo
    al agente, cuando ya no se ve de donde vino. Se guardan por separado
    --backend por un lado, modelo por otro-- asi que se pueden desparejar
    cambiando solo uno.
    """
    if not backend or not modelo:
        return False
    try:
        if backend == "llamacpp":
            if not _llamacpp_vivo():
                # APAGADO NO ES INVALIDO.
                #
                # Esto devolvia False y la seleccion de Alfa se tiraba a la
                # basura cada vez que llama-server no estaba levantado: elegia
                # Qwen3.6-35B-A3B, apagaba el servidor, y Violeta se pasaba
                # sola a otro modelo sin decir nada. Un motor declarado en
                # data/motores.json es una eleccion legitima; lo que falta es
                # arrancarlo, no cambiar de modelo a espaldas del usuario.
                from core.motores import modelos_declarados
                return modelo in modelos_declarados()
            r = requests.get(f"{LLAMACPP}/v1/models", timeout=3)
            if modelo in [m["id"] for m in (r.json().get("data") or [])]:
                return True
            from core.motores import modelos_declarados
            return modelo in modelos_declarados()
        if backend.startswith("ollama"):
            if not _ollama_vivo():
                return False
            r = requests.get(f"{OLLAMA}/api/tags", timeout=3)
            return modelo in [m["name"] for m in (r.json().get("models") or [])]
        if backend == "anthropic":
            # Sin llave no vale ningun par: el motor no puede contestar. Y con
            # llave, que el modelo este de verdad en SU cuenta --no todas
            # tienen los mismos--. Sin esta rama caia al `return True` del
            # final y cualquier nombre inventado se daba por bueno hasta
            # fallar en el primer mensaje, que es justo lo que `par_valido`
            # existe para evitar.
            from backends.anthropic_backend import AnthropicBackend
            b = AnthropicBackend()
            return bool(b.llave) and modelo in b.list_models()
    except Exception:
        return False   # el servidor no contesta: no se puede prometer que valga
    return True


def _pesa_ollama(modelo: str) -> float:
    """Cuantos GB ocupa un modelo de Ollama, segun Ollama."""
    try:
        if not _ollama_vivo():
            return 0.0
        r = requests.get(f"{OLLAMA}/api/tags", timeout=3)
        for m in (r.json().get("models") or []):
            if m.get("name") == modelo:
                return round((m.get("size") or 0) / 2**30, 1)
    except Exception:
        pass
    return 0.0


def diagnostico() -> dict:
    """Si los dos cerebros caben a la vez, y que hacer si no.

    EL PROBLEMA MEDIDO el 2026-09-02. Con llama-server sirviendo Qwen3.6
    ocupaba 22 GB y quedaban 0,6 GB libres. Ollama NO PODIA MANTENER
    CARGADO qwen3.5, asi que lo descargaba en cuanto terminaba, y el
    siguiente mensaje del chat volvia a leerlo entero del disco.

    Cada mensaje pagaba una carga completa:

        chat por Ollama, modelo expulsado cada vez      62 s
        chat por llama.cpp, modelo ya en memoria        16 s

    Cuatro veces mas lento por repartir la memoria entre dos runtimes que no
    se hablan. Y sin decir una palabra: Alfa solo veia que Violeta iba lenta,
    y una vez un timeout de 300 segundos que parecia un error de red.

    LA REGLA: un runtime a la vez. Si llama.cpp esta sirviendo y no queda
    sitio, el chat va tambien por llama.cpp -- un modelo en memoria, sin
    turnarse.
    """
    from .reposo import memoria, dormida
    m = memoria()
    libre = m.get("libre_gb") or 0

    # Dormida no hay nada que avisar: no se va a cargar ningún modelo, así que
    # no hay pelea por la RAM. El aviso se quedaba en pantalla diciendo que
    # quedaban 3,8 GB cuando ya había 19,8 y estaba dormida — un letrero que
    # no se entera de que el problema se acabó.
    if dormida():
        return {"caben": True, "llamacpp_vivo": False, "libre_gb": libre,
                "dormida": True, "motivo": "", "consejo": ""}

    llamacpp_vivo = _llamacpp_vivo()

    if not llamacpp_vivo:
        return {"caben": True, "llamacpp_vivo": False, "libre_gb": libre,
                "motivo": "", "consejo": ""}

    guardado = {}
    try:
        import json
        guardado = json.loads(_ruta_seleccion().read_text(encoding="utf-8"))
    except Exception:
        pass
    modelo_chat = guardado.get("chat_model") or "qwen3.5:9b"
    hace_falta = _pesa_ollama(modelo_chat)

    # Margen de 1,5 GB: entrar justo significa entrar y expulsar otra cosa.
    caben = libre > hace_falta + 1.5
    if caben:
        return {"caben": True, "llamacpp_vivo": True, "libre_gb": libre,
                "hace_falta_gb": hace_falta, "motivo": "", "consejo": ""}
    return {
        "caben": False, "llamacpp_vivo": True, "libre_gb": libre,
        "hace_falta_gb": hace_falta,
        "motivo": (f"llama.cpp tiene la memoria ocupada y quedan {libre} GB "
                   f"libres. {modelo_chat} necesita {hace_falta} GB, asi que "
                   f"Ollama lo descarga despues de cada mensaje y el siguiente "
                   f"vuelve a leerlo del disco entero."),
        "consejo": ("Mientras llama.cpp este sirviendo, el chat va tambien por "
                    "llama.cpp: un solo modelo en memoria y cuatro veces mas "
                    "rapido. Para volver a usar el modelo pequeño en el chat, "
                    "para llama-server."),
    }


def seleccion_guardada() -> dict:
    """El par que Alfa ELIGIÓ, sin la mudanza de emergencia aplicada encima.

    `seleccion_activa()` puede devolver un chat mudado a llama.cpp cuando no
    caben los dos. Eso está bien para servir, y está MAL para decidir qué
    soltar: `core/sitio.py` preguntaba por los dos carriles, veía el mismo
    servidor en ambos —porque la mudanza ya había ocurrido— y concluía que no
    había sitio que hacer. La solución de emergencia le quitaba el turno a la
    buena.

    Aquí está lo que hay guardado y nada más. Vacío si no hay archivo.
    """
    try:
        import json
        return json.loads(_ruta_seleccion().read_text(encoding="utf-8"))
    except Exception:
        return {}


def _mudar_si_no_caben(par: dict) -> dict:
    """Si no caben los dos, el chat se muda al runtime que ya tiene su modelo.

    Repartir la memoria entre dos runtimes que no se hablan hace que cada
    mensaje pague una carga completa: 62 s frente a 16 s, medido el 2 de
    septiembre de 2026.

    Esto es el ÚLTIMO recurso, no el primero. Antes de llegar aquí,
    `core/sitio.py` intenta soltar el cerebro que no se está usando, que es
    mejor porque le deja a Alfa el modelo que eligió. Mudarlo le cambia el
    modelo por debajo, y eso sólo se hace cuando no queda otra: cuando el otro
    carril está ocupado o se acaba de usar y no se puede soltar.

    Sólo si llama.cpp está VIVO. Mudar el chat a un servidor apagado deja a
    Alfa sin chat: el agente puede esperar a que arranque, una conversación no.
    """
    if par.get("agent_backend") != "llamacpp" or par.get("agente_apagado"):
        return par

    # UN MODELO DE NUBE NO COMPITE POR ESTA MEMORIA, asi que no hay nada que
    # repartir y no hay motivo para mudarlo. Alfa elige nube PRECISAMENTE
    # cuando su maquina esta ocupada --programando en Operiva, con dos brokers
    # y TradingView abiertos--, que es justo cuando `diagnostico()` dice que no
    # caben. Sin esto, Violeta le devolveria a local a escondidas en el unico
    # momento en que menos le conviene.
    #
    # Mismo fallo de alcance que tuvo el reposo hasta el 26 de septiembre:
    # preguntaba «¿estan los dos cargados?» cuando la pregunta es «¿este gasta
    # memoria de esta maquina?».
    from backends.ollama_backend import es_de_nube
    if es_de_nube(par.get("chat_model")):
        return par

    d = diagnostico()
    if d["caben"]:
        return par
    return {**par,
            "chat_backend": "llamacpp",
            "chat_model": par["agent_model"],
            "chat_mudado": d["motivo"]}


# El orden en que se busca quien sirve un modelo huerfano. Lo local primero: si
# `ornith-1.5-35b` esta en llama.cpp y en Ollama, se prefiere el que no manda
# nada a internet. La nube la ultima, y solo si es la unica que lo tiene.
#
# ANTHROPIC VA EL ULTIMO, y a proposito: si un modelo huerfano puede
# resolverse sin pagar, se resuelve sin pagar. Ademas solo puede ganar con los
# `claude-*`, que no los sirve nadie mas.
_MOTORES = ("llamacpp", "ollama_local", "ollama_cloud", "anthropic")


def _arreglar_chat(par: dict) -> dict:
    """Que el par del CHAT exista, igual que se exige el del agente.

    EL FALLO — 11 de octubre de 2026. En disco habia `chat_backend:
    ollama_cloud` con `chat_model: ornith-1.5-35b`. Ornith es un modelo local:
    no esta en api.ollama.com y nunca lo estuvo. Cada mensaje del chat salia a
    internet a pedir un modelo que vive en el disco duro de Alfa y volvia con
    un 401 en ingles, en un segundo. La barra mostraba «ornith-1.5-35b», que es
    el MODELO, asi que desde la pantalla parecia todo correcto.

    `par_valido()` existe desde el 15 de septiembre y su docstring describe
    este fallo exacto. Se llamaba en dos sitios, los dos para el par del
    agente. Al del chat no lo miraba nadie. Pieza construida y enchufada a
    medias, que es el fallo que mas se repite aqui.

    MANDA EL MODELO, NO EL MOTOR. Es lo que Alfa eligio y lo que la barra le
    enseña; el motor es fontaneria. Se le pone el que SI sirve ese modelo. Solo
    si el modelo no esta en ninguna parte se cambia de modelo, y entonces se
    dice: un cambio callado le deja preguntandose por que contesta raro, que es
    peor que un error a la cara.
    """
    b, m = par.get("chat_backend"), par.get("chat_model")
    if not m or par_valido(b, m):
        return par

    for cand in _MOTORES:
        if cand != b and par_valido(cand, m):
            return {**par, "chat_backend": cand, "chat_motor_corregido": b or "(vacio)"}

    # Ni ahi: el modelo ya no existe en ninguna parte. Pasa con los `:cloud`
    # que Ollama retira --probados siete el 26 de septiembre, seis daban 410--
    # y con cualquier modelo que Alfa borre del disco.
    #
    # Y SE CAE A LO DECLARADO EN LOCAL, no a Ollama ni a la nube. Caer a la
    # nube seria lo peor: un modelo retirado llevaria a Violeta a sacar la
    # conversacion a internet sin que nadie lo haya pedido.
    from core.motores import modelo_de_arranque
    if (preferido := modelo_de_arranque()):
        return {**par, "chat_backend": "llamacpp", "chat_model": preferido,
                "chat_por_descarte": m}
    return {**par,
            "chat_backend": "ollama_local",
            "chat_model": _mayor_de_ollama(),
            "chat_por_descarte": m}


def seleccion_activa() -> dict:
    """El par chat/agente que rige AHORA. La unica fuente de verdad.

    Estaba en dos sitios --el endpoint del servidor calculaba el par por
    defecto, y este modulo leia el archivo-- y las dos versiones se
    contradecian en cuanto el archivo no existia. Ahora lo decide esta
    funcion y el endpoint la llama.

    El agente arranca con LO MEJOR QUE HAYA VIVO, no con lo que yo escribiera
    aqui: Qwen3.6 por llama.cpp si su servidor esta levantado, y si no, Ollama,
    que siempre esta. Cuando Violeta se instale, esto decidira que cerebro usa
    en la maquina de quien la compre sin que tenga que saber nada de esto.
    """
    global _ULTIMA
    if _ULTIMA and time.monotonic() - _ULTIMA[0] < VIGENCIA:
        return dict(_ULTIMA[1])

    guardado = {}
    try:
        import json
        guardado = json.loads(_ruta_seleccion().read_text(encoding="utf-8"))
    except Exception:
        pass

    if par_valido(guardado.get("agent_backend"), guardado.get("agent_model")):
        # AQUÍ ESTABA EL AGUJERO, hasta el 15 de septiembre de 2026.
        #
        # Este `return` salía cuarenta líneas por encima de la comprobación de
        # memoria, así que la regla de «un runtime a la vez» —medida el 2 de
        # septiembre, 62 s contra 16 s— sólo se aplicaba cuando NO había nada
        # guardado. Es decir: nunca, para cualquiera que haya elegido sus
        # modelos en la interfaz, que es lo primero que hace todo el mundo.
        #
        # Alfa esperó nueve minutos por cuatro líneas con los dos cargados. El
        # aviso se calculaba, se le enseñaba en pantalla, y no actuaba nadie.
        # La pieza estaba hecha y no estaba enchufada.
        par = _mudar_si_no_caben(_arreglar_chat(dict(guardado)))
        _ULTIMA = (time.monotonic(), dict(par))
        return par

    # SIN NADA GUARDADO, MANDA LO DECLARADO. NO UN NOMBRE ESCRITO AQUI.
    #
    # Aqui habia `qwen3-coder:30b` a pelo, y ese es el respaldo que se colaba
    # una y otra vez: bastaba con que data/model_selections.json no existiera
    # --lo borra `limpiar.py`-- o que llama-server estuviera apagado. Alfa veia
    # el agente puesto en un modelo que no habia elegido y que contradice el
    # SPEC, que dice Qwen3.6-35B-A3B por llama.cpp.
    #
    # Lo declarado en data/motores.json es la preferencia, este o no encendido.
    # Y DENTRO DE LO DECLARADO, EL QUE ALFA MARQUE con `arranque`: sus presets
    # tienen qwen3.6 escrito arriba del todo, asi que «el primero de la lista»
    # le abria Violeta en un modelo que no es el que queria. Pedido el 16 de
    # octubre de 2026: el arranque es Ornith por llama.cpp.
    from core.motores import modelo_de_arranque
    preferido = modelo_de_arranque()
    agente = {}
    if _llamacpp_vivo():
        vivos = _modelos_vivos()
        if vivos:
            agente = {"agent_backend": "llamacpp",
                      "agent_model": preferido if preferido in vivos else vivos[0]}
    if not agente and preferido:
        agente = {"agent_backend": "llamacpp", "agent_model": preferido,
                  "agente_apagado": True}
    if not agente:
        # Ni encendido ni declarado: el mayor de Ollama, y se dice que es un
        # apaño, no una preferencia.
        agente = {"agent_backend": "ollama_local",
                  "agent_model": _mayor_de_ollama(),
                  "agente_por_descarte": True}

    # EL CHAT ABRE DONDE ABRA EL AGENTE, no en Ollama.
    #
    # Aqui habia `ollama_local` + `qwen3.5:9b` escritos a pelo, y era el ultimo
    # sitio por donde Ollama se colaba de predeterminado sin que nadie lo
    # eligiera. Alfa, el 16 de octubre: «si quiero algun modelo local de ollama
    # yo lo seleccionare».
    #
    # Y van al MISMO porque un runtime a la vez: repartir la memoria entre dos
    # que no se hablan son 62 s por mensaje frente a 16 s, medido el 2 de
    # septiembre. Abrir en dos modelos distintos paga esa cuenta desde el
    # primer mensaje y sin que nadie lo haya pedido.
    chat = {"chat_backend": guardado.get("chat_backend") or agente["agent_backend"],
            "chat_model": guardado.get("chat_model") or agente["agent_model"]}

    # Si no caben los dos, el chat se muda al runtime que ya tiene el modelo
    # cargado. Repartir la memoria entre dos runtimes que no se hablan hace que
    # cada mensaje pague una carga completa: 62 s frente a 16 s, medido.
    # Solo si llama.cpp esta VIVO. Mudar el chat a un servidor apagado deja a
    # Alfa sin chat: el agente puede esperar a que arranque, una conversacion
    # no.
    par = _mudar_si_no_caben(_arreglar_chat({**chat, **agente}))
    _ULTIMA = (time.monotonic(), dict(par))
    return par


def _seleccion() -> dict:
    return seleccion_activa()


def estado(refrescar: bool = False) -> dict:
    """Los dos cerebros a la vez: el del chat y el del agente."""
    s = _seleccion()
    return {
        "chat": describir(s.get("chat_backend", ""), s.get("chat_model", ""), refrescar),
        "agente": describir(s.get("agent_backend", ""), s.get("agent_model", ""), refrescar),
    }


# --- Lo que se le cuenta a ella ------------------------------------------

_NOMBRES = {"vision": "ver imágenes", "tools": "usar herramientas",
            "thinking": "razonar antes de contestar",
            "completion": "escribir texto", "embedding": "medir parecidos"}


def _frase(f: dict, papel: str) -> str:
    if not f.get("vivo"):
        return f"{papel}: {f.get('modelo') or 'ninguno'} (su servidor no responde ahora mismo)"
    partes = [f"{papel}: {f['modelo']} por {f['servidor']}"]
    if f.get("tamano"):
        partes.append(f["tamano"])
    if f.get("contexto_seguro"):
        partes.append(f"{f['contexto']:,} tokens de contexto".replace(",", "."))
    caps = [_NOMBRES.get(c, c) for c in f.get("capacidades", []) if c != "completion"]
    if caps:
        partes.append("sabe " + ", ".join(caps))
    return " · ".join(partes)


def aviso_memoria() -> str:
    """Lo que se le enseña a Alfa cuando el chat se ha mudado de runtime.

    Cambiarle el modelo por debajo sin decirselo es de las cosas que hacen que
    una aplicacion parezca embrujada: pregunta que modelo es, sale otro, y no
    hay explicacion en ninguna parte.
    """
    d = diagnostico()
    if d["caben"]:
        return ""
    return d["motivo"] + " " + d["consejo"]


def bloque_prompt() -> str:
    """El párrafo que se le mete en el prompt para que sepa quién la mueve.

    Va en el prompt y no como herramienta a propósito: preguntarle "¿qué
    modelo eres?" no debería costar una vuelta entera del modelo llamando a
    una herramienta para averiguar algo que ya se sabe antes de empezar.
    """
    e = estado()
    return (
        "TU CEREBRO AHORA MISMO (dato real, léelo de aquí; no lo adivines "
        "ni digas que no puedes saberlo):\n"
        f"  {_frase(e['chat'], 'En el chat')}\n"
        f"  {_frase(e['agente'], 'En modo agente')}\n"
        "Si Alfa te pregunta qué modelo eres, contéstale con esto. Puede "
        "cambiarlo cuando quiera desde el selector, así que si te lo pregunta "
        "otra vez más tarde, vuelve a mirar aquí: puede no ser el mismo."
    )


def huella() -> str:
    """Identifica el par puesto. Si cambia, es que Alfa cambió de modelo."""
    e = estado()
    return f"{e['chat'].get('modelo','')}|{e['agente'].get('modelo','')}"


def olvidar() -> None:
    """Se llama cuando Alfa cambia de modelo: lo de antes ya no vale."""
    global _ULTIMA
    _CACHE.clear()
    _ULTIMA = None
