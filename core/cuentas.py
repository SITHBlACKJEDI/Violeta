"""Los tokens de verdad, los que cuenta el motor.

Hasta hoy Violeta los ESTIMABA a cuatro caracteres por token, y por eso el
rótulo llevaba una tilde delante: `~75 gastados`. La estimación vale para
decidir cuánto recortar de un adjunto —ahí basta con no pasarse— y no vale
para nada de lo que Alfa ha pedido encima:

  - **La barra de indicadores.** Un medidor de contexto que va un 20% por
    encima o por debajo no es un medidor, es una decoración: la decisión que
    habilita —«¿compacto ya?»— se toma mal.
  - **El suelo como carretera.** Alfa, 11 de septiembre: «cuando esté haciendo
    búsquedas o trabajando debería empezar a pasar el piso del avatar rápido,
    eso le da velocidad a la aplicación». Atado a los tok/s de verdad deja de
    ser un adorno que sugiere velocidad y pasa a ser el velocímetro. Con una
    estimación sería una animación mintiendo con precisión decimal.

LOS DOS MOTORES LO DAN, MEDIDO HOY CONTRA LOS DE ESTA MÁQUINA

    Ollama      prompt_eval_count 15 · eval_count 12
                eval_duration 510.170.000 ns · prompt_eval_duration 2,78 s

    llama.cpp   usage.prompt_tokens 15 · usage.completion_tokens 12
                timings.predicted_per_second · timings.prompt_ms

Con una diferencia que cuesta una tarde si no se sabe: **llama.cpp no manda
las cuentas salvo que se las pidas**, con `stream_options.include_usage`. Sin
eso el stream termina sin un solo campo de conteo y parece que el motor no los
tiene.

POR QUÉ ESTO ES UN MÓDULO Y NO TRES LÍNEAS EN CADA BACKEND

Porque la parte que se equivoca no es leer el campo, es normalizarlo:
nanosegundos contra milisegundos, y un tok/s que un motor da hecho y el otro
hay que dividir. Aquí se prueba sin motor vivo, con los diccionarios de verdad
que devolvieron los dos.
"""
from __future__ import annotations

NS_POR_MS = 1_000_000


def _entero(v) -> int:
    try:
        n = int(v)
    except (TypeError, ValueError):
        return 0
    return n if n >= 0 else 0


def _real(v) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return 0.0
    # NaN e infinito: `f != f` es el truco de siempre para NaN. Un tok/s
    # infinito pintaría el suelo a velocidad infinita.
    if f != f or f in (float("inf"), float("-inf")) or f < 0:
        return 0.0
    return f


def vacias() -> dict:
    """Lo que se devuelve cuando el motor no dijo nada.

    Todo a cero y `hay` en falso. La UI mira `hay`, no los ceros: «0 tok/s» y
    «no lo sé» son cosas distintas y enseñarlas igual es la clase de mentira
    pequeña que hace que nadie se fíe del resto del panel.
    """
    return {"hay": False, "prompt": 0, "salida": 0, "total": 0,
            "tok_s": 0.0, "espera_ms": 0, "motor": ""}


def _armar(prompt: int, salida: int, tok_s: float, espera_ms: int,
           motor: str) -> dict:
    prompt, salida = _entero(prompt), _entero(salida)
    return {"hay": bool(prompt or salida),
            "prompt": prompt, "salida": salida, "total": prompt + salida,
            "tok_s": round(_real(tok_s), 1),
            "espera_ms": _entero(espera_ms), "motor": motor}


def de_ollama(d: dict | None) -> dict:
    """La última línea NDJSON de Ollama, la que trae `done: true`."""
    if not isinstance(d, dict):
        return vacias()
    salida = _entero(d.get("eval_count"))
    # `eval_duration` viene en NANOsegundos. Dividir por mil y llamarlo
    # milisegundos daría un tok/s mil veces mayor, y lo malo es que en la
    # pantalla se vería como un numero plausible.
    dur_ns = _real(d.get("eval_duration"))
    tok_s = (salida / (dur_ns / 1e9)) if dur_ns > 0 else 0.0
    return _armar(d.get("prompt_eval_count"), salida, tok_s,
                  _real(d.get("prompt_eval_duration")) / NS_POR_MS, "ollama")


def de_llamacpp(d: dict | None) -> dict:
    """El trozo de llama.cpp que trae `usage`, y a veces `timings`.

    Solo llega si se pidió `stream_options.include_usage`.
    """
    if not isinstance(d, dict):
        return vacias()
    uso = d.get("usage") if isinstance(d.get("usage"), dict) else {}
    t = d.get("timings") if isinstance(d.get("timings"), dict) else {}

    prompt = _entero(uso.get("prompt_tokens")) or _entero(t.get("prompt_n"))
    salida = (_entero(uso.get("completion_tokens"))
              or _entero(t.get("predicted_n")))

    # Este lo da hecho; si falta, se saca de los milisegundos.
    tok_s = _real(t.get("predicted_per_second"))
    if not tok_s:
        ms = _real(t.get("predicted_ms"))
        tok_s = (salida / (ms / 1000.0)) if ms > 0 else 0.0

    return _armar(prompt, salida, tok_s, _real(t.get("prompt_ms")), "llamacpp")


def _miles(n: int) -> str:
    """El separador de miles como se escribe en español.

    Que NO es «siempre a partir de mil»: los números de cuatro cifras van sin
    separador —3619, no 3.619— y a partir de cinco sí —16.384—. Es la regla de
    la RAE y es la que aplica el navegador con `toLocaleString('es-ES')`.

    Lo puse a mano con un `replace` y habría escrito «3.619» en el servidor
    mientras la interfaz escribía «3619» para el mismo número. Se vio
    comparando las dos pantallas, no leyendo el código.
    """
    n = _entero(n)
    return f"{n:,}".replace(",", ".") if n >= 10000 else str(n)


def frase(c: dict | None) -> str:
    """Una línea para enseñar debajo de la respuesta.

    Sin `hay` no se escribe nada: mejor un hueco que un cero inventado.
    """
    if not isinstance(c, dict) or not c.get("hay"):
        return ""
    partes = []
    if c.get("prompt"):
        partes.append(_miles(c["prompt"]) + " de entrada")
    if c.get("salida"):
        partes.append(_miles(c["salida"]) + " de salida")
    linea = " · ".join(partes)
    if c.get("tok_s"):
        linea += f" · {c['tok_s']:.1f}".replace(".", ",") + " tok/s"
    # La espera del primer token solo si es de las que se NOTAN. Alfa lleva el
    # punto 3 de la cola por esto —«la primera respuesta tarda 45 segundos»— y
    # decirle «0,2 s de espera» en las que no molestan solo tapa las que sí.
    espera = _entero(c.get("espera_ms"))
    if espera >= 3000:
        linea += f" · {espera / 1000:.0f} s hasta la primera letra"
    return linea
