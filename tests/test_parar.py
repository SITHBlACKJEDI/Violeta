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
  - Que parar ANTES DEL PRIMER TOKEN cuente como parar. Es el caso para el
    que Alfa pidio el boton, y era el unico que no funcionaba: el backend,
    con el socket cortado, termina sin ceder un solo trozo, asi que el
    `break` de dentro del bucle no llegaba a correr. Se reintentaba la
    generacion --el modelo llamado DOS veces despues de pedir que parase-- y
    salia «me quede dandole vueltas y no llegue a responder», que le echa al
    modelo la culpa de algo que hizo Alfa.
"""
import sys
import threading
import time
import unittest
from pathlib import Path

RAIZ = Path(__file__).parent.parent
sys.path.insert(0, str(RAIZ))

from tests.base import VioletaTestCase  # noqa: E402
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


class PararAntesDelPrimerToken(VioletaTestCase):
    """El caso para el que Alfa pidio el boton, y el unico que fallaba.

    «Un boton de STOP para cuando ya le he dicho que hacer y esta procesando,
    y quizas hay veces que como humanos se nos olvido escribir algo.»

    Con omnicoder-9b el primer token tarda unos cincuenta segundos: la parada
    que mas se va a usar es la que ocurre cuando todavia no hay ni una letra.
    Ahi el vigilante corta el socket, `iter_lines()` lanza, el backend ve que
    `parar()` es cierto y hace `return` SIN CEDER NADA. El bucle de
    `core/agent.py` termina limpio y su `break` no corre nunca.
    """

    class CortadoAlEmpezar:
        """Imita el corte real: cero trozos cedidos, generador terminado."""

        def __init__(self, antes=""):
            self.antes = antes
            self.active_model = "modelo-falso"
            self.active_backend = self
            self.veces = 0

        def generate_stream(self, prompt, system="", temperature=0.7, parar=None):
            self.veces += 1
            for t in self.antes:
                yield t
            # Alfa pulsa STOP mientras espera.
            from core.parar import pedir
            pedir("chat")
            if parar is not None and parar():
                return
            yield "esto no deberia salir"

        def generate(self, prompt, system="", temperature=0.7, **kw):
            return {"success": True, "content": "el camino lento",
                    "model_used": self.active_model, "backend_used": "falso"}

    def correr(self, antes=""):
        from core.agent import VioletaAgent
        r = self.CortadoAlEmpezar(antes)
        a = VioletaAgent()
        a.router = r
        trozos, fin = [], None
        for ev in a.chat_stream("hola"):
            if ev.get("tipo") == "texto":
                trozos.append(ev["fragmento"])
            elif ev.get("tipo") == "fin":
                fin = ev
        return r, "".join(trozos), (fin or {})

    def tearDown(self):
        parar.olvidar()
        super().tearDown()

    def test_NO_se_vuelve_a_llamar_al_modelo(self):
        # Reintentar es justo lo que Alfa pidio que no pasara. Antes: 2.
        r, _, _ = self.correr()
        self.assertEqual(r.veces, 1,
                         "se reintento la generacion despues de pedir parar")

    def test_el_resultado_dice_que_se_paro(self):
        _, _, fin = self.correr()
        self.assertTrue(fin.get("parado"),
                        "la UI no puede saber que se paro")

    def test_NO_se_le_echa_la_culpa_al_modelo(self):
        # «Me quede dandole vueltas y no llegue a responder» es lo que sale
        # cuando el modelo se va a razonar y vuelve vacio. Aqui no paso eso:
        # paso que Alfa pulso un boton.
        _, texto, fin = self.correr()
        for mentira in ("dandole vueltas", "Dimelo otra vez"):
            self.assertNotIn(mentira, texto)
            self.assertNotIn(mentira, fin.get("content") or "")

    def test_lo_dice_y_dice_que_fue_ANTES_de_escribir_nada(self):
        _, texto, _ = self.correr()
        self.assertIn("parado", texto.lower())
        self.assertIn("nada", texto.lower())

    def test_si_alcanzo_a_escribir_algo_el_aviso_es_el_otro(self):
        _, texto, fin = self.correr(antes="Estaba diciendo que ")
        self.assertIn("Estaba diciendo que", texto)
        self.assertIn("parado por ti", texto)
        self.assertTrue(fin.get("parado"))

    def test_la_parada_QUEDA_en_la_conversacion(self):
        # Sin esto, al recargar se ve el mensaje de Alfa sin respuesta
        # debajo, que parece que Violeta le ignoro.
        from core.agent import VioletaAgent
        r = self.CortadoAlEmpezar()
        a = VioletaAgent()
        a.router = r
        list(a.chat_stream("hola"))
        msgs = a.sessions.get(a.current_session["id"])["messages"]
        suyas = [m for m in msgs if m["role"] == "assistant"]
        self.assertTrue(suyas, "no quedo ni rastro de la parada")
        self.assertIn("parado", suyas[-1]["content"].lower())


if __name__ == "__main__":
    unittest.main()
