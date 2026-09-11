"""Las comprobaciones que Violeta se hace a sí misma al empezar el día.

Alfa, 11 de septiembre de 2026: «he estado preguntándome qué protocolos debería
ejecutar Violeta todos los días al empezar, qué debería revisar; yo creo que
ella debería ser de alguna forma capaz de verificar sus funciones, digamos el
avatar, el modelo, el modo agente, historial de conversaciones, aprendizaje,
tablero de tareas».

LO QUE SEPARA ESTO DE UNA PANTALLA DE «CARGANDO…»

Cada línea **puede fallar, y el fallo se ve**. Un arranque que siempre sale en
verde no es una comprobación: es una animación. Así que cada punto devuelve lo
que midió, no un visto bueno, y cuando algo está mal dice **qué hacer**, porque
un diagnóstico sin salida es una preocupación.

Y ninguno lanza. Si la sexta comprobación revienta, las otras seis siguen
valiendo: una revisión que se cae entera por un punto malo es peor que no
tenerla, porque el día que de verdad haya un problema, es el día que no
arranca.

POR QUÉ ESTE MÓDULO VALE MÁS DE LO QUE PARECE

Es el mismo esqueleto que necesita `DimensionV`: hacer algo, comprobar el
resultado, decirlo, y poder deshacer. Escribirlo dos veces sería escribir dos
veces la misma pieza. Aquí las comprobaciones son sobre Violeta; allí serán
sobre lo que ella escriba.

LO LENTO VA APARTE

Correr las 733 pruebas son veintitrés segundos. Meterlas en el arranque
convertiría «abrir Violeta» en «esperar medio minuto», y entonces Alfa
aprendería a saltarse el arranque. Van detrás de `con_pruebas=True`, que se
pide a propósito.
"""
from __future__ import annotations

import time

# Los tres niveles. No hay «error» y «no error»: la mayoría de lo que se mira
# aquí no es binario. Que queden 3 GB libres no está mal, pero conviene saberlo
# antes de cargar un modelo de 20.
BIEN = "bien"
OJO = "ojo"
MAL = "mal"


def _punto(nombre: str, titulo: str, nivel: str, detalle: str,
           arreglo: str = "", datos: dict | None = None) -> dict:
    return {"punto": nombre, "titulo": titulo, "nivel": nivel,
            "detalle": detalle, "arreglo": arreglo, "datos": datos or {}}


def _a_salvo(fn, nombre: str, titulo: str) -> dict:
    """Corre una comprobación sin que pueda tumbar las demás.

    Una revisión que se cae entera por un punto malo es peor que no tenerla:
    el día que de verdad haya un problema es el día que no arranca.
    """
    try:
        return fn()
    except Exception as e:
        return _punto(nombre, titulo, MAL,
                      f"La comprobación falló: {type(e).__name__}: {e}"[:200],
                      "Es un fallo mío, no tuyo. Queda en la bitácora.")


# ----------------------------------------------------------------- 1. motores

def _motores() -> dict:
    from .cerebro import estado as cerebro_estado
    e = cerebro_estado()
    chat, agente = e.get("chat") or {}, e.get("agente") or {}
    vivos = [c for c in (chat, agente) if c.get("vivo")]
    nombres = []
    for papel, c in (("chat", chat), ("agente", agente)):
        m = c.get("modelo") or "ninguno"
        nombres.append(f"{papel}: {m}" + ("" if c.get("vivo") else " (no responde)"))
    detalle = " · ".join(nombres)

    if len(vivos) == 2:
        return _punto("motores", "Tus dos cerebros", BIEN, detalle)
    if not vivos:
        return _punto("motores", "Tus dos cerebros", MAL, detalle,
                      "Ninguno responde. Arranca el motor con /motor, o mira "
                      "si Ollama está levantado.")
    return _punto("motores", "Tus dos cerebros", OJO, detalle,
                  "Uno de los dos no contesta. Si lo vas a usar hoy, "
                  "arráncalo con /motor.")


# ---------------------------------------------------------------- 2. contexto

