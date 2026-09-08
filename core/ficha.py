"""Cuánta ventana le cabe a un modelo EN ESTA MÁQUINA, y qué cuesta.

POR QUÉ EXISTE
--------------
Ollama sirve **4.096 tokens** por defecto, diga lo que diga el modelo. El
2026-09-05, con qwen3.5:9b puesto —que declara 262.144—, `ollama ps` decía
CONTEXT 4096 y Violeta pintaba 262.144 en el contador. Las dos cosas no pueden
ser verdad.

Y no es cosmético. Medido ese día con un prompt de 9.921 tokens que empezaba
por «la palabra secreta es TETRATOMO»:

    sin num_ctx     -> prompt_eval_count = 2.050    respuesta: "no"
    num_ctx = 16384 -> prompt_eval_count = 9.921    respuesta: "TETRATOMO"

Se tiraron 7.871 tokens SIN AVISAR, y los que se tiran son los del principio:
el system. O sea que a mitad de una tarea el agente se olvida de sus propias
herramientas y de dónde puede escribir. Eso explica buena parte de las
respuestas seguras y equivocadas.

LO QUE ESTE MÓDULO NO HACE
--------------------------
No juzga si un modelo es listo. Eso no se automatiza en tres meses y tampoco
sirve para decidir nada: la aplicación no necesita saber si el modelo es
bueno, necesita saber CUÁNTA VENTANA LE CABE y a qué velocidad. Eso es
aritmética y un cronómetro, no una opinión.

LA CLAVE ES EL PAR (MODELO, MÁQUINA), NUNCA EL MODELO SOLO
----------------------------------------------------------
6144 es la respuesta correcta para qwen3.5:9b en una 4060 Ti de 8 GB. En un
portátil de 4 GB es una respuesta equivocada. Por eso las fichas se guardan
bajo una huella de la máquina: si la huella cambia, lo medido no vale y hay
que volver a medir. Guardar esto por nombre de modelo sería enviarle a cada
cliente los números de la máquina de Alfa.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import time
from pathlib import Path

import requests

_DATOS = Path(os.environ.get("VIOLETA_DATA_DIR",
                             Path(__file__).parent.parent / "data"))
ARCHIVO = _DATOS / "fichas.json"

# Sin ficha, ¿qué ventana se pide?
#
# NO 4.096. Medido: el system del agente solo son 2.853 tokens —el 70% de esa
# ventana— y deja 1.243 para la memoria, la tarea, cada resultado de
# herramienta y la respuesta. Con eso no cabe nada.
#
# 8.192 es lo mínimo con lo que el agente respira. En una máquina que no lo
# aguante entero en GPU, Ollama reparte con la CPU: va más lento, pero no se
# rompe. Medido en la 4060 Ti: 8.192 cuesta un 33% de velocidad y NO falla.
VENTANA_POR_DEFECTO = 8192

# Techo al pedir a ciegas. Que un modelo declare 262.144 no significa que
# quepan: el KV cache de esos 262.144 no entra en ninguna tarjeta de consumo.
VENTANA_MAXIMA_A_CIEGAS = 16384


# ---------------------------------------------------------------- la máquina

def huella() -> str:
    """Quién es esta máquina, en una línea.

    Basta con la GPU y la RAM: son las dos cosas que deciden si algo cabe. Si
    mañana cambia la tarjeta, la huella cambia y las fichas caducan solas.
    """
    try:
        gpu = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total",
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=8,
            creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0),
        ).stdout.strip().splitlines()[0].strip()
    except Exception:
        gpu = "sin GPU NVIDIA"
    ram = ""
    try:
        from core.reposo import memoria
        ram = f"{round(memoria().get('total_gb', 0))} GB RAM"
    except Exception:
        pass
    return " | ".join(x for x in (gpu, ram) if x)


# ---------------------------------------------------------------- el archivo

def _leer() -> dict:
    try:
        return json.loads(ARCHIVO.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _escribir(d: dict) -> None:
    ARCHIVO.parent.mkdir(parents=True, exist_ok=True)
    ARCHIVO.write_text(json.dumps(d, indent=2, ensure_ascii=False),
                       encoding="utf-8")


def fichas() -> dict:
    """Las fichas válidas para ESTA máquina. Si la huella no cuadra, ninguna."""
    d = _leer()
    return d.get("modelos", {}) if d.get("huella") == huella() else {}


def de(modelo: str) -> dict | None:
    return fichas().get(modelo)


def guardar(modelo: str, ficha: dict) -> None:
    d = _leer()
    if d.get("huella") != huella():
        d = {"huella": huella(), "modelos": {}}
    d.setdefault("modelos", {})[modelo] = ficha
    _escribir(d)


# ---------------------------------------------------------------- la decisión

# Lo que ocupa un archivo escrito por el agente. Es la unidad de medida real
# de este proyecto: el juego de serpiente que Alfa pidio el 2026-09-02 y que
# nunca se escribio son ~5.000 tokens dentro de `args.content`.
TOKENS_DE_UN_ARCHIVO = 5000


def ventana(modelo: str, declarada: int = 0, agente: bool = False) -> int:
    """Qué `num_ctx` pedirle a este modelo, aquí.

    EL CHAT Y EL AGENTE NO QUIEREN LO MISMO, y por eso esto no es un numero
    sino una eleccion sobre la curva medida.

    El chat quiere velocidad: la mayor ventana que siga entera en la GPU. En
    la 4060 Ti con qwen3.5:9b eso son 6.144 a 38,6 tok/s.

    El agente quiere sitio. Tiene que caberle su system (2.853 tokens) MAS un
    archivo entero (5.000), y si para eso hay que repartir con la CPU se
    reparte: 12.288 a 24,4 tok/s. Es la mitad de rapido y es la unica de las
    dos que termina la tarea. «De nada nos sirven modelos superrapidos que
    contesten incoherencias» —Alfa, 2026-09-05.

    Sin medida, un valor seguro: nunca el 4.096 de Ollama —con eso el agente
    no cabe ni en su propio system— y nunca lo que declara el modelo, que es
    lo que aguanta la arquitectura y no lo que aguanta la tarjeta.
    """
    f = de(modelo) or {}

    # EL NUMERO QUE ALFA ESCRIBIO MANDA SOBRE TODO LO DEMAS, incluidos los
    # tres niveles. Lo pidio el 7 de septiembre: «tanto poderlo ingresar en
    # numero manualmente como tres botones». Si alguien se toma la molestia de
    # teclear 24576 es porque sabe lo que quiere, y una regla mia por encima
    # de eso convierte el campo en decoracion.
    if f.get("ventana_manual"):
        return int(f["ventana_manual"])

    # EL NIVEL QUE ALFA ELIGIO MANDA SOBRE LO QUE YO CALCULE.
    # El selector de longitud de contexto (basica/media/maxima) existe porque
    # unas tareas quieren velocidad y otras quieren sitio, y eso lo sabe quien
    # esta trabajando, no una regla. Si no ha elegido, deciden las medidas.
    if f.get("nivel") in NIVELES:
        from core.motores import contexto_declarado
        return int(niveles(modelo, declarada,
                           probada=contexto_declarado(modelo))[f["nivel"]])

    if agente and f.get("ventana_agente"):
        return int(f["ventana_agente"])
    if not agente and f.get("ventana_chat"):
        return int(f["ventana_chat"])
    if declarada:
        return max(1024, min(int(declarada), VENTANA_MAXIMA_A_CIEGAS,
                             VENTANA_POR_DEFECTO))
    return VENTANA_POR_DEFECTO


# Cuánta velocidad se está dispuesto a pagar por más ventana, en el chat.
#
# La primera regla era «la mayor que quepa ENTERA en la GPU», y se rompió con
# el primer modelo grande: qwen3-coder:30b son 19 GB en una tarjeta de 8, o
# sea que NUNCA cabe entero, y la regla le asignaba 4.096 — justo el número
# roto que este módulo existe para evitar. Peor: medido, a ese modelo subirle
# la ventana no le cuesta NADA (22,3 / 21,3 / 22,4 tok/s a 4k, 8k y 12k),
# porque ya está repartido con la CPU y el KV cache no cambia el reparto.
#
# La regla buena no mira dónde corre sino qué CUESTA: la mayor ventana que
# siga dando al menos este porcentaje de la mejor velocidad medida. Por debajo
# del 15% de pérdida no se nota, y la ventana vale más.
UMBRAL_VELOCIDAD = 0.85


def _ventana_para_chat(curva: list) -> int:
    """La mayor ventana que no se paga cara.

    En la 4060 Ti sale 6.144 para qwen3.5:9b (37,9 de 43,6 tok/s = 87%) y
    12.288 para qwen3-coder:30b (22,4 de 22,4 = 100%): dos respuestas muy
    distintas de la misma regla, que es lo que se quería.
    """
    validos = [p for p in curva if not p.get("error") and p.get("tok_s")]
    if not validos:
        return VENTANA_POR_DEFECTO
    mejor = max(p["tok_s"] for p in validos)
    cumplen = [p["ctx"] for p in validos if p["tok_s"] >= mejor * UMBRAL_VELOCIDAD]
    return max(cumplen) if cumplen else min(p["ctx"] for p in validos)


def _ventana_para_agente(curva: list, ventana_chat: int) -> int:
    """El escalon mas pequeño donde a un archivo le queda sitio.

    `num_predict` se recorta a la mitad de la ventana (ver opciones() en el
    backend), asi que para escribir 5.000 tokens hacen falta 10.000 de
    ventana. Se admite salirse a la CPU: mas lento pero termina.
    """
    hace_falta = TOKENS_DE_UN_ARCHIVO * 2
    for paso in curva:
        if paso.get("ctx", 0) >= hace_falta and not paso.get("error"):
            return int(paso["ctx"])
    # Ninguno de los medidos da la talla: se queda con el mayor que se probo,
    # que al menos es un numero que se sabe que la maquina aguanta.
    validos = [p["ctx"] for p in curva if not p.get("error")]
    return max(validos) if validos else ventana_chat


# ------------------------------------------------------------- los niveles

# Los tres niveles que pidió Alfa el 6 de septiembre: «un selector de longitud
# de contexto para los modelos, digamos longitud básica, longitud media y
# máxima longitud».
#
# NO SON NÚMEROS REDONDOS. Un selector que ofrezca 4K / 32K / 128K está
# ofreciendo tres cosas de las que dos pueden no caber en la máquina. Los tres
# niveles salen de la curva MEDIDA de cada par (modelo, máquina):
#
#   básica  la más rápida que se midió
#   media   el punto donde se paga algo de velocidad por bastante ventana
#   máxima  la mayor que la máquina aguantó sin fallar
#
# Sin ficha se cae a proporciones del contexto declarado, que es lo único que
# se sabe de un modelo que nunca se ha medido aquí.
NIVELES = ("basica", "media", "maxima")


def niveles(modelo: str, declarada: int = 0, probada: int = 0) -> dict:
    """{nivel: tokens} para ese modelo, aquí.

    Devuelve siempre los tres, y siempre valores que esta máquina ha aguantado
    si hay medida. Nunca por debajo de VENTANA_POR_DEFECTO en el nivel máximo:
    con menos, el agente no cabe ni en su propio system.
    """
    f = de(modelo) or {}
    curva = [p["ctx"] for p in f.get("curva", []) if not p.get("error")]
    if curva:
        curva = sorted(set(curva))
        basica = curva[0]
        maxima = curva[-1]
        # La media es la rapida del chat, pero SIEMPRE estrictamente entre las
        # otras dos. Sin esto, qwen3-coder:30b --cuya ventana rapida ES la
        # mayor que se midio-- daba media y maxima iguales: dos opciones
        # identicas no son un selector, son un boton que no hace nada.
        entre = [c for c in curva if basica < c < maxima]
        preferida = f.get("ventana_chat") or 0
        if entre:
            media = preferida if preferida in entre else entre[len(entre) // 2]
        else:
            media = basica
    elif probada:
        # `probada` es una ventana que se SABE que funciona: en llama.cpp es
        # el `ctx-size` del preset, con el que el servidor ya ha arrancado.
        # No hay que ser prudente con un numero que ya se cumplio.
        techo = int(probada)
        basica = max(2048, techo // 8)
        media = max(4096, techo // 4)
        maxima = techo
    else:
        techo = min(int(declarada) or VENTANA_MAXIMA_A_CIEGAS,
                    VENTANA_MAXIMA_A_CIEGAS)
        basica = max(2048, techo // 4)
        media = max(4096, techo // 2)
        maxima = techo
    return {"basica": int(basica), "media": int(media), "maxima": int(maxima)}


def nivel_elegido(modelo: str):
    """El nivel que Alfa dejó puesto para ese modelo, o None si no eligió.

    Devolvía 'media' por defecto, y el crítico del 2026-09-07 vio la
    consecuencia: el selector marcaba «Media 8.192» como puesta mientras el
    botón decía 32.768, que es lo que de verdad servía llama.cpp desde su
    preset. Dos verdades a dos centímetros. Si nadie eligió, no hay nivel
    elegido: lo que hay es lo que está EN VIGOR, y eso lo dice `/api/contexto`
    por separado.
    """
    f = de(modelo) or {}
    n = f.get("nivel")
    return n if n in NIVELES else None


def elegir_nivel(modelo: str, nivel: str) -> dict:
    """Guarda el nivel en la ficha del modelo. No arranca ni para nada."""
    if nivel not in NIVELES:
        return {"success": False, "error": f"Nivel desconocido: {nivel}"}
    f = dict(de(modelo) or {})
    f["nivel"] = nivel
    # Elegir un nivel BORRA el numero a mano. Si no, quedarian los dos
    # guardados y el panel marcaria «Media» mientras el motor sirve otra cosa:
    # exactamente las dos verdades a dos centimetros que el critico ya pillo
    # una vez. Manda uno de los dos y es el ultimo que se toco.
    f.pop("ventana_manual", None)
    guardar(modelo, f)
    return {"success": True, "modelo": modelo, "nivel": nivel,
            "tokens": niveles(modelo)[nivel]}


# Los limites del campo de escribir a mano.
#
# El de abajo no es cosmetico: el system del modo agente son ~2.850 tokens, asi
# que por debajo de 2.048 el agente no cabe ni en sus propias instrucciones y
# Violeta contestaria incoherencias con cara de estar funcionando. El de arriba
# es lo que puede pedir un GGUF grande sin que el numero sea una errata.
TOKENS_MINIMOS = 2048
TOKENS_MAXIMOS = 1_048_576


def elegir_tokens(modelo: str, tokens: int, tope: int = 0) -> dict:
    """Guarda una ventana EXACTA, la que Alfa escriba.

    Alfa, 7 de septiembre de 2026: «poderlo ingresar en numero manualmente».

    Se valida y se dice por que, en vez de recortar en silencio. Un campo que
    acepta 500 y guarda 2048 sin avisar es peor que uno que se niega: el
    usuario cree que tiene 500 y lo que tiene es otra cosa.

    `tope` es lo que declara el modelo, si se sabe. Pasarse de ahi no es un
    error de Violeta —lo rechaza el motor al arrancar— pero avisar antes sale
    mas barato que ver el servidor caerse dos minutos despues.
    """
    try:
        n = int(tokens)
    except (TypeError, ValueError):
        return {"success": False, "error": f"«{tokens}» no es un numero de tokens."}
    if n < TOKENS_MINIMOS:
        return {"success": False,
                "error": (f"{n} tokens es muy poco. El modo agente necesita "
                          f"unos 2.850 solo para sus instrucciones, asi que "
                          f"por debajo de {TOKENS_MINIMOS} no cabe ni el "
                          f"arranque.")}
    if n > TOKENS_MAXIMOS:
        return {"success": False,
                "error": f"{n} tokens pasa del tope razonable ({TOKENS_MAXIMOS})."}
    aviso = ""
    if tope and n > int(tope):
        aviso = (f"El modelo declara {int(tope):,} tokens y estas pidiendo "
                 f"{n:,}. Puede que el motor no arranque.".replace(",", "."))
    f = dict(de(modelo) or {})
    f["ventana_manual"] = n
    f.pop("nivel", None)        # manda el ultimo que se toco, no los dos
    guardar(modelo, f)
    return {"success": True, "modelo": modelo, "tokens": n, "manual": True,
            "aviso": aviso}


def manual(modelo: str) -> int:
    """La ventana exacta que Alfa dejo escrita para ese modelo, o 0."""
    try:
        return int((de(modelo) or {}).get("ventana_manual") or 0)
    except (TypeError, ValueError):
        return 0


def soltar_eleccion(modelo: str) -> dict:
    """Devuelve el modelo a lo que Violeta decida por lo medido.

    Hace falta un camino de vuelta. Sin esto, el primer numero que se escriba
    se queda para siempre y no hay forma de decir «decide tu» sin editar el
    JSON a mano.
    """
    f = dict(de(modelo) or {})
    f.pop("ventana_manual", None)
    f.pop("nivel", None)
    guardar(modelo, f)
    return {"success": True, "modelo": modelo, "tokens": ventana(modelo)}


# ---------------------------------------------------------------- medir

def _ocupacion(modelo: str) -> tuple[float, str, int]:
    """Lo que dice `ollama ps`: cuánto ocupa, dónde corre, qué ventana tiene.

    Es la única fuente honesta. La fórmula del KV cache no siempre se puede
    aplicar —qwen3.5 publica `head_count_kv: null`—, así que en vez de
    calcularlo se le pregunta al que lo ha cargado.
    """
    try:
        salida = subprocess.run(
            ["ollama", "ps"], capture_output=True, text=True, timeout=20,
            creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0),
        ).stdout
    except Exception:
        return 0.0, "?", 0
    for linea in salida.splitlines()[1:]:
        if not linea.startswith(modelo.split(":")[0]):
            continue
        m = re.search(r"([\d.]+)\s*GB\s+(.+?)\s+(\d+)\s+", linea)
        if m:
            return float(m.group(1)), m.group(2).strip(), int(m.group(3))
    return 0.0, "descargado", 0


def _probar(modelo: str, ctx: int, base_url: str) -> dict:
    """Carga el modelo con esa ventana y cronometra una generación corta."""
    requests.post(f"{base_url}/api/generate", json={
        "model": modelo, "prompt": "hola", "stream": False, "think": False,
        "keep_alive": "2m", "options": {"num_ctx": ctx, "num_predict": 1},
    }, timeout=900)
    gb, donde, real = _ocupacion(modelo)
    d = requests.post(f"{base_url}/api/generate", json={
        "model": modelo,
        "prompt": "Cuenta del uno al treinta, separado por comas.",
        "stream": False, "think": False, "keep_alive": "2m",
        "options": {"num_ctx": ctx, "num_predict": 120, "temperature": 0},
    }, timeout=900).json()
    dur = d.get("eval_duration", 0) / 1e9
    return {"ctx": ctx, "gb": gb, "donde": donde, "ctx_real": real,
            "tok_s": round(d.get("eval_count", 0) / dur, 1) if dur else 0.0}


# La escalera que se sube. No es una búsqueda binaria a propósito: la curva
# entera vale más que el punto de corte, porque la decisión no siempre es «el
# máximo que quepa en GPU». En la 4060 Ti, 8.192 se sale a la CPU y aun así
# solo cuesta un 33%: a veces esa ventana vale más que esa velocidad, y eso lo
# decide una persona mirando los números, no una regla.
ESCALERA = (4096, 6144, 8192, 12288, 16384, 24576, 32768)


def medir(modelo: str, base_url: str = "http://127.0.0.1:11434",
          escalera=ESCALERA, guardar_ficha: bool = True) -> dict:
    """Sube la escalera hasta que el modelo se sale de la GPU. Guarda la curva.

    Tarda minutos, se hace UNA VEZ por par (modelo, máquina) y a partir de ahí
    la respuesta está en disco. En la 4060 Ti con qwen3.5:9b, el 2026-09-05:

        num_ctx   ocupa   dónde              tok/s
          4096   5,5 GB   100% GPU            44,0
          6144   5,6 GB   100% GPU            38,6   <- lo mayor en GPU
          8192   6,3 GB   12%/88% CPU/GPU     29,3
         12288   6,4 GB   14%/86% CPU/GPU     24,4
         16384   6,6 GB   16%/84% CPU/GPU     20,1
    """
    # NO se para en el primer reparto con la CPU.
    #
    # La primera version si, y por eso la curva se quedaba en 8.192 y el
    # agente nunca encontraba un escalon donde le cupiera un archivo. Salirse
    # a la CPU no es el final: es donde empieza a interesarle al agente, que
    # prefiere ir a la mitad de velocidad y terminar. Se sigue subiendo hasta
    # tener LAS DOS respuestas —la rapida y la que cabe— y ahi se para.
    curva, se_salio = [], False
    for ctx in escalera:
        try:
            paso = _probar(modelo, ctx, base_url)
        except Exception as e:
            curva.append({"ctx": ctx, "error": f"{type(e).__name__}: {e}"})
            break
        curva.append(paso)
        if "CPU" in paso["donde"].upper():
            se_salio = True
        if se_salio and ctx >= TOKENS_DE_UN_ARCHIVO * 2:
            break

    ventana_chat = _ventana_para_chat(curva)
    ficha = {"medido": time.strftime("%Y-%m-%d"), "huella": huella(),
             "ventana_chat": ventana_chat,
             "ventana_agente": _ventana_para_agente(curva, ventana_chat),
             "curva": curva}
    if guardar_ficha:
        guardar(modelo, ficha)
    return ficha
