"""El botón de STOP. Que parar signifique parar.

Alfa, 10 de septiembre de 2026: «recuerda poner un botón de STOP para cuando
ya le he dicho qué hacer y está procesando, y quizás hay veces que como
humanos se nos olvidó escribir algo, entonces le damos stop... sea en chat o
como agente».

Y antes, medido el 7 de septiembre: **no existía ningún control de parada en
toda la interfaz**. Una tanda de doce pasos que arrancaba mal se miraba hasta
el final, y doce pasos son varios minutos de reloj.

LA DIFERENCIA ENTRE PARAR Y ESCONDER

Lo fácil es que la interfaz deje de escuchar: un `AbortController` en el
navegador y la respuesta desaparece de la pantalla. Eso no es parar. El modelo
sigue generando, el bucle sigue dando pasos, la GPU sigue ocupada, y el
siguiente mensaje de Alfa se encuentra la máquina llena. Peor todavía en modo
agente: los pasos que quedaban **siguen escribiendo en su disco** después de
que él haya pulsado parar, que es justo lo contrario de lo que pidió.

Así que la bandera vive en el servidor y la miran los dos bucles: el del chat
entre trozo y trozo, y el del agente entre paso y paso. Parar de verdad tarda
lo que tarde el trozo o el paso en curso —no se mata un proceso a medias— pero
no arranca ni uno más.

POR QUÉ EN MEMORIA Y NO EN DISCO

Porque una parada no sobrevive a un reinicio, y no debe: si Violeta se
reinicia, no hay nada corriendo que parar. Un fichero de banderas dejaría
paradas fantasma que bloquearían la siguiente sesión.
"""
from __future__ import annotations

import threading
import time

# Quién está corriendo y quién ha pedido parar. Un diccionario y un candado:
# el bucle del agente corre en un hilo y el endpoint que para corre en otro.
_LOCK = threading.Lock()
_PARADAS: dict[str, float] = {}
_EN_MARCHA: dict[str, float] = {}

# Cuánto vive una parada sin que nadie la recoja. Sin esto, pulsar parar
# cuando ya no hay nada corriendo dejaría la bandera puesta y mataría la
# SIGUIENTE tanda nada más empezar, que se leería como «Violeta no arranca».
CADUCA = 30.0


def _limpiar(ahora: float) -> None:
    for k, cuando in list(_PARADAS.items()):
        if ahora - cuando > CADUCA:
            _PARADAS.pop(k, None)


def empezar(cual: str = "chat") -> None:
    """Avisa de que arranca algo. Borra cualquier parada vieja de ese carril."""
    with _LOCK:
        _EN_MARCHA[cual] = time.time()
        _PARADAS.pop(cual, None)


def terminar(cual: str = "chat") -> None:
    with _LOCK:
        _EN_MARCHA.pop(cual, None)
        _PARADAS.pop(cual, None)
        _ULTIMO_USO[cual] = time.time()


# Cuándo se usó por última vez cada carril. Lo necesita `core/sitio.py` para
# no soltar un modelo que Alfa acaba de usar: soltar un 35B cuesta una recarga
# entera, así que hay que distinguir «lleva un rato quieto» de «lo está usando
# alternando». Sin esta marca sólo se sabe qué corre AHORA, y con eso se
# tomaría la decisión más cara posible.
_ULTIMO_USO: dict[str, float] = {}


def ocupado(cual: str) -> bool:
    """Si ese carril está contestando en este momento."""
    with _LOCK:
        return cual in _EN_MARCHA


def quieto_desde(cual: str) -> float | None:
    """Segundos desde que ese carril terminó. `None` si no se ha usado nunca
    en esta sesión —y entonces se puede soltar sin miedo— y 0.0 si está
    corriendo ahora."""
    with _LOCK:
        if cual in _EN_MARCHA:
            return 0.0
        cuando = _ULTIMO_USO.get(cual)
        return None if cuando is None else time.time() - cuando


def pedir(cual: str = "") -> dict:
    """Alfa ha pulsado parar. Sin `cual`, para todo lo que haya."""
    ahora = time.time()
    with _LOCK:
        _limpiar(ahora)
        carriles = [cual] if cual else (list(_EN_MARCHA) or ["chat", "agente"])
        for c in carriles:
            _PARADAS[c] = ahora
        corriendo = list(_EN_MARCHA)
    return {"success": True, "parados": carriles, "estaba_corriendo": corriendo}


def parado(cual: str = "chat") -> bool:
    """¿Hay que parar? La miran los bucles, así que tiene que ser barata."""
    ahora = time.time()
    with _LOCK:
        _limpiar(ahora)
        return cual in _PARADAS


def estado() -> dict:
    with _LOCK:
        return {"en_marcha": list(_EN_MARCHA), "parados": list(_PARADAS)}


def olvidar() -> None:
    """Para las pruebas, y para cuando el servidor arranca limpio."""
    with _LOCK:
        _PARADAS.clear()
        _EN_MARCHA.clear()
        _ULTIMO_USO.clear()
