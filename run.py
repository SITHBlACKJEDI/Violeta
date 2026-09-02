"""Arranque de Violeta.

Lo de `sys.stdout` no es paranoia: el lanzador usaba `pythonw` para que no
saliera ventana negra, y `pythonw` no tiene consola. Uvicorn escribe sus logs a
stdout, se encontraba con `None`, y el proceso MORIA EN SILENCIO. El .bat se
quedaba en "Arrancando Violeta..." esperando treinta segundos a algo que ya
estaba muerto (2026-09-01).

Ahora el .bat usa `python` con la ventana minimizada, pero esto se queda: si
algun dia alguien lo lanza sin consola, arranca igual y calla los logs en vez
de caerse.
"""
import sys

import uvicorn

# Sin consola no hay donde escribir. Se apaga el log antes que morir por el.
SIN_CONSOLA = sys.stdout is None or sys.stderr is None

if SIN_CONSOLA:
    import io
    sys.stdout = sys.stdout or io.StringIO()
    sys.stderr = sys.stderr or io.StringIO()

if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host="127.0.0.1",
        port=8000,
        log_level="critical" if SIN_CONSOLA else "info",
        access_log=not SIN_CONSOLA,
    )
