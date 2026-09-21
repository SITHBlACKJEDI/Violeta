# -*- coding: utf-8 -*-
"""El banco de elección de herramienta está bien escrito.

El banco (tests/banco_eleccion.py) usa el modelo de verdad y no corre en la
suite. Pero lo que lo hace VÁLIDO como medida sí se prueba sin modelo: que sean
treinta peticiones distintas, que toda herramienta esperada exista de verdad
en el registro (una medida contra una herramienta que no existe es un cero
garantizado que no enseña nada), y que cubra todas las familias, porque el
fallo del 7 de septiembre fue justamente en la familia del tablero.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from tests import banco_eleccion as banco


class TestElBancoEstaBienEscrito(unittest.TestCase):

    def test_son_treinta_y_no_se_repiten(self):
        numeros = [n for n, _, _ in banco.PETICIONES]
        textos = [t for _, t, _ in banco.PETICIONES]
        self.assertEqual(len(numeros), 30)
        self.assertEqual(len(set(numeros)), 30, "números repetidos")
        self.assertEqual(len(set(textos)), 30, "peticiones repetidas")

    def test_toda_herramienta_esperada_existe(self):
        from core.herramientas import propias, nombres  # noqa: F401  (propias registra)
        hay = set(nombres()) | {"responder"}
        # Las EXTRA son para herramientas que aún no existen en la línea de
        # partida: se exige que existan sólo cuando cuentan.
        for n, _, esperadas in banco.PETICIONES:
            for h in esperadas:
                self.assertIn(h, hay, f"petición {n}: '{h}' no existe en el registro")

    def test_cubre_todas_las_familias(self):
        esperadas = set().union(*(e for _, _, e in banco.PETICIONES))
        familias = {
            "tablero": lambda h: h.startswith("tareas_"),
            "archivos": lambda h: h.startswith("fs_"),
            "web": lambda h: h.startswith("web_"),
            "ejecucion": lambda h: h in ("python_run", "shell_run"),
            "biblioteca": lambda h: h.startswith("biblio_"),
            "documentos": lambda h: h.startswith("doc_"),
            "reloj": lambda h: h == "reloj" or h.startswith("alarma_"),
            "identidad": lambda h: h.startswith("violeta_"),
            "habilidades": lambda h: h.startswith("skill_"),
        }
        for nombre, es in familias.items():
            self.assertTrue(any(es(h) for h in esperadas), f"la familia {nombre} no se mide")

    def test_una_peticion_espera_a_lo_sumo_dos_herramientas(self):
        # Si valen cinco, no se mide nada. Dos sólo cuando hay dos caminos
        # razonables de verdad (mover una tarea puede empezar por verla).
        for n, _, esperadas in banco.PETICIONES:
            self.assertLessEqual(len(esperadas), 2, f"petición {n} acepta demasiadas")

    def test_ninguna_peticion_pone_una_alarma_de_verdad(self):
        # El banco corre contra la Violeta de verdad y sus datos: lo que se
        # ejecuta sin permiso en el primer paso tiene que ser de lectura.
        # Poner una alarma no pide permiso y la dejaría puesta.
        for n, _, esperadas in banco.PETICIONES:
            self.assertNotIn("alarma_poner", esperadas, f"petición {n}")


if __name__ == "__main__":
    unittest.main()
