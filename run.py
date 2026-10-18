"""Arranque de Violeta.

Lo de `sys.stdout` no es paranoia. El lanzador usaba `pythonw` para que no
saliera ventana negra, y `pythonw` no tiene consola: uvicorn escribe sus logs a
stdout, se encontraba con `None`, y el proceso MORÍA EN SILENCIO. El .bat se
quedaba treinta segundos esperando a algo que ya estaba muerto (2026-09-01).

Arreglado eso, `pythonw` funciona y Alfa no tiene ninguna ventana en la barra.
Pero sin ventana tampoco hay donde ver un error, que es justo lo que hizo falta
para diagnosticar este fallo. Así que sin consola el log va a un ARCHIVO:
invisible cuando funciona, y con rastro cuando no.
"""
import logging
import os
import sys
from pathlib import Path

import uvicorn

RAIZ = Path(__file__).parent
REGISTRO = RAIZ / "data" / "servidor.log"

# Sin consola no hay donde escribir. Se apaga el log de pantalla, pero NO se
# tira: se guarda, porque un fallo sin rastro es el que cuesta dos horas.
SIN_CONSOLA = sys.stdout is None or sys.stderr is None


def donde_escuchar() -> tuple[str, int]:
    """En qué dirección y puerto. Local salvo que se pida otra cosa.

    SIGUE SIENDO 127.0.0.1 POR DEFECTO, y no es pereza: detrás del agente hay
    `shell_run` y `python_run`. Abrirlo a la red de serie sería regalárselo a
    cualquiera que esté en la misma wifi. Quien lo abra, que sea porque lo ha
    decidido.

    Pero estaba ESCRITO DENTRO de la llamada, y eso obliga a editar el código
    fuente para una instalación normal. Alfa, 18 de octubre de 2026: Marc la
    instala en la DGX Spark de la empresa, por SSH, y esa máquina no tiene
    navegador. Lo limpio ahí es un túnel SSH y dejar esto como está; pero si
    alguien necesita abrirlo, que no tenga que tocar el programa.

    Una errata en la variable no puede dejar a nadie sin Violeta: si el
    puerto no es un número, se usa el de siempre.
    """
    host = (os.environ.get("VIOLETA_HOST") or "127.0.0.1").strip() or "127.0.0.1"
    try:
        puerto = int(os.environ.get("VIOLETA_PORT") or 8000)
    except (TypeError, ValueError):
        puerto = 8000
    return host, puerto

if SIN_CONSOLA:
    import io
    sys.stdout = sys.stdout or io.StringIO()
    sys.stderr = sys.stderr or io.StringIO()
    REGISTRO.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(REGISTRO), filemode="w", level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s")


if __name__ == "__main__":
    # EL LANZADOR PIDE EL MOTOR. El modulo `server` no lo arranca solo.
    #
    # Con el router de llama.cpp arrancar el servidor es gratis —abre en menos
    # de un segundo con cero modelos dentro— asi que tenerlo levantado desde
    # el principio sale a cuenta: el selector dice la verdad y el primer
    # mensaje del agente no paga el arranque encima de la carga.
    #
    # Pero eso lo decide QUIEN ARRANCA VIOLETA, no quien importa el modulo:
    # las pruebas importan `server` y no pueden encender un servidor de 20 GB
    # en la maquina de nadie.
    os.environ["VIOLETA_CALENTAR_MOTOR"] = "1"

    host, puerto = donde_escuchar()
    uvicorn.run(
        "server:app",
        host=host,
        port=puerto,
        # Sin consola: nada a pantalla, todo al archivo por logging.
        log_config=None if SIN_CONSOLA else uvicorn.config.LOGGING_CONFIG,
        log_level="info",
        # El "GET /api/health 200 OK" de cada segundo no le dice nada a nadie.
        access_log=False,
    )
