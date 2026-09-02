"""`python_run`: que escriba código y lo ejecute.

Lo que más importa aquí no es que el camino feliz funcione, sino que lo que
sale mal salga mal de forma útil: un bucle infinito tiene que morir, y un
error tiene que volver con su traza para que el modelo corrija.
"""
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.codigo import ejecutar


class TestCaminoFeliz(unittest.TestCase):

    def test_imprime(self):
        r = ejecutar("print('hola Alfa')")
        self.assertTrue(r["success"], r)
        self.assertEqual(r["salida"], "hola Alfa")

    def test_la_ultima_expresion_vale(self):
        """Como en una consola: `2+2` da 4, sin print.

        El modelo escribe `sum(x)/len(x)` sin print porque asi se hace en una
        consola. Sin esto, la herramienta contestaria "no salio nada" a un
        calculo que salio perfecto.
        """
        self.assertEqual(ejecutar("2 + 2")["valor"], "4")

    def test_calculo_de_verdad(self):
        r = ejecutar("datos = [3, 1, 4, 1, 5, 9, 2, 6]\nsum(datos) / len(datos)")
        self.assertEqual(float(r["valor"]), 3.875)

    def test_imprimir_y_devolver_a_la_vez(self):
        r = ejecutar("print('calculando')\n40 + 2")
        self.assertEqual(r["salida"], "calculando")
        self.assertEqual(r["valor"], "42")

    def test_varias_lineas_con_funciones(self):
        r = ejecutar("def f(n):\n    return n * 2\n[f(i) for i in range(4)]")
        self.assertEqual(r["valor"], "[0, 2, 4, 6]")

    def test_la_libreria_estandar_esta(self):
        r = ejecutar("import json\njson.dumps({'a': 1})")
        self.assertIn('"a": 1', r["valor"])

    def test_acentos(self):
        self.assertEqual(ejecutar("print('ñandú acentuó')")["salida"],
                         "ñandú acentuó")


class TestCuandoSaleMal(unittest.TestCase):

    def test_sin_codigo(self):
        r = ejecutar("   ")
        self.assertFalse(r["success"])
        self.assertIn("código", r["error"])

    def test_un_error_devuelve_la_traza(self):
        """Y la traza vuelve ENTERA: un error no es el final, es informacion
        para que el modelo corrija y lo intente otra vez."""
        r = ejecutar("1 / 0")
        self.assertFalse(r["success"])
        self.assertIn("ZeroDivisionError", r["error"])

    def test_error_de_sintaxis(self):
        r = ejecutar("def mal(:\n  pass")
        self.assertFalse(r["success"])
        self.assertIn("SyntaxError", r["error"])

    def test_lo_que_imprimio_antes_de_fallar_no_se_pierde(self):
        r = ejecutar("print('llegue hasta aqui')\nraise ValueError('y aqui no')")
        self.assertFalse(r["success"])
        self.assertIn("llegue hasta aqui", r["salida"])
        self.assertIn("ValueError", r["error"])

    def test_un_bucle_infinito_muere(self):
        """La razon de ejecutar en un proceso aparte y no con exec().

        Con exec() aqui dentro, un `while True` cuelga el servidor entero y no
        hay forma de matarlo sin matar a Violeta. En un proceso aparte, el
        limite de tiempo se cumple de verdad y no de palabra.
        """
        t0 = time.time()
        r = ejecutar("while True:\n    pass", limite=3)
        tardo = time.time() - t0
        self.assertFalse(r["success"])
        self.assertIn("no termino", r["error"])
        self.assertLess(tardo, 12, f"tardo {tardo:.0f}s en matarlo")

    def test_no_tumba_al_servidor(self):
        """Despues de matar un proceso, lo siguiente sigue funcionando."""
        ejecutar("while True:\n    pass", limite=2)
        self.assertEqual(ejecutar("1 + 1")["valor"], "2")

    def test_sys_exit_no_es_un_fallo(self):
        r = ejecutar("print('adios')\nimport sys\nsys.exit(0)")
        self.assertTrue(r["success"], r)


class TestLaTrazaApuntaBien(unittest.TestCase):
    """Si le devuelvo un error señalando la linea equivocada, se pone a
    arreglar algo que no ha escrito el. Peor que no devolverle nada."""

    def test_la_linea_es_la_suya(self):
        r = ejecutar("x = 1\nx = 2\n1 / 0")
        self.assertIn("line 3", r["error"])

    def test_no_asoma_mi_andamio(self):
        r = ejecutar("1 / 0")
        self.assertNotIn("_valor", r["error"])
        self.assertNotIn("eval(", r["error"])
        self.assertNotIn("_run.py", r["error"])

    def test_dentro_de_una_funcion_tambien(self):
        r = ejecutar("def f(d):\n    return d['no_esta']\nf({})")
        self.assertIn("in f", r["error"])
        self.assertIn("KeyError", r["error"])


class TestLimites(unittest.TestCase):

    def test_una_salida_enorme_se_recorta(self):
        r = ejecutar("print('x' * 50000)")
        self.assertTrue(r["success"])
        self.assertLess(len(r["salida"]), 5000)
        self.assertIn("de en medio", r["salida"])

    def test_se_recorta_por_los_dos_lados(self):
        """En una traza larga lo que importa esta al final; en una salida
        larga, al principio. Cortar solo por un lado pierde uno de los dos."""
        r = ejecutar("print('INICIO'); print('y' * 50000); print('FINAL')")
        self.assertIn("INICIO", r["salida"])
        self.assertIn("FINAL", r["salida"])

    def test_none_no_se_enseña_como_valor(self):
        self.assertIsNone(ejecutar("print('algo')")["valor"])

    def test_no_deja_archivos_tirados(self):
        import tempfile
        antes = len(list(Path(tempfile.gettempdir()).glob("*_run.py")))
        for _ in range(4):
            ejecutar("1 + 1")
        despues = len(list(Path(tempfile.gettempdir()).glob("*_run.py")))
        self.assertLessEqual(despues, antes, "se dejo temporales sin borrar")


if __name__ == "__main__":
    unittest.main(verbosity=2)
