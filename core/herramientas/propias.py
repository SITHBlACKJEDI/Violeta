"""Registra las herramientas propias de Violeta. Se importa una vez.

Cada familia vive en su módulo y expone `TODAS`. Aquí solo se juntan, en el
orden en que el modelo las lee. Las de MCP no van aquí: se registran cuando
arrancan sus servidores, porque dependen de lo que haya enchufado.

Durante la migración (REINGENIERIA.md §1) solo están las familias ya movidas.
`agent_mode.py` consulta el registro ANTES de sus cadenas viejas: lo que está
aquí se despacha por aquí; lo que aún no, sigue por donde iba.
"""
from . import registrar
from . import archivos, identidad

for _h in (*archivos.TODAS, *identidad.TODAS):
    registrar(_h, reemplazar=True)

MIGRADAS = {h.nombre for h in (*archivos.TODAS, *identidad.TODAS)}
