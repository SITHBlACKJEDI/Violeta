"""Comandos desde el móvil. Se resuelven aquí, sin molestar al modelo.

PEDIDO POR ALFA — 16 de octubre de 2026, al encender Telegram por fin: «haz que
cuando yo en Telegram ponga un comando para cambiar modelo también se pueda
cambiar».

Es lo que hace el canal útil de verdad: si está en el sofá y Violeta va lenta
con Ornith, pasarse a un `:cloud` desde el teléfono es la diferencia entre
usarla y esperar a mañana.

UN COMANDO NO ES UNA CONVERSACIÓN. `/modelo` se contesta aquí mismo. Mandarle
«/modelo» a un 35B para que adivine qué quería son treinta segundos de espera y
una respuesta improvisada sobre algo que esta función sabe de cierto.

Y CAMBIAR DE MODELO ES UNA ACCIÓN, desde el móvil más: sólo se cambia a modelos
que EXISTEN. Un nombre inventado dejaría a Violeta muda hasta que Alfa volviera
al escritorio a arreglarlo, que es justo lo que el comando venía a evitar.
"""
from __future__ import annotations


def ES_COMANDO(texto) -> bool:
    """Lo que empieza por barra, y nada más.

    «¿me pones /modelo en el informe?» es una frase: va al chat.
    """
    return bool(texto) and str(texto).strip().startswith("/")


# --- de dónde salen los datos. Apartados para poder probarlos ------------

def _disponibles() -> dict:
    """{motor: [modelos]}, preguntándoselo al router que ya está en marcha.

    El import va DENTRO y es del servidor a propósito: es quien registra los
    motores, y ese registro no se duplica aquí. Si se duplicara, el día que
    entre un motor nuevo el móvil no lo vería y nadie sabría por qué.

    La primera versión llamaba a un `agente_global()` que **no existe**: me lo
    inventé y las pruebas lo parcheaban, así que no lo cazaron. Por eso esto
    se comprueba ejecutándolo, no leyéndolo.
    """
    try:
        from server import agent
        backends = agent.router.backends
    except Exception:
        return {}
    r = {}
    for nombre, b in backends.items():
        try:
            r[nombre] = list(b.list_models() or [])
        except Exception:
            r[nombre] = []
    return r


def _puesto() -> dict:
    from core.cerebro import seleccion_activa
    return dict(seleccion_activa())


