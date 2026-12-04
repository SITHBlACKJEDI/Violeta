"""Quien esta haciendo ESTA peticion.

LA SEGUNDA MITAD DE s2 (3 de diciembre de 2026). La primera puso dueno a
cada chat y una cabecera que el navegador manda. Pero el nombre que usan las
43 descripciones de herramientas salia de `memory.json`, que tiene UNO para
toda la instalacion: con Alfa y su hija contra la misma Violeta, el ultimo
que se presentara le cambiaba el nombre al otro.

POR QUE UN `ContextVar` Y NO UN ARGUMENTO. `herramientas_todas()` se llama
desde siete sitios --agent.py, agent_grammar.py (dos), agent_prompt.py,
agent_mode.py (tres), server.py-- y ninguno tiene a mano la peticion HTTP.
Pasar el nombre por toda esa cadena seria tocar siete archivos por un dato
que solo necesita el ultimo, y el dia que alguien escriba el octavo se le
olvidara y nadie lo notara: las descripciones saldrian con el nombre del
otro, que es un fallo que no revienta, solo confunde.

Un `ContextVar` ademas aisla de verdad entre peticiones concurrentes, cosa
que una variable de modulo no hace: con dos personas escribiendole a la vez
--que es justo el caso-- una global se pisa sola.

ESTO NO ES UNA SESION NI UNA CREDENCIAL. Viene de una cabecera que cualquiera
puede escribir. Separa puestos de trabajo; no es una frontera.
"""
from __future__ import annotations

from contextvars import ContextVar

_QUIEN: ContextVar[str] = ContextVar("violeta_quien", default="")


def fijar(nombre: str) -> None:
    """Deja dicho quien hace esta peticion. Un nombre vacio es «no lo dijo»."""
    _QUIEN.set((nombre or "").strip())


def actual() -> str:
    """El nombre de esta peticion, o cadena vacia si nadie lo dijo."""
    try:
        return (_QUIEN.get() or "").strip()
    except Exception:
        return ""


def olvidar() -> None:
    """Se llama al TERMINAR la peticion.

    Sin esto, el nombre de una peticion se queda colgando para la siguiente
    que reutilice el mismo contexto --y el fallo seria que Violeta llama a
    Alfa por el nombre de su hija, que es exactamente lo que este archivo
    viene a arreglar--.
    """
    _QUIEN.set("")
