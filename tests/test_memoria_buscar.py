# -*- coding: utf-8 -*-
"""memoria_buscar: la memoria como herramienta del agente.

Hasta el 21 de septiembre de 2026 el modo agente no tenía forma de buscar en
la memoria: veía el recorte del prompt y nada más. Con el índice (Tarea 3) el
modelo sabe que hay más; esta herramienta es cómo lo lee.

Lo que se prueba sin modelo: que está en el registro, que encuentra, que
cuando no hay nada LO DICE (para que el modelo no lo invente), y que es
instantánea: si tardara más de 50 ms sobre mil hechos, estaría mal escrita.
"""
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.base import VioletaTestCase
from core.memory import Memory
from core.herramientas.memoria import MemoriaBuscar, lineas_de_resultados


class ConMemoria(VioletaTestCase):
    def setUp(self):
        super().setUp()
        self.m = Memory()
        self.m.set_user_name("Alfa")
        self.h = MemoriaBuscar()


class TestEstaEnchufada(unittest.TestCase):

    def test_esta_en_el_registro_con_su_nombre(self):
        from core.herramientas import propias, buscar  # noqa: F401
        h = buscar("memoria_buscar")
        self.assertIsNotNone(h)
        self.assertFalse(h.pide_permiso, "leer la memoria no rompe nada: sin permiso")

    def test_la_descripcion_habla_como_alfa(self):
        d = MemoriaBuscar.descripcion.lower()
        for palabra in ("recuerdas", "sabes", "apunt", "memoria"):
            self.assertIn(palabra, d, f"la descripción no lleva «{palabra}»")


class TestEncuentra(ConMemoria):

    def test_un_hecho_viejo_por_clave(self):
        self.m.add_fact("comida_favorita", "arepa de huevo", user="Alfa")
        r = self.h.ejecutar({"consulta": "comida"}, "C:/AI")
        self.assertTrue(r["success"])
        self.assertEqual(r["total"], 1)
        self.assertIn("arepa de huevo", self.h.para_modelo({"result": r}))

    def test_una_preferencia(self):
        self.m.add_preference("editor", "VS Code", user="Alfa")
        r = self.h.ejecutar({"consulta": "editor"}, "C:/AI")
        self.assertEqual(r["total"], 1)
        self.assertIn("preferencia", self.h.para_modelo({"result": r}))

    def test_acepta_query_y_clave_como_sinonimos(self):
        self.m.add_fact("cumpleanos", "3 de marzo", user="Alfa")
        self.assertEqual(self.h.ejecutar({"query": "cumple"}, "C:/AI")["total"], 1)
        self.assertEqual(self.h.ejecutar({"clave": "cumpleanos"}, "C:/AI")["total"], 1)


class TestNoInventa(ConMemoria):

    def test_sin_resultados_lo_dice_y_pide_guardar(self):
        r = self.h.ejecutar({"consulta": "zzzz"}, "C:/AI")
        self.assertTrue(r["success"])
        self.assertEqual(r["total"], 0)
        texto = self.h.para_modelo({"result": r})
        self.assertIn("No hay nada", texto)
        self.assertIn("[MEMORY:save]", texto)

    def test_sin_consulta_falla_con_explicacion(self):
        r = self.h.ejecutar({}, "C:/AI")
        self.assertFalse(r["success"])
        self.assertIn("consulta", r["error"].lower())

    def test_el_recorte_dice_cuantos_faltan(self):
        for i in range(30):
            self.m.add_fact(f"dato_{i:02d}", "x", user="Alfa")
        r = self.h.ejecutar({"consulta": "dato"}, "C:/AI")
        self.assertEqual(r["total"], 30)
        self.assertIn("más que no caben aquí", self.h.para_modelo({"result": r}))


class TestEsInstantanea(ConMemoria):

    def test_menos_de_50_ms_con_mil_hechos(self):
        for i in range(1000):
            self.m._data["facts"].append({"key": f"k{i}", "value": f"v{i}", "user": "Alfa"})
        self.m.save()
        t0 = time.perf_counter()
        r = self.h.ejecutar({"consulta": "k99"}, "C:/AI")
        ms = (time.perf_counter() - t0) * 1000
        self.assertTrue(r["success"])
        self.assertLess(ms, 50, f"tardó {ms:.1f} ms")


class TestLasLineas(unittest.TestCase):

    def test_una_linea_por_tipo_con_su_etiqueta_en_castellano(self):
        lineas = lineas_de_resultados([
            {"type": "fact", "data": {"key": "k", "value": "v"}},
            {"type": "preference", "data": {"key": "p", "value": "q"}},
            {"type": "project", "data": {"name": "n", "description": "d"}},
            {"type": "skill", "data": {"name": "s", "description": ""}},
            {"type": "learning", "data": {"observation": "o"}},
            {"type": "episode", "data": {"timestamp": "2026-09-21T10:00", "summary": "r"}},
        ])
        self.assertEqual(len(lineas), 6)
        self.assertTrue(lineas[0].startswith("hecho · k: v"))
        self.assertTrue(lineas[1].startswith("preferencia · p: q"))
        self.assertTrue(lineas[2].startswith("proyecto · n: d"))
        self.assertTrue(lineas[5].startswith("sesión 2026-09-21 · r"))


if __name__ == "__main__":
    unittest.main()
