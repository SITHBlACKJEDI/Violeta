"""Registra las herramientas propias de Violeta. Se importa una vez.

Cada familia vive en su módulo y expone `TODAS`. Aquí solo se juntan, en el
orden en que el modelo las lee. Las de MCP no van aquí: se registran cuando
arrancan sus servidores, porque dependen de lo que haya enchufado.

Durante la migración (REINGENIERIA.md §1) solo están las familias ya movidas.
`agent_mode.py` consulta el registro ANTES de sus cadenas viejas: lo que está
aquí se despacha por aquí; lo que aún no, sigue por donde iba.
"""
from . import registrar
from . import (archivos, documentos, ejecucion, identidad, internet,
               memoria, ofimatica, reloj, varias)

# El orden importa: es el orden en que el modelo lee las herramientas, y
# `herramientas_todas()` conserva el de AGENT_TOOLS para las que ya existían.
# Con este lote (2026-09-07) las 25 viejas estan aqui: el registro es la
# unica fuente y las cadenas elif de agent_mode.py se pueden borrar.
_FAMILIAS = (archivos.TODAS, varias.TODAS, documentos.TODAS, reloj.TODAS,
             internet.TODAS, ejecucion.TODAS, identidad.TODAS,
             # 21-sep-2026: la memoria como herramienta. Va la ultima para que
             # el orden que lee el modelo no cambie para las cuarenta anteriores.
             memoria.TODAS,
             # 3-dic-2026 (s3): escribir ofimatica, no solo leerla. Tambien al
             # final, y por lo mismo: una herramienta nueva que se cuele en
             # medio le cambia el orden a las cuarenta de antes, y lo que el
             # modelo lee cambia entero sin que nadie haya tocado una palabra.
             ofimatica.TODAS)

for _familia in _FAMILIAS:
    for _h in _familia:
        registrar(_h, reemplazar=True)

MIGRADAS = {h.nombre for familia in _FAMILIAS for h in familia}
