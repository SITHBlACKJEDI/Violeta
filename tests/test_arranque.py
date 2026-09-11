"""Las comprobaciones que Violeta se hace al empezar el día.

Alfa, 11 de septiembre de 2026: «qué protocolos debería ejecutar Violeta todos
los días al empezar, qué debería revisar».

Lo que se prueba aquí es lo que separa esto de una pantalla de «cargando…»:

  - Que una comprobación rota NO tumbe las demás. Una revisión que se cae
    entera por un punto malo es peor que no tenerla, porque el día que de
    verdad haya un problema es el día que no arranca.
  - Que lo que está mal diga QUÉ HACER. Un diagnóstico sin salida es una
    preocupación.
  - Que el veredicto salga de lo medido y no de una plantilla. Un «todo
    correcto» que sale siempre es lo que enseña a no leer el arranque.
  - Que lo lento se quede fuera salvo que se pida.
"""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import arranque  # noqa: E402


class LaRevisionEntera(unittest.TestCase):

    def test_devuelve_los_seis_puntos(self):
        r = arranque.revisar()
        self.assertEqual(len(r["puntos"]), len(arranque.TODAS))

    def test_cada_punto_trae_lo_que_hace_falta_para_pintarlo(self):
        for p in arranque.revisar()["puntos"]:
            with self.subTest(p["punto"]):
                for campo in ("punto", "titulo", "nivel", "detalle", "arreglo"):
                    self.assertIn(campo, p)
                self.assertIn(p["nivel"], (arranque.BIEN, arranque.OJO, arranque.MAL))
                self.assertTrue(p["detalle"], "un punto sin detalle no dice nada")

    def test_LO_QUE_ESTA_MAL_DICE_QUE_HACER(self):
        # Un diagnóstico sin salida es una preocupación.
        for p in arranque.revisar()["puntos"]:
            if p["nivel"] in (arranque.OJO, arranque.MAL):
                with self.subTest(p["punto"]):
                    self.assertTrue(p["arreglo"],
                                    f"«{p['titulo']}» avisa y no dice qué hacer")

    def test_lo_que_esta_bien_NO_da_consejos(self):
        # Una línea de consejo debajo de algo que funciona es ruido, y el ruido
        # enseña a no leer.
        for p in arranque.revisar()["puntos"]:
            if p["nivel"] == arranque.BIEN:
                with self.subTest(p["punto"]):
                    self.assertEqual(p["arreglo"], "")

    def test_es_RAPIDO_sin_las_pruebas(self):
        # Si el arranque tarda, Alfa aprende a saltárselo.
        r = arranque.revisar()
        self.assertLess(r["tardo_ms"], 8000,
                        "el arranque tarda tanto que nadie lo va a esperar")

    def test_las_pruebas_NO_se_corren_salvo_que_se_pidan(self):
        r = arranque.revisar()
        self.assertFalse(r["con_pruebas"])
        self.assertNotIn("pruebas", [p["punto"] for p in r["puntos"]])


class ElVeredictoSaleDeLoMedido(unittest.TestCase):
    """Un «todo correcto» que sale siempre es una animación, no una revisión."""

    def _con(self, niveles):
        falsas = []
        for i, n in enumerate(niveles):
            def hacer(n=n, i=i):
                return arranque._punto(f"p{i}", f"Punto {i}", n, "algo",
                                       "haz esto" if n != arranque.BIEN else "")
            falsas.append((f"p{i}", f"Punto {i}", hacer))
        with patch.object(arranque, "TODAS", tuple(falsas)):
            return arranque.revisar()

    def test_todo_bien(self):
        r = self._con([arranque.BIEN] * 3)
        self.assertEqual(r["veredicto"], arranque.BIEN)
        self.assertIn("sitio", r["frase"].lower())

    def test_un_aviso_manda_sobre_dos_bienes(self):
        r = self._con([arranque.BIEN, arranque.OJO, arranque.BIEN])
        self.assertEqual(r["veredicto"], arranque.OJO)
        self.assertIn("mirar", r["frase"].lower())

    def test_un_roto_manda_sobre_todo(self):
        r = self._con([arranque.BIEN, arranque.OJO, arranque.MAL])
        self.assertEqual(r["veredicto"], arranque.MAL)
        self.assertIn("roto", r["frase"].lower())

    def test_la_frase_NOMBRA_lo_que_esta_mal(self):
        # «Hay algo roto» sin decir qué obliga a leerse los seis puntos.
        r = self._con([arranque.BIEN, arranque.MAL])
        self.assertIn("punto 1", r["frase"].lower())


class UnPuntoRotoNoTumbaLaRevision(unittest.TestCase):
    """El día que de verdad haya un problema es el día que esto importa."""

    def test_una_comprobacion_que_lanza_se_convierte_en_un_punto_malo(self):
        def revienta():
            raise RuntimeError("me caí")

        falsas = (("buena", "La buena",
                   lambda: arranque._punto("buena", "La buena", arranque.BIEN, "va")),
                  ("mala", "La mala", revienta),
                  ("otra", "La otra",
                   lambda: arranque._punto("otra", "La otra", arranque.BIEN, "va")))
        with patch.object(arranque, "TODAS", falsas):
            r = arranque.revisar()

        self.assertEqual(len(r["puntos"]), 3, "se perdió un punto por el camino")
        malo = [p for p in r["puntos"] if p["punto"] == "mala"][0]
        self.assertEqual(malo["nivel"], arranque.MAL)
        self.assertIn("me caí", malo["detalle"])
        # Y las otras dos siguen valiendo.
        self.assertEqual([p["nivel"] for p in r["puntos"]
                          if p["punto"] != "mala"], [arranque.BIEN] * 2)

    def test_el_ayudante_nunca_lanza(self):
        for mala in (lambda: 1 / 0,
                     lambda: {}["no"],
                     lambda: None.nada):
            with self.subTest():
                p = arranque._a_salvo(mala, "x", "X")
                self.assertEqual(p["nivel"], arranque.MAL)


class LasComprobacionesDeVerdad(unittest.TestCase):
    """Contra la máquina real: si una se rompe al refactorizar, salta aquí."""

    def test_ninguna_lanza_en_esta_maquina(self):
        for nombre, titulo, fn in arranque.TODAS:
            with self.subTest(nombre):
                p = fn()      # a pelo, sin la red de _a_salvo
                self.assertEqual(p["punto"], nombre)
                self.assertTrue(p["detalle"])

    def test_las_carpetas_que_reporta_son_las_de_verdad(self):
        from core.carpetas import leer
        p = [x for x in arranque.revisar()["puntos"] if x["punto"] == "carpetas"][0]
        self.assertIn(str(len(leer())), p["detalle"])

    def test_el_endpoint_existe_y_acepta_el_parametro(self):
        import inspect
        import server
        firma = inspect.signature(server.arranque_revisar)
        self.assertIn("pruebas", firma.parameters)


if __name__ == "__main__":
    unittest.main()
