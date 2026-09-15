"""¿Hay algo escuchando ahí? Una pregunta de socket, no de HTTP.

Vive aparte porque lo necesitan tres sitios que no deberían importarse entre
ellos: `cerebro` (qué modelo hay), `motores` (arrancar y parar servidores) y
los `backends` (¿estás vivo?).

POR QUÉ EXISTE. Preguntarle a un servidor apagado con `requests.get` cuesta
SEGUNDOS: la librería resuelve el nombre, intenta, reintenta y da vueltas
antes de rendirse. Medido el 2026-09-03 en la máquina de Alfa:

    requests.get a llama.cpp apagado          4.010 ms
    socket a "localhost"  (IPv6 primero)        700 ms
    socket a "127.0.0.1"                          2 ms

Y eso no se pregunta una vez: se pregunta al construir cada prompt, al
comprobar la salud de los backends, al listar modelos. Al abrir Violeta se
sumaban 8,7 segundos solo en comprobar si los servidores estaban vivos, y
durante esos 8,7 segundos la aplicación entera no respondía a nada.
"""
from __future__ import annotations

import socket
import time

# 0,05 s y no más.
#
# Windows NO rechaza la conexión a un puerto cerrado ni siquiera en loopback:
# se queda callado. O sea que cuando el servidor está apagado la sonda SIEMPRE
# agota el plazo entero — el plazo *es* el coste. Medido el 2026-09-05:
#
#     puerto muerto, timeout 0,02  ->  29,8 ms
#     puerto muerto, timeout 0,05  ->  50,0 ms
#     puerto muerto, timeout 0,12  -> 120,6 ms
#     puerto VIVO,   timeout 0,05  ->   0,5 ms
#
# Un servidor vivo en localhost contesta en medio milisegundo. 0,05 le deja
# noventa veces ese margen y corta a la mitad lo que cuesta un servidor
# apagado. Bajar más ahorra poco y empieza a arriesgar falsos negativos con
# la máquina cargada.
ESPERA = 0.05


# Memoria de un segundo y medio.
#
# Al abrir la aplicacion se pregunta lo mismo varias veces seguidas: salud de
# los backends, lista de modelos, ficha del cerebro. Con el servidor APAGADO
# cada sonda paga los 0,12 s enteros —Windows no rechaza, se calla—, asi que
# tres preguntas identicas cuestan 360 ms en vez de 120.
#
# Corto a proposito: si Alfa arranca llama.cpp, Violeta tiene que enterarse en
# el siguiente parpadeo, no cuando le apetezca a una cache.
_MEMORIA_S = 1.5
_visto: dict[tuple, tuple[float, bool]] = {}


def puerto_abierto(host: str = "127.0.0.1", puerto: int = 0,
                   espera: float = ESPERA) -> bool:
    """True si hay algo escuchando. Nunca lanza, nunca tarda."""
    if not puerto:
        return False
    clave = (host, puerto)
    ahora = time.monotonic()
    cacheado = _visto.get(clave)
    if cacheado and ahora - cacheado[0] < _MEMORIA_S:
        return cacheado[1]
    try:
        with socket.create_connection((host, puerto), timeout=espera):
            abierto = True
    except Exception:
        abierto = False
    _visto[clave] = (ahora, abierto)
    return abierto


def olvidar() -> None:
    """Tira la memoria. La llama quien acaba de arrancar o parar un motor:
    despues de eso, lo de hace un segundo ya no vale."""
    _visto.clear()


def de_url(url: str, espera: float = ESPERA) -> bool:
    """Lo mismo, pero sacando host y puerto de una URL.

    Para las URLs de fuera —api.ollama.com y demás— devuelve True sin
    preguntar: una sonda de socket a internet tarda lo que tarde la red, que
    es justo lo que estamos evitando. Lo remoto se comprueba cuando se usa,
    no al abrir la aplicación.
    """
    from urllib.parse import urlparse
    try:
        p = urlparse(url)
    except Exception:
        return False
    host = (p.hostname or "").lower()
    if not host:
        # Una URL vacia o rota no es "algo de fuera": es nada. Sin esta linea
        # un backend sin URL configurada salia declarado vivo.
        return False
    if host not in ("127.0.0.1", "localhost", "::1", "0.0.0.0"):
        return True
    puerto = p.port or (443 if p.scheme == "https" else 80)
    return puerto_abierto("127.0.0.1", puerto, espera)


def base_ollama() -> str:
    """La URL de Ollama, salga como salga `OLLAMA_HOST` del entorno.

    EL FALLO QUE TAPA ESTA FUNCIÓN — 15 de septiembre de 2026.

    Dos módulos hacían lo mismo por su cuenta:

        os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434").rstrip("/")

    y eso da por hecho que si la variable existe trae esquema. En la máquina de
    Alfa vale **`0.0.0.0:11434`**, sin `http://`, que es lo normal: esa variable
    la lee Ollama para saber DÓNDE ESCUCHAR, no para que un cliente la use tal
    cual.

    Consecuencia, medida: `requests` reventaba con `InvalidSchema`, el `except`
    se lo tragaba, y entonces

      · `reposo.cargados()` devolvía **siempre** lista vacía — o sea que
        Violeta creía que nunca había ningún modelo cargado
      · `reposo._soltar()` devolvía **siempre** `False` — no podía descargar
        un modelo de Ollama ni queriendo

    Y de ahí colgaban dos cosas que parecían funcionar: el botón LIBERAR RAM
    —que no soltaba nada de Ollama— y el `_recolocar()` de `core/sitio.py`, que
    es justo la pieza que hace real el ×2,3 de velocidad que medimos ese mismo
    día. Se midió a mano con la URL buena; dentro de la aplicación no hacía nada.

    Dos arreglos, y el segundo importa tanto como el primero:

      1. Si no trae esquema, se le pone `http://`.
      2. `0.0.0.0` se cambia por `127.0.0.1`. Como destino de un cliente,
         `0.0.0.0` significa «esta máquina» sólo por accidente en algunos
         sistemas: es una dirección para ESCUCHAR en todas las interfaces, no
         para llamar. Escribirla en una petición es pedir un fallo distinto en
         cada sistema operativo.
    """
    import os
    from urllib.parse import urlsplit

    crudo = (os.environ.get("OLLAMA_HOST") or "").strip()
    if not crudo:
        return "http://127.0.0.1:11434"
    if "://" not in crudo:
        crudo = "http://" + crudo
    partes = urlsplit(crudo)
    host = partes.hostname or "127.0.0.1"
    if host in ("0.0.0.0", "::", "[::]"):
        host = "127.0.0.1"
    puerto = partes.port or 11434
    return f"{partes.scheme or 'http'}://{host}:{puerto}"