def _poner(seleccion: dict) -> None:
    import json
    from pathlib import Path
    import os
    base = os.environ.get("VIOLETA_DATA_DIR")
    ruta = (Path(base) if base else Path(__file__).parent.parent.parent / "data")
    ruta.mkdir(parents=True, exist_ok=True)
    (ruta / "model_selections.json").write_text(
        json.dumps(seleccion, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        from core.cerebro import olvidar
        olvidar()
    except Exception:
        pass


# --- los comandos ---------------------------------------------------------

AYUDA = ("Lo que puedo hacer desde aquí:\n\n"
         "/modelo — te digo cuál llevo puesto y cuáles hay\n"
         "/modelo <nombre> — me cambio a ése\n"
         "/estado — modelo, motor y si estoy dormida\n"
         "/ayuda — esto\n\n"
         "Cualquier otra cosa que me escribas es una conversación normal.")


def _encaja(texto: str, disponibles: dict) -> list:
    """Los modelos que encajan con lo que escribió, como [(motor, modelo)].

    Vale un trozo del nombre: en el móvil se escribe con el pulgar y
    «/modelo qwen3.6» basta si no hay duda. Si hay duda NO se elige por su
    cuenta: se enseñan los candidatos y decide él.
    """
    t = texto.strip().lower()
    exactos, parciales = [], []
    for motor, modelos in disponibles.items():
        for m in modelos:
            if m.lower() == t:
                exactos.append((motor, m))
            elif t and t in m.lower():
                parciales.append((motor, m))
    return exactos or parciales


def _desempatar(encajan: list) -> list:
    """Si la duda es ENTRE MOTORES, manda el que Violeta prefiere.

    Salió ejecutándolo con el catálogo de verdad: `/modelo ornith` decía «me
    encaja con varios» porque Ollama tiene `ornith:latest` y `ornith-1.5:35b`
    además del de llama.cpp. Tener que escribir el nombre entero con el pulgar
    es justo lo que el atajo venía a evitar.

    El orden es el de `cerebro._MOTORES` y se reutiliza a propósito: lo local
    primero y la nube la última. Dos órdenes de preferencia distintos en el
    mismo programa acaban contradiciéndose el día que alguien toca uno.

    Esto desempata ENTRE motores, nunca dentro: si los dos candidatos son de
    llama.cpp no hay nada que preferir y se vuelve a preguntar.
    """
    if len(encajan) <= 1:
        return encajan
    try:
        from core.cerebro import _MOTORES as ORDEN
    except Exception:
        ORDEN = ("llamacpp", "ollama_local", "ollama_cloud", "anthropic")
    for motor in ORDEN:
        suyos = [e for e in encajan if e[0] == motor]
        if suyos:
            return suyos
    return encajan


def _es_nube(motor: str) -> bool:
    return "cloud" in motor or motor == "anthropic"


def _lista(disponibles: dict, con_nube: bool = False) -> str:
    """Lo local entero; la nube, contada y a un comando de distancia.

    Alfa tiene treinta y un modelos de nube y cuatro locales. Volcarlos todos
    llena la pantalla del teléfono de nombres que no pidió --«el ollama cloud
    déjalo para cuando yo lo seleccione», 16 de octubre-- y entierra justo los
    que usa. Pero esconderla sin decirlo sería hacerla desaparecer, y es suya:
    se dice cuántas hay y cómo verlas.
    """
    partes, nube = [], 0
    for motor, modelos in sorted(disponibles.items()):
        if not modelos:
            continue
        if _es_nube(motor) and not con_nube:
            nube += len(modelos)
            continue
        partes.append(f"{motor}:\n  " + "\n  ".join(sorted(modelos)))
    if nube:
        partes.append(f"Y {nube} de nube: /modelo nube para verlos.")
    return "\n\n".join(partes) if partes else "(ninguno disponible ahora mismo)"


def _cambiar(resto: str) -> str:
    disponibles = _disponibles()
    if not resto:
        p = _puesto()
        return (f"Llevo puesto {p.get('chat_model', '?')} "
                f"por {p.get('chat_backend', '?')}.\n\n"
                f"Para cambiar, /modelo y el nombre:\n\n{_lista(disponibles)}")

    if resto.strip().lower() in ("nube", "cloud"):
        return _lista({k: v for k, v in disponibles.items() if _es_nube(k)},
                      con_nube=True)

    encajan = _desempatar(_encaja(resto, disponibles))
    if not encajan:
        return (f"No tengo ningún «{resto}». Estos sí:\n\n{_lista(disponibles)}")
    if len(encajan) > 1:
        cuales = "\n  ".join(m for _, m in encajan)
        return (f"«{resto}» me encaja con varios y no quiero elegir por ti:\n  "
                f"{cuales}\n\nDime el nombre entero.")

    motor, modelo = encajan[0]
    # LOS DOS CARRILES. Desde el movil no hay dos desplegables: se cambia lo
    # que se usa. Y CON SU MOTOR: un par imposible --motor de nube con modelo
    # local-- es lo que tuvo a Alfa sin chat una semana en octubre, y desde el
    # movil seria peor porque no tiene el selector delante para deshacerlo.
    p = _puesto()
    p.update({"chat_backend": motor, "chat_model": modelo,
              "agent_backend": motor, "agent_model": modelo})
    _poner(p)
    return f"Hecho: ahora soy {modelo}, por {motor}."


def _estado() -> str:
    p = _puesto()
    try:
        from core.reposo import dormida, _en_la_nube
        if dormida():
            sueño = ("Estoy dormida, pero el modelo corre fuera, así que puedo "
                     "trabajar igual." if _en_la_nube()
                     else "Estoy dormida: no voy a cargar nada hasta que me despiertes.")
        else:
            sueño = "Despierta."
    except Exception:
        sueño = ""
    return (f"Modelo: {p.get('chat_model', '?')}\n"
            f"Motor: {p.get('chat_backend', '?')}\n{sueño}").strip()


def atender(texto: str) -> str:
    """La respuesta al comando. Siempre contesta algo.

    Un comando que no existe NO se traga en silencio: Alfa creería que Violeta
    está pensando y esperaría de balde.
    """
    partes = str(texto or "").strip().split(None, 1)
    cual = partes[0].lower().lstrip("/")
    resto = partes[1].strip() if len(partes) > 1 else ""
    # Telegram añade @elbot cuando hay varios en un grupo.
    cual = cual.split("@", 1)[0]

    if cual in ("modelo", "modelos"):
        return _cambiar(resto)
    if cual in ("estado", "status"):
        return _estado()
    if cual in ("ayuda", "help", "start"):
        return AYUDA
    return f"No conozco «/{cual}». Escribe /ayuda y te digo lo que sí."
