"""Un solo modelo cargado. Descargar ANTES de cargar, y comprobarlo.

EL DÍA QUE SE PAGÓ — 15 de septiembre de 2026.

Alfa **congeló el ordenador** al elegir Ornith-1.5-35B para el chat teniendo ya
otro modelo cargado. No fue mala suerte: en la sesión de experimentos se
reprodujo el mismo escenario y se midió. Dos modelos de 35B a la vez:

    RAM ocupada        11,18 GB + 8,40 GB
    RAM libre          1,67 de 32 GB
    velocidad          **2,29 tok/s**   (contra 24 normales)

Un colapso de diez veces por paginación a disco. Y la aritmética no deja
lugar a dudas: un MoE de 35B en Q4_K_M ocupa unos 20 GB de RAM más unos 7 de
VRAM. **Dos no caben en 32 GB.** No es un fallo de Violeta, es un límite
físico, y por eso la respuesta no puede ser «avisar»: tiene que ser impedirlo.

POR QUÉ NO BASTABA CON LO QUE YA HABÍA

`core/sitio.py`, escrito esa misma mañana, suelta el cerebro que no se usa
cuando no caben. Eso ayuda, y llega tarde para este caso: actúa **al ir a
responder**, y el congelamiento ocurre antes, **al elegir el modelo**. Entre
una cosa y la otra el ordenador ya está de rodillas.

Y había algo peor debajo. `motores._matar()` sí comprueba que el proceso haya
muerto antes de dar por bueno el parón… preguntándole a `_imagen_de()`, que
estaba **rota en un Windows en español**: `tasklist` escribe en cp850, Python lo
leía como UTF-8, y la función devolvía siempre cadena vacía. Cadena vacía
significa «ese PID ya no existe». O sea que la comprobación de muerte decía que
sí a los 0,4 segundos, siempre, sin mirar nada. Medido ese día: antes del
arreglo, ni por puerto ni por imagen se encontraba `llama-server`.

LAS TRES ESPERAS, Y NINGUNA ES OPCIONAL

1. **Que el proceso muera.** `taskkill` vuelve antes de que el sistema haya
   terminado. Se espera a que el PID desaparezca de verdad.
2. **Que la RAM vuelva.** Que el proceso desaparezca no es que la memoria esté
   libre: Windows tarda en devolver 20 GB. Sin esta espera se lanza el
   siguiente sobre una máquina que todavía está limpiando.
3. **Que el nuevo conteste.** Cargar tarda de 15 a 45 segundos. Habilitar la
   interfaz antes es garantizar que las primeras peticiones fallen, y que Alfa
   lo lea como «Violeta está rota».

LA EXCEPCIÓN: los modelos `:cloud` de Ollama no ocupan memoria local, así que
no hay nada que soltar por ellos ni nada que soltar para dejarles sitio.
"""
from __future__ import annotations

import time

# Cuánto se espera a que Windows devuelva la memoria de un modelo grande.
# Soltar 20 GB no es instantáneo. Doce segundos es lo que tardó en la máquina
# de Alfa con el 35B; se deja el doble de margen y se sale en cuanto vuelve.
ESPERA_RAM = 25
# Cargar un 35B desde disco. Medido: de 15 a 45 segundos según el modelo.
ESPERA_SALUD = 90


def es_nube(modelo: str) -> bool:
    """Los `:cloud` de Ollama no gastan memoria local: no hay conflicto."""
    m = (modelo or "").lower()
    return m.endswith(":cloud") or "-cloud" in m


def _libre_gb() -> float:
    try:
        from .reposo import memoria
        return float(memoria().get("libre_gb") or 0)
    except Exception:
        return 0.0