def _contexto() -> dict:
    """¿La ventana que dice el contador es la que se está sirviendo?

    Es la comprobación que más veces nos ha pillado algo. Los dos números
    existen por separado —lo elegido y lo que el motor sirve— y confundirlos
    ya costó dos fallos.
    """
    from .cerebro import estado as cerebro_estado
    from .ficha import manual, nivel_elegido
    from .motores import contexto_declarado, modelos_declarados

    e = cerebro_estado()
    lineas, desfases = [], 0
    declarados = modelos_declarados()
    for papel in ("chat", "agente"):
        c = e.get(papel) or {}
        m = c.get("modelo") or ""
        if not m:
            continue
        sirve = int(c.get("contexto") or 0)
        elegido = manual(m) or 0
        if not elegido and nivel_elegido(m) and m in declarados:
            elegido = contexto_declarado(m)
        marca = ""
        if elegido and elegido != sirve:
            marca = f" (elegiste {elegido:,})".replace(",", ".")
            desfases += 1
        lineas.append(f"{papel}: {sirve:,}".replace(",", ".") + marca)
        if not c.get("contexto_seguro", True):
            marca = " — no medido"
            lineas[-1] += marca
            desfases += 1

    detalle = " · ".join(lineas) or "sin modelo puesto"
    if desfases:
        return _punto("contexto", "Longitud de contexto", OJO, detalle,
                      "Lo elegido y lo que se sirve no coinciden. En llama.cpp "
                      "la ventana entra al reiniciar el motor.")
    return _punto("contexto", "Longitud de contexto", BIEN, detalle)


# ---------------------------------------------------------------- 3. carpetas

def _carpetas() -> dict:
    from .carpetas import leer
    cs = leer()
    faltan = [str(c) for c in cs if not c.is_dir()]
    if faltan:
        return _punto("carpetas", "Tus carpetas", MAL,
                      f"{len(cs) - len(faltan)} de {len(cs)} existen. "
                      f"No encuentro: {', '.join(faltan[:3])}",
                      "Se habrán movido o es otro disco. Arréglalo en "
                      "Config → Carpetas.",
                      {"faltan": faltan})
    return _punto("carpetas", "Tus carpetas", BIEN,
                  f"{len(cs)}, y todas existen: "
                  + ", ".join(c.name or str(c) for c in cs[:4]))


# --------------------------------------------------------------- 4. la maquina

def _maquina() -> dict:
    """RAM libre y qué hay cargado. Su límite más duro, y el más invisible."""
    from .reposo import dormida, memoria
    m = memoria() or {}
    libre = float(m.get("libre_gb") or 0)
    total = float(m.get("total_gb") or 0)
    detalle = (f"{libre:.1f} GB libres de {total:.1f}".replace(".", ",")
               if total else "no se pudo medir")
    if dormida():
        return _punto("maquina", "La máquina", OJO, detalle + " · DORMIDA",
                      "Está dormida: no cargará ningún modelo hasta que la "
                      "despiertes con el botón de la RAM.")
    if total and libre < 4:
        return _punto("maquina", "La máquina", MAL, detalle,
                      "Queda poco para cargar un modelo grande. Mira si hay "
                      "algún llama-server huérfano, o usa LIBERAR RAM.",
                      m)
    if total and libre < 10:
        return _punto("maquina", "La máquina", OJO, detalle,
                      "Cabe un modelo mediano. Para uno de 20 GB haría falta "
                      "liberar antes.", m)
    return _punto("maquina", "La máquina", BIEN, detalle, "", m)


# --------------------------------------------------------------- 5. la bitacora

def _bitacora() -> dict:
    """Qué se rompió desde ayer. Existe y nadie la lee: ese es el problema."""
    from .bitacora import leer, resumen
    r = resumen()
    total = int(r.get("total") or 0)
    if not total:
        return _punto("bitacora", "Lo que falló", BIEN, "Nada anotado.")

    # Solo lo de las últimas 24 horas: un recuento histórico no es una noticia.
    ahora = time.time()
    recientes = []
    for f in leer(limite=200):
        try:
            from datetime import datetime
            cuando = datetime.fromisoformat(f.get("cuando", "")).timestamp()
            if ahora - cuando < 86400:
                recientes.append(f)
        except Exception:
            continue

    if not recientes:
        return _punto("bitacora", "Lo que falló", BIEN,
                      f"Nada en las últimas 24 h. ({total} en total, más atrás.)")
    sitios = {}
    for f in recientes:
        s = f.get("donde") or "sin sitio"
        sitios[s] = sitios.get(s, 0) + int(f.get("veces") or 1)
    top = ", ".join(f"{k} ({v})" for k, v in
                    sorted(sitios.items(), key=lambda x: -x[1])[:3])
    return _punto("bitacora", "Lo que falló", OJO,
                  f"{len(recientes)} en las últimas 24 h: {top}",
                  "Ábrela para ver el detalle. " + str(
                      (recientes[-1] or {}).get("que") or "")[:90],
                  {"recientes": len(recientes)})


# ---------------------------------------------------------------- 6. el trabajo

