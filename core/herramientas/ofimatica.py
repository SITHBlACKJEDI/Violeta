"""La herramienta con la que Violeta escribe ofimatica.

`core/ofimatica.py` sabe convertir markdown en un .docx. Esto es el cable que
hace que el modelo pueda llamarlo: sin esta herramienta, el modulo es codigo
perfecto que nadie usa nunca. En este proyecto esa mitad se ha quedado suelta
diecisiete veces y siempre con la misma cara: la pieza construida y sin
enchufar.

POR QUE EL LIMITE DEL SANDBOX VIVE AQUI Y NO EN EL MODULO. `core/ofimatica.py`
es un modulo de formatos: convierte texto en XML comprimido y no tiene por que
saber donde puede escribir Violeta. Quien lo sabe es `core/filesystem.py`, que
es quien lleva las raices. Asi que la frontera se pone en la puerta, igual que
`fs_write`, y hay una prueba que la vigila por si alguien la quita.
"""
from __future__ import annotations

from .base import Herramienta


def _r(resultado: dict) -> dict:
    return resultado.get("result", resultado) if isinstance(resultado, dict) else {}


class OfiEscribir(Herramienta):
    nombre = "ofi_escribir"
    descripcion = (
        "Escribe ofimatica de verdad: .docx (Word), .xlsx (Excel) y .pptx "
        "(PowerPoint). Le pasas el contenido en MARKDOWN --titulos con #, "
        "negrita con **, listas con -, tablas con |-- y la extension decide "
        "el formato. Usala cuando Alfa te pida una carta, un informe, un "
        "acta, un presupuesto, una hoja de gastos o una presentacion: "
        "cualquier cosa que haya que abrir en Office o mandar a alguien de "
        "fuera. "
        "PARA .xlsx hace falta al menos una tabla de markdown, y dentro de "
        "una tabla las FORMULAS cuentan las filas DE ESA TABLA, con la "
        "cabecera como fila 1: si la tabla tiene cabecera y tres gastos, el "
        "total es =SUMA(B2:B4). Escribelas en espanol, que ya se traducen. "
        "PARA .pptx cada titulo con # abre una diapositiva y le da su "
        "nombre; lo que pongas debajo es su contenido. "
        "Para texto plano (.md, .txt, .html, .svg) usa fs_write, que es mas "
        "directo."
    )
    args = {"ruta": "ruta ABSOLUTA con su extension, p.ej. C:/Trabajo/carta.docx",
            "contenido": "el documento entero escrito en markdown"}
    pide_permiso = True
    icono = "\U0001f4c4"

    def ejecutar(self, args, cwd):
        from ..filesystem import is_path_allowed
        from ..ofimatica import escribir

        ruta = (args.get("ruta") or args.get("path") or "").strip()
        if not ruta:
            return {"success": False,
                    "error": "Dame la ruta completa donde lo dejo."}
        if not is_path_allowed(ruta):
            return {"success": False,
                    "error": f"Path fuera del sandbox: {ruta}"}

        return escribir(ruta, args.get("contenido") or args.get("content") or "")

    def para_humano(self, args):
        ruta = args.get("ruta") or args.get("path") or "?"
        cuanto = len(args.get("contenido") or args.get("content") or "")
        return f"\U0001f4c4 Escribir documento ({cuanto} chars) \u2192 {ruta}"

    def para_modelo(self, resultado, tope=800):
        r = _r(resultado)
        if not r.get("success"):
            return r.get("error", "no pude escribirlo")
        # LA RUTA VA EN LA RESPUESTA A PROPOSITO: el modelo se la repite a
        # quien se lo pidio, y esa persona tiene que poder abrir el archivo.
        return (f"Escrito: {r.get('ruta')} "
                f"({r.get('bloques', 0)} bloques, {r.get('bytes', 0)} bytes). "
                f"Dile la ruta exacta.")

    def resumen(self, resultado):
        r = _r(resultado)
        return r.get("error") or f"{r.get('bytes', 0)} bytes"


TODAS = [OfiEscribir()]
