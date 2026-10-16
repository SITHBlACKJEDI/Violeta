"""Lo que pasa en Violeta, para quien esté mirando.

PEDIDO POR ALFA — 16 de octubre de 2026: «sale el mensaje que escribo en
telegram en el chat de la aplicación pero sólo cuando recargo el navegador, no
sale instantáneamente, no veo trabajar a Violeta».

Y era exactamente eso. Violeta ya tenía streaming de sobra, pero TODO ERA POR
PETICIÓN: la página abre un stream *para el turno que ella misma lanza*. Un
mensaje que entra por Telegram escribe en la sesión y no se lo cuenta a nadie,
así que la pestaña abierta no se entera hasta que se recarga.

Esto es la pieza de en medio que faltaba. Quien publica no sabe quién mira, y
quien mira no tiene que preguntar cada segundo. El canal de Telegram no
conoce la interfaz, la interfaz no conoce el canal, y aun así Violeta es UNA
sola: lo que le escribes desde el móvil se ve en la aplicación mientras pasa.

POR QUÉ EN MEMORIA Y NO EN DISCO. Esto es el presente, no el historial: el
historial ya vive en la sesión y se lee de ahí al abrir. Lo que falta es
enterarse MIENTRAS pasa, y para eso un archivo sólo añade escrituras y un
retraso. Si Violeta se reinicia, no hay nada que recuperar: lo que importaba
ya está guardado donde se guarda.

LAS DOS REGLAS QUE NO PUEDEN FALLAR
-----------------------------------
1. **Publicar nunca rompe el turno.** Si no hay nadie escuchando, si un
   oyente está muerto, si la cola está llena: da igual, el mensaje de Alfa se
   contesta. Un avisador que tumba lo que venía a avisar no vale nada. Por
   eso aquí NADA levanta hacia fuera.

2. **Nadie crece sin límite.** Una pestaña olvidada en segundo plano, o un
   navegador cerrado sin avisar, dejan una cola que nadie vacía. Se tira lo
   VIEJO, no lo nuevo: lo que acaba de pasar es justo lo que hay que enseñar
   cuando vuelva a mirar.
"""
from __future__ import annotations

import queue
import threading
import time

# Cuántos sucesos aguanta un oyente que no vacía. Doscientos son varios
# minutos de actividad: de sobra para una pestaña que recupera el foco, y
# poco para que importe la memoria si nunca vuelve.
TOPE_COLA = 200

_oyentes: list = []
_cerrojo = threading.Lock()


def suscribirse() -> queue.Queue:
    """Una cola propia. Hay que darse de baja al terminar."""
    q: queue.Queue = queue.Queue(maxsize=TOPE_COLA)
    with _cerrojo:
        _oyentes.append(q)
    return q


def darse_de_baja(q) -> None:
    with _cerrojo:
        try:
            _oyentes.remove(q)
        except ValueError:
            pass


def cuantos() -> int:
    with _cerrojo:
        return len(_oyentes)


def vaciar() -> None:
    """Para las pruebas. En marcha no lo llama nadie."""
    with _cerrojo:
        _oyentes.clear()


def _serializable(v):
    """Lo que no quepa en un JSON se cuenta por su nombre, no se tira el resto.

    La interfaz recibe esto como JSON. Un objeto raro colado en un `publicar`
    no puede tumbar el turno de Alfa, y callarlo del todo tampoco ayuda a
    averiguar quién lo metió.
    """
    if v is None or isinstance(v, (str, int, float, bool)):
        return v
    if isinstance(v, (list, tuple)):
        return [_serializable(x) for x in v]
    if isinstance(v, dict):
        return {str(k): _serializable(x) for k, x in v.items()}
    return f"<{type(v).__name__}>"


def publicar(tipo: str, **datos) -> None:
    """Un suceso para todo el que esté mirando. NUNCA levanta.

    `cuando` va siempre: sin la hora, la interfaz no puede ordenar lo que
    llegue tarde ni decir «esto pasó hace un rato».
    """
    try:
        suceso = {"tipo": str(tipo), "cuando": time.time()}
        for k, v in datos.items():
            suceso[str(k)] = _serializable(v)
    except Exception:
        return

    with _cerrojo:
        oyentes = list(_oyentes)
    for q in oyentes:
        try:
            q.put_nowait(suceso)
        except queue.Full:
            # LO VIEJO SE TIRA, LO NUEVO ENTRA. Al revés, un oyente atascado
            # se quedaría congelado en el pasado para siempre, que es peor
            # que no enseñar nada: enseñaría algo falso.
            try:
                q.get_nowait()
                q.put_nowait(suceso)
            except Exception:
                pass
        except Exception:
            pass
