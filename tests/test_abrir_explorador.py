"""Abrir el Explorador de Windows sin abrir el archivo.

Alfa, 7 de septiembre de 2026: «un explorador de archivos que conecte
directamente con mi explorador de archivos de windows de mi disco duro todo
real».

El endpoint `/api/fs/abrir` es el único sitio de Violeta que lanza un proceso
a partir de una ruta que viene de la interfaz, así que es donde más fácil
sería hacerlo mal. Se prueban exactamente las tres formas de hacerlo mal:

  1. Abrir el archivo en vez de la carpeta. `os.startfile("cosa.xlsx")` lanza
     el programa que Windows tenga asociado a esa extensión — o sea, ejecuta
     código elegido por el registro del sistema, no por nosotros. Aquí SIEMPRE
     se lanza explorer.exe.
  2. Saltarse el sandbox. La ruta pasa por `is_path_allowed` antes de nada.
  3. Meter un comando por las comillas. Los argumentos van en una lista y sin
     shell, así que un punto y coma en el nombre de la carpeta es un punto y
     coma en el nombre de la carpeta.
"""
import asyncio
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

_TEMP = tempfile.mkdtemp(prefix="violeta_abrir_")
os.environ["VIOLETA_DATA_DIR"] = _TEMP

import server  # noqa: E402


class _PopenFalso:
    """Guarda con qué se le llamó en vez de lanzar nada."""
    ultima = None

    def __init__(self, args, **kw):
        _PopenFalso.ultima = {"args": args, "kw": kw}


def _abrir(ruta):
    _PopenFalso.ultima = None
    with patch("subprocess.Popen", _PopenFalso):
        r = asyncio.run(server.fs_abrir(server.FsAbrirRequest(path=ruta)))
    return r, _PopenFalso.ultima


class AbrirExplorador(unittest.TestCase):

    def test_una_carpeta_del_sandbox_se_abre_con_explorer(self):
        r, llamada = _abrir(str(RAIZ))
        self.assertTrue(r["success"], r.get("error"))
        self.assertEqual(llamada["args"][0], "explorer.exe")
        self.assertEqual(llamada["args"][1], str(RAIZ))

    def test_un_archivo_se_SEÑALA_nunca_se_ejecuta(self):
        objetivo = RAIZ / "server.py"
        r, llamada = _abrir(str(objetivo))
        self.assertTrue(r["success"], r.get("error"))
        self.assertEqual(llamada["args"][0], "explorer.exe",
                         "se lanzó algo que no es el Explorador")
        self.assertTrue(llamada["args"][1].startswith("/select,"),
                        "a un archivo hay que hacerle /select, no abrirlo")
        self.assertIn("server.py", llamada["args"][1])

    def test_nunca_se_usa_el_shell(self):
        # shell=True convertiría el nombre de una carpeta en un comando.
        _, llamada = _abrir(str(RAIZ))
        self.assertFalse(llamada["kw"].get("shell", False))
        self.assertIsInstance(llamada["args"], list,
                              "los argumentos van en lista, nunca en una cadena")

    def test_fuera_del_sandbox_no_se_lanza_nada(self):
        r, llamada = _abrir("C:/Windows/System32")
        self.assertFalse(r["success"])
        self.assertIn("sandbox", r["error"].lower())
        self.assertIsNone(llamada, "se lanzó un proceso para una ruta prohibida")

    def test_una_ruta_que_no_existe_no_lanza_nada(self):
        r, llamada = _abrir(str(RAIZ / "no_existe_esta_carpeta_12345"))
        self.assertFalse(r["success"])
        self.assertIsNone(llamada)

    def test_ruta_vacia_no_lanza_nada(self):
        r, llamada = _abrir("   ")
        self.assertFalse(r["success"])
        self.assertIsNone(llamada)


if __name__ == "__main__":
    unittest.main()
