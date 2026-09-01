"""Que Violeta pueda usar el tablero de Alfa, no solo el formulario.

Mismo argumento que con la biblioteca: un tablero que solo se llena a mano es
un post-it. Lo que lo hace suyo es poder decirle "apunta que tengo que arreglar
el loop guard" o "¿qué me queda pendiente?" y que lo haga ella.

Y una asimetría deliberada: MIRAR el tablero no pide confirmación, APUNTAR sí.
Leer lo que Alfa ya escribió es inocuo; escribir en su lista, no.
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent.parent))

from core import tareas
from core.agent_mode import AGENT_TOOLS, execute_step, result_for_model


class BaseTools(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="viotartool_"))
        p = patch.object(tareas, "ARCHIVO", self.dir / "tareas.json")
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(shutil.rmtree, self.dir, True)

    def paso(self, accion, args, confirmar=True):
        return execute_step({"action": accion, "args": args},
                            str(self.dir), auto_confirm=confirmar)


class TestLasToolsExisten(BaseTools):

    def test_violeta_conoce_ver_y_crear_tareas(self):
        nombres = [t["name"] for t in AGENT_TOOLS]

        self.assertIn("tareas_ver", nombres)
        self.assertIn("tareas_crear", nombres)

    def test_mirar_no_pide_confirmacion_pero_apuntar_si(self):
        por_nombre = {t["name"]: t for t in AGENT_TOOLS}

        self.assertFalse(por_nombre["tareas_ver"]["requires_confirm"])
        self.assertTrue(por_nombre["tareas_crear"]["requires_confirm"])


class TestUsarlas(BaseTools):

    def test_violeta_apunta_una_tarea(self):
        r = self.paso("tareas_crear", {
            "texto": "Arreglar el loop guard", "prioridad": "alta",
            "etiquetas": ["violeta"],
        })

        self.assertTrue(r["success"])
        self.assertEqual(len(tareas.listar()["tareas"]), 1)

    def test_violeta_ve_lo_que_queda_pendiente(self):
        tareas.crear("Comprar café")
        hecha = tareas.crear("Ya está")["tarea"]["id"]
        tareas.marcar(hecha, True)

        r = self.paso("tareas_ver", {"solo": "pendientes"})

        self.assertTrue(r["success"])
        self.assertEqual(r["result"]["total"], 1)

    def test_apuntar_sin_confirmacion_no_escribe_nada(self):
        r = self.paso("tareas_crear", {"texto": "Algo"}, confirmar=False)

        self.assertTrue(r.get("needs_confirm"))
        self.assertEqual(len(tareas.listar()["tareas"]), 0)

    def test_una_tarea_vacia_devuelve_error_util_no_un_crash(self):
        r = self.paso("tareas_crear", {"texto": "   "})

        self.assertFalse(r["success"])


class TestLoQueLeeElModelo(BaseTools):
    """El modelo solo ve el texto que le devolvemos: si ahí no está el estado,
    para él no existe y contesta cualquier cosa."""

    def test_el_tablero_le_llega_con_el_estado_de_cada_tarea(self):
        tareas.crear("Pendiente de verdad")
        hecha = tareas.crear("Terminada")["tarea"]["id"]
        tareas.marcar(hecha, True)

        texto = result_for_model("tareas_ver", self.paso("tareas_ver", {}))

        self.assertIn("Pendiente de verdad", texto)
        self.assertIn("[pendiente]", texto)
        self.assertIn("[hecha]", texto)

    def test_un_tablero_vacio_lo_dice_en_vez_de_devolver_nada(self):
        texto = result_for_model("tareas_ver", self.paso("tareas_ver", {}))

        self.assertTrue(texto.strip())


if __name__ == "__main__":
    unittest.main()