def _trabajo() -> dict:
    """Qué quedó a medias. Lo que Alfa preguntaría de todas formas."""
    from .tareas import por_columna
    # `por_columna` devuelve una LISTA de {id, nombre, tareas, total}, y la
    # clave es `id`. Lo escribi de memoria como `clave` y salio «0 por hacer»
    # con treinta y dos tareas en el tablero: un numero tranquilizador y falso,
    # que es la peor clase de numero. Lo pillo correrlo, no leerlo.
    cols = {}
    for c in (por_columna().get("columnas") or []):
        cols[c.get("id") or ""] = c.get("tareas") or []
    curso = cols.get("en_curso") or []
    revision = cols.get("en_revision") or []
    pendientes = sum(len(cols.get(k) or []) for k in ("pila", "por_hacer"))

    partes = []
    if curso:
        partes.append(f"{len(curso)} en curso: «{curso[0].get('texto', '')[:44]}»")
    if revision:
        partes.append(f"{len(revision)} esperando que la mires")
    partes.append(f"{pendientes} por hacer")
    detalle = " · ".join(partes)

    if revision:
        return _punto("trabajo", "Dónde lo dejamos", OJO, detalle,
                      "Hay cosas en revisión: están hechas y pendientes de que "
                      "les des el visto bueno.",
                      {"en_revision": len(revision), "en_curso": len(curso)})
    return _punto("trabajo", "Dónde lo dejamos", BIEN, detalle, "",
                  {"en_curso": len(curso)})


# ------------------------------------------------------------ 7. las pruebas

def _pruebas() -> dict:
    """La batería entera. Veintitrés segundos, y por eso va aparte."""
    import os
    import subprocess
    import sys
    from pathlib import Path

    raiz = Path(__file__).parent.parent
    t0 = time.time()
    try:
        r = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
            cwd=str(raiz), capture_output=True, text=True, timeout=300,
            creationflags=(subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0),
        )
    except Exception as e:
        return _punto("pruebas", "Las pruebas", MAL,
                      f"No se pudieron correr: {e}"[:160])
    tardo = time.time() - t0
    salida = (r.stderr or "") + (r.stdout or "")
    ultima = [l for l in salida.strip().splitlines() if l.strip()]
    cola = ultima[-1] if ultima else ""

    import re
    m = re.search(r"Ran (\d+) tests", salida)
    cuantas = m.group(1) if m else "?"
    if r.returncode == 0:
        return _punto("pruebas", "Las pruebas", BIEN,
                      f"{cuantas} en verde, en {tardo:.0f} s")
    return _punto("pruebas", "Las pruebas", MAL,
                  f"{cuantas} corridas, y {cola[:80]}",
                  "Algo se rompió. Pídemelo y lo miro.",
                  {"salida": salida[-1500:]})


TODAS = (
    ("motores", "Tus dos cerebros", _motores),
    ("contexto", "Longitud de contexto", _contexto),
    ("carpetas", "Tus carpetas", _carpetas),
    ("maquina", "La máquina", _maquina),
    ("bitacora", "Lo que falló", _bitacora),
    ("trabajo", "Dónde lo dejamos", _trabajo),
)


def revisar(con_pruebas: bool = False) -> dict:
    """Las seis comprobaciones rápidas, y las pruebas solo si se piden."""
    t0 = time.time()
    puntos = [_a_salvo(fn, n, t) for n, t, fn in TODAS]
    if con_pruebas:
        puntos.append(_a_salvo(_pruebas, "pruebas", "Las pruebas"))

    niveles = [p["nivel"] for p in puntos]
    if MAL in niveles:
        veredicto = MAL
    elif OJO in niveles:
        veredicto = OJO
    else:
        veredicto = BIEN

    # La frase de arriba. Se construye de lo medido, no de una plantilla: un
    # «todo correcto» que sale siempre es lo que enseña a no leer el arranque.
    malos = [p["titulo"] for p in puntos if p["nivel"] == MAL]
    ojos = [p["titulo"] for p in puntos if p["nivel"] == OJO]
    if malos:
        frase = "Hay algo roto: " + ", ".join(malos).lower() + "."
    elif ojos:
        frase = "Todo funciona, con " + str(len(ojos)) + \
                (" cosa que mirar: " if len(ojos) == 1 else " cosas que mirar: ") + \
                ", ".join(ojos).lower() + "."
    else:
        frase = "Todo en su sitio."

    return {"veredicto": veredicto, "frase": frase, "puntos": puntos,
            "tardo_ms": int((time.time() - t0) * 1000),
            "con_pruebas": bool(con_pruebas)}