def _esperar_ram(antes: float, segundos: int = ESPERA_RAM) -> dict:
    """Espera a que la memoria vuelva de verdad, no a que lo parezca.

    Se sale en cuanto deja de subir dos veces seguidas: si el sistema ya no
    está devolviendo nada más, seguir esperando sólo hace perder tiempo.
    """
    hasta = time.time() + segundos
    ultimo, quieto = antes, 0
    while time.time() < hasta:
        time.sleep(1.0)
        ahora = _libre_gb()
        if ahora <= ultimo + 0.05:
            quieto += 1
            if quieto >= 2:
                break
        else:
            quieto = 0
        ultimo = ahora
    return {"antes_gb": round(antes, 1), "despues_gb": round(_libre_gb(), 1)}


def _esperar_salud(url: str, segundos: int = ESPERA_SALUD) -> bool:
    if not url:
        return True
    from .motores import _responde
    hasta = time.time() + segundos
    while time.time() < hasta:
        if _responde(url, timeout=3):
            return True
        time.sleep(2)
    return False


def cargados() -> dict:
    """Qué hay ocupando memoria AHORA, en los dos runtimes."""
    fuera = {"ollama": [], "llamacpp": False}
    try:
        from .reposo import cargados as _ollama
        fuera["ollama"] = [m["nombre"] for m in _ollama()]
    except Exception:
        pass
    try:
        from .motores import estado
        fuera["llamacpp"] = bool(estado("llamacpp").get("vivo"))
    except Exception:
        pass
    return fuera


def soltar_todo(menos: str = "") -> dict:
    """Suelta todos los modelos locales, menos el que se diga."""
    pasos, antes = [], _libre_gb()

    try:
        from .reposo import _soltar, cargados as _ollama
        for m in _ollama():
            if m["nombre"] == menos:
                continue
            pasos.append({"que": m["nombre"], "como": "ollama",
                          "ok": bool(_soltar(m["nombre"]))})
    except Exception as e:
        pasos.append({"que": "ollama", "ok": False, "error": str(e)[:80]})

    try:
        from .motores import estado, parar
        if estado("llamacpp").get("vivo"):
            r = parar("llamacpp")
            pasos.append({"que": "llama-server", "como": "llamacpp",
                          "ok": bool(r.get("success")),
                          "error": r.get("error", "")})
    except Exception as e:
        pasos.append({"que": "llamacpp", "ok": False, "error": str(e)[:80]})

    # La espera que faltaba: que el proceso desaparezca NO es que la memoria
    # esté libre. Sin esto se lanza el siguiente sobre una máquina que todavía
    # está limpiando, que es exactamente como se llega a los 1,67 GB libres.
    ram = _esperar_ram(antes) if pasos else {"antes_gb": round(antes, 1),
                                             "despues_gb": round(antes, 1)}
    return {"success": all(p.get("ok", True) for p in pasos),
            "pasos": pasos, **ram}


def cambiar_a(backend: str, modelo: str) -> dict:
    """Deja SÓLO ese modelo cargado, y no vuelve hasta que conteste.

    Es la operación entera: soltar lo demás, esperar a la memoria, arrancar lo
    que haga falta y esperar a que responda. Quien la llama puede habilitar la
    interfaz sabiendo que de verdad está listo.
    """
    backend = (backend or "").strip()
    modelo = (modelo or "").strip()

    if es_nube(modelo):
        # No ocupa memoria local: no hay nada que soltar ni nada que esperar.
        return {"success": True, "nube": True, "modelo": modelo,
                "mensaje": "Es un modelo de la nube: no ocupa memoria de esta "
                           "máquina, así que no hace falta soltar nada."}

    # Lo que se queda cargado es SOLO el destino. Para llama.cpp no se salva
    # nada: sirve un modelo a la vez y cambiar de modelo ya reinicia el
    # servidor, así que dejarlo vivo no ahorra nada.
    suelta = soltar_todo(menos=modelo if backend == "ollama_local" else "")

    # El `success` de soltar NO se mezcla con el de cambiar. Estaba
    # `{"success": False, **suelta}` y `suelta` trae su propio `success: True`,
    # que lo pisaba: la función decía que había ido bien justo cuando acababa
    # de fallar la espera de salud. Lo cazó su propia prueba. Va aparte y con
    # otro nombre, que además es más claro de leer en el resultado.
    detalle = {"solto": {k: v for k, v in suelta.items() if k != "success"},
               "solto_ok": suelta.get("success", True)}

    if backend == "llamacpp":
        from .motores import arrancar, estado
        r = arrancar("llamacpp")
        if not r.get("success"):
            return {"success": False, "error": r.get("error"), **detalle}
        url = estado("llamacpp").get("salud") or r.get("salud", "")
        if not _esperar_salud(url):
            return {"success": False, **detalle,
                    "error": f"Arrancó llama.cpp y no contestó en "
                             f"{ESPERA_SALUD} s. Mira data/servidor.log."}

    # Ollama carga bajo demanda en la primera petición: no hay nada que
    # arrancar, y forzarlo aquí costaría la carga dos veces.
    return {"success": True, "modelo": modelo, "backend": backend, **detalle,
            "mensaje": f"Sólo {modelo} en memoria."}


