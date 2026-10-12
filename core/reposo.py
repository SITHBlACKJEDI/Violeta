"""Que Violeta suelte la RAM cuando Alfa la necesita, sin cerrarla.

Alfa lo pidió el 2026-09-02, en mitad de una llamada con un compañero: iba a
cargar un modelo en LM Studio y Violeta tenía 19 GB ocupados con qwen3-coder.
Hasta ahora la única forma de recuperar esa memoria era matar el servidor, y
eso es un martillazo: se pierde la sesión, hay que volver a arrancar, y no hay
manera de saber si quedó algo colgado.

REPOSO es la forma civilizada. Un interruptor:

    DORMIDA    suelta todos los modelos de Ollama —los suyos y los que no— y
               no vuelve a cargar ninguno. La aplicación sigue en pie: el
               tablero, la biblioteca y la memoria funcionan igual, porque
               nada de eso necesita un modelo. Lo único que no puede es
               pensar, y lo dice.

    DESPIERTA  normal.

DOS DECISIONES QUE IMPORTAN:

Suelta TODOS los modelos, no solo el suyo. Alfa dijo "no importa el modelo que
esté cargado": si prueba tres en una tarde, no tiene por qué acordarse de cuál
dejó puesto.

Y dormida BLOQUEA de verdad. No basta con descargar: la siguiente petición
volvería a cargar los 19 GB en cuanto alguien escriba algo, y Alfa se
encontraría el experimento reventado sin saber por qué. Mientras duerme, quien
pida un modelo se lleva un mensaje, no una carga de memoria.

El estado va a disco: si el servidor se reinicia mientras Alfa experimenta,
Violeta tiene que seguir dormida.
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
from datetime import datetime
from pathlib import Path

import requests

_POR_DEFECTO = Path(__file__).parent.parent / "data" / "reposo.json"
# 127.0.0.1 y no "localhost": el nombre cuesta 2 segundos por peticion en
# Windows. Ver la nota en core/cerebro.py y tests/test_localhost.py.
# La URL se normaliza en un solo sitio: `OLLAMA_HOST` en la maquina de Alfa
# vale "0.0.0.0:11434" —sin esquema—, y con eso `requests` reventaba, el except
# se lo tragaba, y este modulo creia que nunca habia ningun modelo cargado.
# Ver core/red.py:base_ollama().
from .red import base_ollama as _base_ollama
OLLAMA = _base_ollama()
ESPERA = 15


def _ruta() -> Path:
    base = os.environ.get("VIOLETA_DATA_DIR")
    return Path(base) / "reposo.json" if base else _POR_DEFECTO


def memoria() -> dict:
    """RAM libre y total, en GB. Para poder enseñar cuánto se liberó."""
    try:
        if sys.platform == "win32":
            class _Mem(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong),
                            ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = _Mem()
            m.dwLength = ctypes.sizeof(_Mem)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return {"libre_gb": round(m.ullAvailPhys / 2**30, 1),
                    "total_gb": round(m.ullTotalPhys / 2**30, 1)}
        # En Linux/Mac: os.sysconf, que también es estándar.
        libre = os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
        total = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
        return {"libre_gb": round(libre / 2**30, 1),
                "total_gb": round(total / 2**30, 1)}
    except Exception:
        return {"libre_gb": None, "total_gb": None}


def cargados() -> list[dict]:
    """Los modelos que Ollama tiene en memoria AHORA MISMO."""
    try:
        r = requests.get(f"{OLLAMA}/api/ps", timeout=ESPERA)
        return [{"nombre": m.get("name") or m.get("model"),
                 "gb": round((m.get("size") or 0) / 2**30, 1)}
                for m in (r.json().get("models") or [])]
    except Exception:
        return []


def _soltar(nombre: str) -> bool:
    """Descarga un modelo. `keep_alive: 0` es como se le dice a Ollama
    'sueltalo ya' — no hay endpoint de descarga, se pide con la petición."""
    try:
        r = requests.post(f"{OLLAMA}/api/generate",
                          json={"model": nombre, "prompt": "", "keep_alive": 0},
                          timeout=ESPERA)
        return r.status_code < 500
    except Exception:
        return False


def _en_la_nube() -> bool:
    """Si lo elegido ahora mismo corre fuera de esta maquina.

    Mira los DOS carriles. El 12 de octubre Alfa estaba en modo agente con
    `gpt-oss:120b-cloud`, creando carpetas y escribiendo ficheros, y el panel
    decia DORMIDA en gris. Mirar solo el chat habria dejado su caso fuera.

    ANTE LA DUDA, NO SE PROMETE NADA. Mismo lado seguro que `frena()`: decirle
    que puede escribirle y que luego no conteste es peor que decir que duerme.
    """
    try:
        from backends.ollama_backend import es_de_nube
        from core.cerebro import seleccion_activa
        s = seleccion_activa()
        return es_de_nube(s.get("chat_model")) or es_de_nube(s.get("agent_model"))
    except Exception:
        return False


def estado() -> dict:
    """Lo que el panel enseña. No es el interruptor: es QUE PUEDE HACER.

    Son tres estados y no dos, y el que faltaba es el que mentia:

        despierta          -> LISTA
        dormida + nube     -> NUBE     puede trabajar, sin gastar esta maquina
        dormida + local    -> DORMIDA  no contesta hasta que la despierten

    `dormida` sigue diciendo la verdad del interruptor y no se toca; `nube` es
    lo que le falta al panel para no contradecir lo que Alfa esta viendo.
    """
    try:
        d = json.loads(_ruta().read_text(encoding="utf-8"))
    except Exception:
        d = {}
    durmiendo = bool(d.get("dormida"))
    return {"dormida": durmiendo,
            "nube": durmiendo and _en_la_nube(),
            "desde": d.get("desde", ""),
            "motivo": d.get("motivo", ""),
            "modelos": cargados(),
            **memoria()}


def dormida() -> bool:
    """Si el interruptor esta puesto. La pregunta cruda, sin matices."""
    try:
        return bool(json.loads(_ruta().read_text(encoding="utf-8")).get("dormida"))
    except Exception:
        return False


def frena(modelo) -> bool:
    """Si hay que parar ESTO que piden. La pregunta que deben hacer las puertas.

    No es lo mismo que `dormida()`. El reposo existe para liberar RAM y GPU, asi
    que la pregunta util no es «¿esta dormida?» sino **«¿esto va a gastar
    memoria de esta maquina?»**. Coincidian mientras todo era local.

    EL 26 DE SEPTIEMBRE se arreglo esto mismo en `OllamaBackend._en_reposo()`.
    Pero los endpoints cortan ANTES de llegar al backend, asi que por la puerta
    principal el arreglo no se notaba: el 12 de octubre un `glm-5.2:cloud`
    recibio «Estoy en reposo: he soltado los modelos para dejarte libre la RAM».

    Y dormida es EXACTAMENTE cuando Alfa quiere la nube: con la maquina llena
    --programando en Operiva, con dos brokers y TradingView-- pedir un modelo
    que corre fuera es el caso de uso, no la excepcion.

    SIN SABER QUE MODELO ES, SE FRENA. Equivocarse hacia el otro lado le
    revienta un experimento y le llena la memoria; este lado solo le hace darle
    al boton.
    """
    if not dormida():
        return False
    from backends.ollama_backend import es_de_nube
    return not es_de_nube(modelo)


def _guardar(d: dict) -> None:
    ruta = _ruta()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def _parar_motores() -> list[str]:
    """Para los motores que Violeta sabe arrancar, y devuelve cuáles paró.

    Sin esto, "Liberar RAM" hacía la mitad de su trabajo: descargaba los
    modelos de Ollama y dejaba llama-server con 16,6 GB. Alfa lo pulsó el
    2026-09-02 y la memoria no bajó — la aplicación decía "dormida" y hasta
    informaba de que quedaban 3,8 GB libres, o sea que veía el problema y no
    lo tocaba.

    Ollama sobrevive porque es un servicio del sistema y descarga sus modelos
    sola; llama-server es un proceso que Violeta lanzó y que hay que parar.
    """
    parados = []
    try:
        from .motores import listar, parar as _parar
        for clave in listar():
            r = _parar(clave)
            if r.get("success") and not r.get("ya_estaba"):
                parados.append(r.get("clave", clave))
    except Exception:
        pass
    return parados


def dormir(motivo: str = "") -> dict:
    """Suelta todos los modelos y deja de cargar hasta nueva orden."""
    antes = memoria()
    tenia = cargados()
    soltados = [m["nombre"] for m in tenia if _soltar(m["nombre"])]
    soltados += _parar_motores()
    _guardar({"dormida": True, "desde": datetime.now().isoformat(),
              "motivo": motivo})

    # La memoria no se devuelve al instante: Ollama tarda un momento en soltar.
    # Se mira después de pedirlo, no antes, o el número que sale es mentira.
    import time
    time.sleep(1.5)
    despues = memoria()
    liberado = None
    if antes["libre_gb"] is not None and despues["libre_gb"] is not None:
        liberado = round(despues["libre_gb"] - antes["libre_gb"], 1)
    return {"success": True, "dormida": True,
            "soltados": soltados,
            "gb_liberados": liberado,
            "siguen_cargados": [m["nombre"] for m in cargados()],
            **despues}


def despertar() -> dict:
    """Quitar la bandera Y devolver lo que el reposo se llevó.

    16 de septiembre de 2026: esto era una línea, y por eso Alfa leyó un
    `WinError 10061` justo después de despertarla. `dormir()` MATA llama-server
    —es un proceso que lanzamos nosotros, no un servicio— y despertar sólo
    ponía `dormida: False`. Violeta volvía «despierta» apuntando a un puerto
    vacío, y el primer mensaje se estrellaba.

    Se arranca aquí, y no en el primer mensaje, porque así los treinta segundos
    de carga pasan mientras Alfa escribe. `arrancar` vuelve en cuanto lanza el
    proceso: no bloquea al que pulsó el botón. Y si aun así el primer mensaje
    llega antes, `exclusivo.asegurar()` lo espera, que es su trabajo.
    """
    _guardar({"dormida": False, "desde": datetime.now().isoformat()})
    vueltos = []
    try:
        from .motores import arrancar, listar
        for clave in listar():
            r = arrancar(clave)
            if r.get("success") and not r.get("ya_estaba"):
                vueltos.append(clave)
    except Exception:
        # Despertar NUNCA falla por esto. Que no arranque un motor es molesto;
        # quedarse dormida sin poder despertar es estar rota.
        pass
    return {"success": True, "dormida": False, **memoria(),
            "modelos": cargados(), "motores_arrancados": vueltos}


AVISO = ("Estoy en reposo: he soltado los modelos para dejarte libre la RAM y "
         "la GPU. Dale al botón de reposo cuando quieras que vuelva.")


# --- El candado, en un solo sitio -----------------------------------------
# Esto empezó como tres guardias en tres endpoints, y puse uno en
# /api/agent/run creyendo que era /api/agent/stream: el modo agente cargó
# 7,1 GB con Violeta dormida, en mitad del experimento de Alfa. Lo baje al
# backend de Ollama... y hoy resulta que el backend por defecto del agente es
# llama.cpp, que no lo tenía. Dos veces el mismo error.
#
# Asi que el candado vive AQUI y los backends lo heredan. Un backend nuevo que
# no lo herede lo caza `test_reposo.py`, que recorre todos los que existan.

class RespetaReposo:
    """Mixin: dormida, este backend no llama a nadie.

    Se hereda ANTES que el resto (`class X(RespetaReposo, ...)`) para que sus
    comprobaciones vayan primero.
    """

    def _gasta_memoria_local(self) -> bool:
        """Este backend, con lo que tiene puesto, ocupa RAM o GPU de aqui?

        Por defecto SI: un backend nuevo se bloquea dormida mientras no diga
        lo contrario, que es el lado seguro del error. Lo sobreescribe quien
        pueda demostrar que no gasta nada de esta maquina.
        """
        return True

    def _en_reposo(self) -> bool:
        """Bloquear o no. Y la pregunta NO es «esta dormida».

        26 de septiembre de 2026. Alfa eligio Ollama Cloud en el selector y le
        contesto «estoy en reposo: he soltado los modelos para dejarte libre la
        RAM y la GPU». La frase es verdad y el bloqueo no tenia sentido: un
        modelo que corre en los servidores de Ollama no ocupa un byte de esta
        maquina, asi que dormida se negaba a hacer justo lo unico que si podia
        hacer sin gastar memoria.

        La regla estaba bien y el alcance estaba mal. Esto preguntaba «esta
        dormida?» cuando la pregunta es «esto va a gastar memoria de esta
        maquina?». Dos preguntas que daban la misma respuesta mientras todo
        era local, y que dejaron de darla en cuanto hubo nube.
        """
        try:
            return dormida() and self._gasta_memoria_local()
        except Exception:
            return False   # ante la duda, despierta: es lo util

    def _aviso_reposo(self) -> dict:
        return {"success": False, "error": AVISO, "reposo": True,
                "content": AVISO}
