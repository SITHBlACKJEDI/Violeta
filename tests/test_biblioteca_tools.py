"""Que Violeta pueda usar su propia biblioteca.

Una biblioteca que solo se llena desde un formulario es un marcador de
navegador. Lo que la hace suya es poder decirle "guarda este link" o
"¿dónde tenía la ruta del Qwen?" y que lo haga ella.

Por eso son herramientas del agente, con la misma forma que fs_read o
shell_run, y no un caso especial cableado aparte.
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import biblioteca as bib
from core.agent_mode import AGENT_TOOLS, execute_step


class BaseTools(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viobibtool_"))
        p = patch.object(bib, "ARCHIVO", self.dir / "biblioteca.json")
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)

    def paso(self, accion, args, confirmar=True):
        return execute_step({"action": accion, "args": args},
                            str(self.dir), auto_confirm=confirmar)


class TestLasToolsExisten(BaseTools):

    def test_violeta_conoce_guardar_y_buscar_en_la_biblioteca(self):
        nombres = [t["name"] for t in AGENT_TOOLS]

        self.assertIn("biblio_guardar", nombres)
        self.assertIn("biblio_buscar", nombres)

    def test_buscar_no_pide_confirmacion_pero_guardar_si(self):
        """Leer es inocuo; escribir en la biblioteca de Alfa, no."""
        por_nombre = {t["name"]: t for t in AGENT_TOOLS}

        self.assertFalse(por_nombre["biblio_buscar"]["requires_confirm"])
        self.assertTrue(por_nombre["biblio_guardar"]["requires_confirm"])


class TestUsarlas(BaseTools):

    def test_violeta_guarda_un_recurso(self):
        r = self.paso("biblio_guardar", {
            "titulo": "MCP Servers", "tipo": "link",
            "contenido": "https://github.com/modelcontextprotocol/servers",
            "etiquetas": ["mcp"],
        })

        self.assertTrue(r["success"])
        self.assertEqual(len(bib.listar()["recursos"]), 1)

    def test_violeta_encuentra_lo_que_guardo(self):
        self.paso("biblio_guardar", {
            "titulo": "Ruta del Qwen3.6", "tipo": "ruta",
            "contenido": "C:/DISCOPLUTON/models/Qwen3.6.gguf", "etiquetas": ["modelo"],
        })

        r = self.paso("biblio_buscar", {"consulta": "qwen"})

        self.assertTrue(r["success"])
        self.assertEqual(r["result"]["total"], 1)

    def test_guardar_sin_confirmacion_no_escribe_nada(self):
        r = self.paso("biblio_guardar", {"titulo": "X", "contenido": "y"},
                      confirmar=False)

        self.assertTrue(r.get("needs_confirm"))
        self.assertEqual(len(bib.listar()["recursos"]), 0)

    def test_un_recurso_incompleto_devuelve_error_util_no_un_crash(self):
        r = self.paso("biblio_guardar", {"titulo": "", "contenido": "algo"})

        self.assertFalse(r["success"])


if __name__ == "__main__":
    unittest.main()
