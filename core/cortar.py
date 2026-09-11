"""Cortar de verdad una respuesta HTTP que está bloqueada esperando bytes.

Escrito el 10 de septiembre de 2026, después de probar que `resp.close()` de
`requests` NO despierta a un hilo bloqueado en `iter_lines()`. Medido: con la
bandera puesta a los 3 segundos, la lectura seguía viva a los 90 y la prueba
murió por tiempo.

POR QUÉ `close()` NO BASTA

`close()` devuelve la conexión al pool y marca el objeto como cerrado, pero el
hilo que está dentro de `recv()` sigue dentro de `recv()`: nadie le ha dicho al
sistema operativo que ese socket se acabó. En Linux suele bastar porque el
descriptor se libera; en Windows el `recv` pendiente se queda esperando.

`shutdown(SHUT_RDWR)` sí se lo dice: el `recv` vuelve inmediatamente con cero
bytes o con un error, y el hilo se desbloquea. Es la diferencia entre colgar el
teléfono y cortar la línea.

POR QUÉ ESTO VIVE EN SU PROPIO MÓDULO

Porque es frágil por naturaleza: hay que bajar cuatro capas —requests, urllib3,
http.client, socket— y cualquiera de las cuatro puede cambiar de forma interna
en una versión. Aislarlo aquí significa que el día que se rompa, se rompe UNA
función con su prueba al lado, y no dos backends.

Y por eso `cortar()` no promete: devuelve si pudo. Quien la llama tiene que
seguir funcionando cuando la respuesta es «no».
"""
from __future__ import annotations

import socket


def _socket_de(resp):
    """Baja por las capas hasta el socket. Devuelve None si alguna cambió.

    requests.Response → urllib3.HTTPResponse → http.client.HTTPResponse
                      → socket.socket
    """
    for camino in (
        lambda r: r.raw._fp.fp.raw._sock,      # https, envuelto en SSL
        lambda r: r.raw._fp.fp._sock,          # http a pelo
        lambda r: r.raw._connection.sock,      # urllib3 reciente
        lambda r: r.raw._original_response.fp.raw._sock,
    ):
        try:
            s = camino(resp)
            if isinstance(s, socket.socket):
                return s
        except Exception:
            continue
    return None


def cortar(resp) -> bool:
    """Corta la línea para que quien esté leyendo se desbloquee YA.

    Devuelve True si llegó al socket. Nunca lanza: esto se llama desde un hilo
    vigilante, y una excepción ahí no la recoge nadie.
    """
    if resp is None:
        return False
    cortado = False
    try:
        s = _socket_de(resp)
        if s is not None:
            try:
                s.shutdown(socket.SHUT_RDWR)
                cortado = True
            except OSError:
                # Ya estaba cerrado, o nunca llegó a conectarse. Las dos son
                # el resultado que se buscaba.
                cortado = True
    except Exception:
        pass
    # Y además el cierre normal, para devolver la conexión al pool. Si el
    # corte funcionó esto es redundante; si no, es lo único que hay.
    try:
        resp.close()
    except Exception:
        pass
    return cortado
