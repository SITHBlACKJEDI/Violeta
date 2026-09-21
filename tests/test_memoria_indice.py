# -*- coding: utf-8 -*-
"""La memoria que olvida en silencio.

Verificado el 21 de septiembre de 2026 (análisis de Mark-LIV, chat REPOS):
`Memory.to_context_string()` recorta con [-3:], [-5:], [-8:], [-10:] y lo que
no cabe NO SE MENCIONA en ninguna parte. data/memory.json tenía 10 hechos con
el corte en 10: el hecho número once se caía sin que nadie se enterase.

Un modelo no puede buscar algo si no sabe que ese algo existe. Por eso el
bloque lleva ahora un ÍNDICE de las claves que no cupieron —intercalando
categorías, para que cuarenta preferencias no tapen el único hecho— y le dice
al modelo cómo leer una: [MEMORY:search] con la clave, ANTES de contestar.

Lo que NO cambia: el almacén. El recorte es del prompt; en disco está todo.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import VioletaTestCase
from core.memory import Memory, TOPE_INDICE, indice_de_lo_que_no_cupo


class MemoriaDeAlfa(VioletaTestCase):
    def setUp(self):
        super().setUp()
        self.m = Memory()
        self.m.set_user_name("Alfa")

    def hechos(self, n):
        for i in range(1, n + 1):
            self.m.add_fact(f"hecho_{i:03d}", f"valor {i}", user="Alfa")

    def preferencias(self, n):
        for i in range(1, n + 1):
            self.m.add_preference(f"pref_{i:03d}", f"v{i}", user="Alfa")


class TestElAlmacenNoPierdeNada(MemoriaDeAlfa):

    def test_sesenta_hechos_son_sesenta_en_el_objeto_y_en_disco(self):
        self.hechos(60)
        self.assertEqual(len(self.m.get_facts("Alfa")), 60)
        self.assertEqual(len(Memory().get_facts("Alfa")), 60)


class TestElRecorteLoDice(MemoriaDeAlfa):

    def test_el_primero_de_sesenta_aparece_en_el_bloque(self):
        """La prueba que fallaba el 21 de septiembre."""
        self.hechos(60)
        self.assertIn("hecho_001", self.m.to_context_string())

    def test_dice_cuantos_hechos_no_caben(self):
        self.hechos(60)
        self.assertIn("50 hechos más", self.m.to_context_string())

    def test_dice_cuantas_preferencias_no_caben(self):
        self.preferencias(12)
        self.assertIn("4 preferencias más", self.m.to_context_string())

    def test_con_pocos_no_hay_indice_ni_aviso(self):
        self.hechos(3)
        bloque = self.m.to_context_string()
        self.assertNotIn("más;", bloque)
        self.assertNotIn("NO CABEN", bloque)

    def test_le_dice_al_modelo_como_leer_una(self):
        self.hechos(12)
        bloque = self.m.to_context_string()
        self.assertIn("[MEMORY:search]", bloque)
        self.assertIn("ANTES de contestar", bloque)

    def test_los_diez_ultimos_siguen_enteros(self):
        # El índice suma, no quita: lo que cabía sigue cabiendo.
        self.hechos(12)
        bloque = self.m.to_context_string()
        for i in range(3, 13):
            self.assertIn(f"hecho_{i:03d}: valor {i}", bloque)


class TestElIndiceIntercala(MemoriaDeAlfa):

    def test_cuarenta_preferencias_no_tapan_el_unico_hecho_sobrante(self):
        self.hechos(11)            # sobra 1: hecho_001
        self.preferencias(48)      # sobran 40
        bloque = self.m.to_context_string()
        indice = bloque[bloque.index("NO CABEN"):]
        self.assertIn("hecho_001", indice)
        self.assertLess(indice.index("hecho_001"), indice.index("pref_001"))

    def test_el_indice_tiene_tope_y_cuenta_lo_que_no_entra(self):
        self.hechos(400)
        bloque = self.m.to_context_string()
        indice = bloque[bloque.index("NO CABEN"):]
        # El tope es de las claves; la frase de cabecera y la de cómo leer van aparte.
        self.assertLess(len(indice), TOPE_INDICE + 260)
        self.assertRegex(indice, r"y \d+ más")

    def test_una_de_cada_por_turno(self):
        s = indice_de_lo_que_no_cupo(
            {"hecho": ["h1", "h2"], "preferencia": ["p1", "p2"], "proyecto": ["x"]}, tope=1000)
        self.assertLess(s.index("h1"), s.index("p1"))
        self.assertLess(s.index("p1"), s.index("x"))
        self.assertLess(s.index("x"), s.index("h2"))
        self.assertLess(s.index("h2"), s.index("p2"))

    def test_sin_sobrantes_devuelve_vacio(self):
        self.assertEqual(indice_de_lo_que_no_cupo({}), "")
        self.assertEqual(indice_de_lo_que_no_cupo({"hecho": []}), "")


class TestLaBusquedaEncuentraLoQueElIndiceNombra(MemoriaDeAlfa):
    """Tarea 4: el índice nombra claves de preferencias y `search()` no las miraba."""

    def test_una_preferencia_se_encuentra_por_clave_y_por_valor(self):
        self.m.add_preference("editor", "VS Code", user="Alfa")
        self.assertEqual(self.m.search("editor")[0]["type"], "preference")
        self.assertEqual(self.m.search("vs code")[0]["data"]["key"], "editor")

    def test_todo_lo_que_nombra_el_indice_se_encuentra(self):
        self.hechos(12)
        self.preferencias(10)
        self.m.add_project("proy_viejo", "el primero", user="Alfa")
        for i in range(6):
            self.m.add_project(f"proy_{i}", "relleno", user="Alfa")
        bloque = self.m.to_context_string()
        indice = bloque[bloque.index("NO CABEN"):]
        for clave in ("hecho_001", "pref_001", "proy_viejo"):
            self.assertIn(clave, indice)
            self.assertTrue(self.m.search(clave), f"el índice nombra {clave} y search no lo encuentra")


if __name__ == "__main__":
    unittest.main()
