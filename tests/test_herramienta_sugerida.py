# -*- coding: utf-8 -*-
"""Un nombre de herramienta que no existe recibe el parecido, delante de la lista.

Desde septiembre, `execute_step` ya devolvía «No existe la herramienta 'X'.
Las que hay son: [las cuarenta]». Con cuarenta nombres eso es un párrafo, y el
modelo que escribió `tareas_listar` necesita leer `tareas_ver` en la primera
línea, no encontrarlo en la vigésima posición. difflib, sin modelo, en
microsegundos. Cuando nada se parece, no se inventa sugerencia: la lista
completa basta y sobra.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent_mode import execute_step

CWD = "C:/AI/ESCARLATIA"


class TestQuisisteDecir(unittest.TestCase):

    def test_un_nombre_parecido_sugiere_el_real_delante_de_la_lista(self):
        r = execute_step({"action": "tareas_listar", "args": {}}, CWD)
        self.assertFalse(r["success"])
        e = r["error"]
        self.assertIn("¿Quisiste decir", e)
        delante = e[:e.index("Las que hay son")]
        self.assertIn("tareas_ver", delante)

    def test_las_sugerencias_son_del_mismo_apellido(self):
        r = execute_step({"action": "web_clima", "args": {}}, CWD)
        delante = r["error"][:r["error"].index("Las que hay son")]
        self.assertIn("web_tiempo", delante)

    def test_un_nombre_que_no_se_parece_a_nada_no_inventa_sugerencia(self):
        r = execute_step({"action": "zqxwvj", "args": {}}, CWD)
        self.assertFalse(r["success"])
        self.assertNotIn("Quisiste decir", r["error"])
        self.assertIn("Las que hay son", r["error"])
        self.assertIn("fs_list", r["error"])

    def test_sigue_diciendo_como_contestar(self):
        r = execute_step({"action": "tareas_listar", "args": {}}, CWD)
        self.assertIn("'responder'", r["error"])


if __name__ == "__main__":
    unittest.main()
