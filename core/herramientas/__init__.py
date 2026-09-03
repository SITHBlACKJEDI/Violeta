"""El registro: dónde están todas las herramientas de Violeta.

    from core.herramientas import registrar, buscar, todas

    registrar(MiHerramienta())      # una vez, al importar su módulo
    h = buscar("fs_list")           # None si no existe
    for h in todas(): ...           # en orden de registro

Las herramientas propias se registran al importar `core.herramientas.propias`.
Las de MCP se registran al arrancar sus servidores, y se borran si se caen:
por eso hay `desregistrar` y `registrar` acepta reemplazar.

Un nombre no puede estar dos veces: la segunda vez reemplaza y avisa por la
bitácora, porque casi siempre es un error de copia y pega.
"""
from __future__ import annotations

from .base import Herramienta, desde_declaracion

_REGISTRO: dict[str, Herramienta] = {}


def registrar(h: Herramienta, reemplazar: bool = False) -> Herramienta:
    if not h.nombre:
        raise ValueError(f"{h!r} no tiene nombre")
    if h.nombre in _REGISTRO and not reemplazar:
        try:
            from ..bitacora import anotar
            anotar("herramientas", f"'{h.nombre}' registrada dos veces; se reemplaza")
        except Exception:
            pass
    _REGISTRO[h.nombre] = h
    return h


def desregistrar(nombre: str) -> None:
    _REGISTRO.pop(nombre, None)


def buscar(nombre: str) -> Herramienta | None:
    return _REGISTRO.get(nombre)


def todas() -> list[Herramienta]:
    return list(_REGISTRO.values())


def nombres() -> list[str]:
    return list(_REGISTRO)


def declaraciones() -> list[dict]:
    """La lista con la forma de `AGENT_TOOLS`, para lo que aún la lee así."""
    return [h.declaracion() for h in _REGISTRO.values()]


def vaciar() -> None:
    """Solo para tests."""
    _REGISTRO.clear()


__all__ = ["Herramienta", "desde_declaracion", "registrar", "desregistrar",
           "buscar", "todas", "nombres", "declaraciones", "vaciar"]