# --- Que esté vivo cuando se le va a hablar -------------------------------
# 16 de septiembre de 2026. Alfa encendió el ordenador, abrió Violeta y
# preguntó algo. Lo que leyó fue esto:
#
#     [error de conexión con llama.cpp: HTTPConnectionPool(host='127.0.0.1',
#      port=8080): Max retries exceeded ... [WinError 10061]]
#
# No estaba rota: llama-server simplemente no estaba encendido. Y **nadie lo
# encendía**. `cambiar_a()` arranca el motor, pero sólo la llama el selector de
# modelos, o sea sólo cuando Alfa CAMBIA de modelo. Si ya estaba elegido —
# porque es lo que había ayer — no se cambia nada y no arranca nadie.
#
# Dos caminos llevan al mismo sitio:
#   · arrancar el ordenador: el motor no está, la elección guardada sí.
#   · salir del reposo: `dormir()` MATA llama-server y `despertar()` sólo
#     quitaba la bandera. Volvía «despierta» contra un puerto muerto.
#
# Ollama no aparece aquí porque no hace falta: es un servicio de Windows y
# carga el modelo en la primera petición. llama-server es un proceso que
# lanzamos nosotros; si no lo lanzamos, no existe.

LOCK = __import__("threading").Lock()


def asegurar(backend: str = "llamacpp") -> dict:
    """El motor, en marcha. Barato si ya lo está, y sin arrancarlo dos veces.

    Se llama antes de CADA petición, así que el caso normal —ya está vivo—
    tiene que costar casi nada: es un GET a `/v1/models` con dos segundos de
    paciencia y se acabó.

    El candado no es adorno: el chat y Telegram pueden pedir a la vez, y dos
    `arrancar` simultáneos son dos llama-server peleándose por el puerto 8080.
    """
    if (backend or "").strip() != "llamacpp":
        return {"success": True, "no_hace_falta": True}

    from .motores import _responde, arrancar, es_nuestro, estado

    url = (estado("llamacpp") or {}).get("salud", "")
    # Responde Y es el nuestro. Un llama-server ajeno en el 8080 (17-sep, el de
    # qwen3.8-distill de Alfa) responde igual; hablarle seria pedirle ornith a
    # quien solo tiene otro modelo. `arrancar` es quien explica de quien es.
    if _responde(url, timeout=2) and es_nuestro(url):
        return {"success": True, "ya_estaba": True}

    with LOCK:
        # Otra petición pudo arrancarlo mientras se esperaba el candado.
        if _responde(url, timeout=2) and es_nuestro(url):
            return {"success": True, "ya_estaba": True}

        r = arrancar("llamacpp")
        if not r.get("success"):
            return {"success": False, "error": r.get("error", "No pude arrancar llama.cpp.")}
        if not _esperar_salud(url):
            return {"success": False,
                    "error": f"Arranqué llama.cpp y no contestó en {ESPERA_SALUD} "
                             f"segundos. Mira data/servidor.log."}
        return {"success": True, "arrancado": True}
