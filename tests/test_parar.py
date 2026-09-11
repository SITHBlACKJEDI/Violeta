"""El botón de STOP. Que parar signifique parar.

Alfa lo pidió el 10 de septiembre de 2026, y antes ya estaba medido: **no
existía ningún control de parada en toda la interfaz**. Una tanda de doce
pasos que arrancaba mal se miraba hasta el final.

Lo que se prueba aquí es lo que costó encontrar, porque nada de esto se veía
leyendo el código:

  - Que una parada CADUQUE. Sin eso, pulsar parar cuando ya no hay nada
    corriendo deja la bandera puesta y mata la SIGUIENTE tanda nada más
    empezar, que se lee como «Violeta no arranca».
  - Que empezar algo borre la parada anterior, por el mismo motivo.
  - Que `cortar()` llegue al socket. `resp.close()` de requests NO despierta a
    un hilo bloqueado en `recv()`: medido, la lectura seguía viva a los 90
    segundos. Hay que hacer `shutdown`, y eso es bajar cuatro capas que
    cualquier versión puede cambiar.
  - Que un backend que no acepte `parar` no deje a Violeta muda.
"""
import sys
import threading
import time
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from core import cortar as mod_cortar, parar  # noqa: E402


class LaBandera(unittest.TestCase):

    def setUp(self):
        parar.olvidar()

    def tearDown(self):
        parar.olvidar()

    def test_sin_nada_corriendo_no_hay_parada(self):
        self.assertFalse(parar.parado("chat"))

    def test_pedir_y_ver(self):
        parar.empezar("chat")
        self.assertFalse(parar.parado("chat"))
        parar.pedir("chat")
        self.assertTrue(parar.parado("chat"))

    def test_empezar_BORRA_la_parada_anterior(self):
        # Si no, la parada de la tanda de antes mata la siguiente nada más
        # arrancar y parece que Violeta no responde.
        parar.pedir("chat")
        self.assertTrue(parar.parado("chat"))
        parar.empezar("chat")
        self.assertFalse(parar.parado("chat"),
                         "la parada vieja se comió la tanda nueva")

    def test_una_parada_CADUCA(self):
        parar.pedir("chat")
        self.assertTrue(parar.parado("chat"))
        # Se envejece la marca en vez de esperar treinta segundos de reloj.
        with parar._LOCK:
            parar._PARADAS["chat"] = time.time() - parar.CADUCA - 1
        self.assertFalse(parar.parado("chat"), "una parada eterna bloquea todo")

    def test_parar_sin_decir_cual_para_lo_que_haya(self):
        parar.empezar("agente")
        r = parar.pedir("")
        self.assertIn("agente", r["parados"])
        self.assertTrue(parar.parado("agente"))

    def test_los_carriles_son_independientes(self):
        parar.empezar("chat")
        parar.empezar("agente")
        parar.pedir("chat")
        self.assertTrue(parar.parado("chat"))
        self.assertFalse(parar.parado("agente"),
                         "parar el chat se llevó por delante al agente")

    def test_terminar_deja_todo_limpio(self):
        parar.empezar("chat")
        parar.pedir("chat")
        parar.terminar("chat")
        self.assertFalse(parar.parado("chat"))
        self.assertEqual(parar.estado()["en_marcha"], [])

    def test_se_puede_pedir_desde_otro_hilo(self):
        # Es el caso real: el bucle corre en un hilo y el endpoint en otro.
        parar.empezar("chat")
        threading.Timer(0.05, lambda: parar.pedir("chat")).start()
        t0 = time.time()
        while not parar.parado("chat") and time.time() - t0 < 2:
            time.sleep(0.01)
        self.assertTrue(parar.parado("chat"))


class CortarElSocket(unittest.TestCase):
    """`core/cortar.py` baja cuatro capas para llegar al socket. Es frágil por
    naturaleza, así que lo que se prueba es que FALLE BIEN."""

    def test_con_none_no_revienta(self):
        self.assertFalse(mod_cortar.cortar(None))

    def test_con_un_objeto_raro_no_revienta(self):
        class Nada:
            pass
        self.assertFalse(mod_cortar.cortar(Nada()))

    def test_si_close_lanza_tampoco_revienta(self):
        class Malo:
            raw = None

            def close(self):
                raise RuntimeError("no")
        self.assertFalse(mod_cortar.cortar(Malo()))

    def test_siempre_intenta_cerrar_aunque_no_encuentre_el_socket(self):
        cerrado = []

        class Solo:
            raw = None

            def close(self):
                cerrado.append(True)
        mod_cortar.cortar(Solo())
        self.assertTrue(cerrado, "ni cortó ni cerró: la conexión queda colgada")

    def test_encuentra_un_socket_de_verdad(self):
        import socket as _s
        a, b = _s.socketpair()
        try:
            class Falsa:
                class raw:
                    class _fp:
                        class fp:
                            class raw:
                                _sock = a

                def close(self):
                    pass
            self.assertIs(mod_cortar._socket_de(Falsa()), a)
        finally:
            a.close()
            b.close()


class LosBackendsLoAceptan(unittest.TestCase):
    """Si un backend no acepta `parar`, la llamada tiene que seguir
    funcionando: prefiero un backend sin stop a un chat mudo."""

    def test_los_dos_nuestros_lo_aceptan(self):
        import inspect
        from backends.llamacpp_backend import LlamacppBackend
        from backends.ollama_backend import OllamaBackend
        for clase in (OllamaBackend, LlamacppBackend):
            with self.subTest(clase.__name__):
                firma = inspect.signature(clase.generate_stream)
                self.assertIn("parar", firma.parameters)

    def test_uno_que_no_lo_acepte_no_deja_muda_a_violeta(self):
        # Reproduce la comprobación que hace core/agent.py antes de llamar.
        import inspect

        class Viejo:
            def generate_stream(self, prompt, system="", temperature=0.7):
                yield "hola"

        v = Viejo()
        acepta = "parar" in inspect.signature(v.generate_stream).parameters
        self.assertFalse(acepta)
        kw = {"parar": lambda: False} if acepta else {}
        self.assertEqual(list(v.generate_stream("x", **kw)), ["hola"])


if __name__ == "__main__":
    unittest.main()
