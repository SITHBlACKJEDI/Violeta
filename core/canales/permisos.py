"""Aprobar desde el móvil lo que el agente se para a preguntar.

ALFA, 16 de octubre de 2026: «¿o sólo necesitas la palabra aprobado acá en el
chat? porque en la aplicación no veo sino tu respuesta pero no veo ningún
botón que diga que puedo aprobar».

La respuesta era NO. Escribió «Aprobado» y no pasó nada, y no podía pasar: la
aprobación sólo existía como BOTÓN en el panel del modo agente, y sólo para
tareas lanzadas desde ahí. Desde el chat —ni en la aplicación ni en el
móvil— no había por dónde.

Lo que costaba: 17 de las 43 herramientas quedaban muertas desde el teléfono.
Violeta anunciaba «las he lanzado al sistema de tareas», se paraba a pedir
permiso, y ahí moría el turno. Pasó dos veces en una conversación, y Alfa se
fue a descansar creyendo que su semana estaba en el tablero.

POR QUÉ ESTO Y NO `auto_confirm`
--------------------------------
Lo fácil habría sido dejar que los mensajes de Telegram ejecuten sin
preguntar. Detrás del agente están `shell_run`, `python_run` y `fs_delete`:
un mensaje desde un móvil que borra ficheros en el PC de Alfa no es una
comodidad, es una puerta trasera. La confirmación se mantiene SIEMPRE; lo que
se arregla es que ahora se pueda contestar.

LAS CUATRO REGLAS, Y NINGUNA ES DECORACIÓN
------------------------------------------
1. **Se aprueba lo que se pidió, no lo que haya.** El permiso guarda el paso
   exacto que esperaba. Un «sí» suelto, sin nada pendiente, no ejecuta nada.
2. **Caduca.** Un permiso eterno es una mina: Alfa escribe «sí» tres horas
   después pensando en otra cosa y se ejecuta lo de antes.
3. **Un solo uso.** Aprobar una vez no deja la puerta abierta.
4. **Por `chat_id`.** Lo que aprueba Alfa es de Alfa, nunca una lista global.

EN MEMORIA Y NO EN DISCO, a propósito: si Violeta se reinicia, lo pendiente se
pierde y hay que volver a pedirlo. Es lo correcto — un permiso que sobrevive a
un reinicio es un permiso que nadie recuerda haber dado.
"""
from __future__ import annotations

import threading
import time

# Cuánto vale un permiso sin usar. Cinco minutos es lo que tarda Alfa en leer
# la pregunta en el móvil y contestar; más allá, lo normal es que ya esté a
# otra cosa y el «sí» sea de otra conversación.
VIGENCIA = 300

# Lo que cuenta como aprobar. La frase ENTERA tiene que ser una de estas: «si
# puedes, mira el informe» empieza por «si» y es una petición, no un permiso.
# Ejecutar un borrado por eso sería indefendible.
_SI = {"si", "sí", "ok", "okay", "vale", "dale", "aprobado", "aprobada",
       "aprobar", "adelante", "hazlo", "hazla", "venga", "correcto", "yes",
       "sip", "claro", "procede"}
_NO = {"no", "nel", "cancela", "cancelar", "para", "parar", "déjalo",
       "dejalo", "mejor no", "nada", "stop", "olvidalo", "olvídalo"}

_pendientes: dict = {}
_cerrojo = threading.Lock()


def _limpio(texto) -> str:
    t = str(texto or "").strip().lower()
    return t.rstrip(".!,;:").strip()


def ES_SI(texto) -> bool:
    return _limpio(texto) in _SI


def ES_NO(texto) -> bool:
    return _limpio(texto) in _NO


def anotar(quien, paso: dict, que: str, ahora: float | None = None) -> None:
    """Queda pendiente de que Alfa diga que sí.

    `que` son las palabras con las que explicárselo: «¿apruebo QUE?» sin eso
    no tiene respuesta.

    Uno nuevo SUSTITUYE al viejo: si Violeta vuelve a pedir permiso, lo que se
    aprueba es lo último que pidió, no lo que quedó colgando hace diez
    minutos. Guardar una cola sería peor: un «sí» aprobaría algo que Alfa ya
    no tiene delante.
    """
    with _cerrojo:
        _pendientes[str(quien)] = {
            "paso": paso, "que": str(que or ""),
            "cuando": time.time() if ahora is None else ahora,
        }


def pendiente(quien, ahora: float | None = None):
    """Lo que está esperando permiso, o None. No lo gasta."""
    t = time.time() if ahora is None else ahora
    with _cerrojo:
        p = _pendientes.get(str(quien))
        if not p:
            return None
        if t - p["cuando"] > VIGENCIA:
            _pendientes.pop(str(quien), None)
            return None
        return dict(p)


def cobrar(quien, texto, ahora: float | None = None):
    """El permiso, si esto era un «sí» y había algo esperando. Lo GASTA.

    Devuelve None cuando no hay nada pendiente, cuando caducó, cuando el
    texto no es un sí, o cuando es de otro chat. En todos esos casos no se
    ejecuta nada, que es lo que tiene que pasar.
    """
    if not ES_SI(texto):
        if ES_NO(texto):
            with _cerrojo:
                _pendientes.pop(str(quien), None)
        return None
    p = pendiente(quien, ahora)
    if not p:
        return None
    with _cerrojo:
        _pendientes.pop(str(quien), None)
    return p


def olvidar(quien) -> None:
    with _cerrojo:
        _pendientes.pop(str(quien), None)


def olvidar_todo() -> None:
    """Para las pruebas, y para cuando el canal se apaga."""
    with _cerrojo:
        _pendientes.clear()
